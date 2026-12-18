"""Atomic analytical warehouse and auditable ingestion for the restricted backup."""

import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
from importlib.util import find_spec
import json
import os
import logging
import re
from pathlib import Path
import sqlite3
import threading
from time import perf_counter
from uuid import uuid4
from zipfile import ZipFile, BadZipFile

from .source_adapters import TABULAR, read_tabular
from .business import Retail
from .intelligence import build_gold
from .profiling import compare_layers, original_for, source_profile
from .taxonomy import TAXONOMY
from .warehouse_model import SPECIAL_VIEWS, TABLES, VIEWS
from .warehouse_quality import Transform, canonical_json, index, minor, pick, safe_evidence, source_fingerprint_input, source_store_map


ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "data" / "runtime"
SCHEMA_VERSION = "2.7"
MAX_SOURCE_BYTES = 128 * 1024 * 1024
WRITE_LOCK = threading.RLock()
METRICS = ("completeness", "validity", "uniqueness", "referential_integrity")
INHERITED_DATE = {"invoice_items", "purchase_items", "return_items"}
PAYMENT_TABLES = {"invoice_payments", "purchase_payments"}
CURATED_NAMES = set(TABLES) | set(VIEWS) | set(SPECIAL_VIEWS)
EXPORT_TABLES = ("dim_date", "dim_category", "dim_product", "dim_branch", "fact_invoice_headers", "fact_sales", "fact_supplier_purchases", "fact_inventory_snapshot", "fact_inventory_movements", "fact_returns", "v_invoice_reconciliation")
META_DDL = (
    "CREATE TABLE IF NOT EXISTS bronze_backups (fingerprint TEXT PRIMARY KEY, ingested_at TEXT NOT NULL, archive_fingerprint TEXT NOT NULL, source_name TEXT NOT NULL, byte_count BIGINT NOT NULL, raw_json BLOB NOT NULL)",
    "CREATE TABLE IF NOT EXISTS governed_snapshots (snapshot_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, schema_version TEXT NOT NULL, profile TEXT NOT NULL, comparison TEXT NOT NULL, gold TEXT NOT NULL)",
    "CREATE INDEX IF NOT EXISTS ix_governed_fingerprint ON governed_snapshots(fingerprint)",
    "CREATE TABLE IF NOT EXISTS silver_transform_audit (snapshot_id TEXT NOT NULL, entity TEXT NOT NULL, source_position TEXT NOT NULL, field TEXT NOT NULL, method TEXT NOT NULL, PRIMARY KEY(snapshot_id, entity, source_position, field))",
    """CREATE TABLE IF NOT EXISTS etl_runs (
        run_id TEXT PRIMARY KEY, status TEXT NOT NULL, started_at TEXT NOT NULL, completed_at TEXT,
        duration_ms BIGINT, source_fingerprint TEXT, source_name TEXT, records_loaded BIGINT, records_rejected BIGINT, error TEXT
    )""",
    "CREATE TABLE IF NOT EXISTS warehouse_state (state_key TEXT PRIMARY KEY, value TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS stage_records (row_key TEXT PRIMARY KEY, entity TEXT, source_position TEXT, fingerprint TEXT, payload TEXT)",
    "CREATE TABLE IF NOT EXISTS dq_issues (issue_id TEXT PRIMARY KEY, payload TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS dq_issue_history (run_id TEXT NOT NULL, issue_id TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY (run_id, issue_id))",
    "CREATE TABLE IF NOT EXISTS dq_actions (action_id TEXT PRIMARY KEY, issue_id TEXT, action TEXT, acted_at TEXT, detail TEXT)",
    "CREATE TABLE IF NOT EXISTS dw_quarantine (quarantine_key TEXT PRIMARY KEY, payload TEXT NOT NULL)",
)
VIEW_RECONCILIATION = """
CREATE VIEW v_invoice_reconciliation AS
WITH lines AS (
    SELECT invoice_id, COUNT(*) AS line_count, COUNT(total_minor) AS priced_lines, SUM(total_minor) AS line_minor
    FROM invoice_items GROUP BY invoice_id
), payments AS (
    SELECT invoice_id, COUNT(*) AS payment_count, SUM(amount_minor) AS payment_minor
    FROM invoice_payments GROUP BY invoice_id
)
SELECT i.id, i.invoice_number, i.date, i.status, i.amount_only,
       i.subtotal_minor, i.discount_minor, i.shipping_minor, i.tax_minor, i.total_minor,
       COALESCE(l.line_count,0) AS line_count, COALESCE(l.priced_lines,0) AS priced_lines, l.line_minor,
       COALESCE(p.payment_count,0) AS payment_count, COALESCE(p.payment_minor,0) AS payment_minor,
       CASE WHEN i.subtotal_minor IS NULL OR i.total_minor IS NULL THEN NULL
            ELSE i.total_minor - (i.subtotal_minor - COALESCE(i.discount_minor,0) + COALESCE(i.shipping_minor,0) + COALESCE(i.tax_minor,0))
       END AS header_difference_minor,
       CASE WHEN i.amount_only OR i.subtotal_minor IS NULL OR COALESCE(l.line_count,0) <> COALESCE(l.priced_lines,0)
            THEN NULL ELSE i.subtotal_minor - COALESCE(l.line_minor,0)
       END AS line_difference_minor
FROM invoices AS i
LEFT JOIN lines AS l ON l.invoice_id=i.id
LEFT JOIN payments AS p ON p.invoice_id=i.id
"""
CATEGORY_SELECTS = " UNION ALL ".join(
    "SELECT '{code}' AS id, '{name}' AS name, 1 AS synthetic "
    "WHERE EXISTS (SELECT 1 FROM products WHERE category_key = '{code}')".format(
        code=f"taxonomy:{key}", name=labels[0].replace("'", "''"))
    for key, labels in TAXONOMY.items()
)
SPECIAL_SQL = {
    "dim_date": "CREATE VIEW dim_date AS " + " UNION ".join(
        f'SELECT date AS id, date AS date FROM "{table}" WHERE date IS NOT NULL'
        for table in ("invoices", "purchases", "returns", "expenses", "ledger", "movements", "invoice_payments", "purchase_payments")
    ),
    "dim_payment_method": "CREATE VIEW dim_payment_method AS " + " UNION ".join(
        f'SELECT payment_method AS id, payment_method AS name FROM "{table}" WHERE payment_method IS NOT NULL'
        for table in ("invoice_payments", "purchase_payments", "expenses", "ledger")
    ),
    "dim_category": ("CREATE VIEW dim_category AS SELECT id, name, 0 AS synthetic FROM categories UNION ALL "
                     + CATEGORY_SELECTS
                     + " UNION ALL SELECT '__UNCLASSIFIED__' AS id, 'Unclassified' AS name, 1 AS synthetic"),
    "v_invoice_reconciliation": VIEW_RECONCILIATION.strip(),
}


def utcnow():
    return datetime.now(timezone.utc)


def timestamp():
    return utcnow().isoformat(timespec="milliseconds")


def _warehouse_path(db_path=None):
    override = db_path or os.environ.get("ABO_DB")
    if override:
        return Path(override).expanduser().resolve()
    # SQLite is the portable zero-dependency profile. Explicit .duckdb paths opt into DuckDB.
    return PRIVATE / "intelligence.sqlite3"


def _engine(path):
    return "DuckDB" if path.suffix.casefold() == ".duckdb" else "SQLite"


def locate_source(explicit=None):
    override = explicit or os.environ.get("ABO_SOURCE")
    if override:
        candidate = Path(override).expanduser().resolve()
        if not candidate.is_file():
            raise FileNotFoundError("The configured retail backup file was not found.")
        return candidate
    directory = ROOT / "data" / "source"
    if directory.is_dir():
        backups = sorted(path for path in directory.iterdir() if path.is_file() and path.suffix.casefold() in {".json", ".zip"} | TABULAR)
        if len(backups) == 1:
            return backups[0]
        if backups:
            raise ValueError("Several retail backups are present. Select the authorized file with ABO_SOURCE.")
    raise FileNotFoundError("No retail backup is available. Select an authorized snapshot with ABO_SOURCE.")


@contextmanager
def connect(path, *, write=False):
    if _engine(path) == "DuckDB":
        if find_spec("duckdb") is None:
            raise RuntimeError("DuckDB is unavailable. Install duckdb or configure a .sqlite3 warehouse path.")
        import duckdb
        connection = duckdb.connect(str(path), read_only=not write)
    else:
        if write:
            path.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(path, timeout=25)
            connection.execute("PRAGMA busy_timeout=25000")
            connection.execute("PRAGMA journal_mode=WAL")
        else:
            connection = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=25)
    try:
        yield connection
    finally:
        connection.close()


def rows(connection, sql, parameters=()):
    cursor = connection.execute(sql, parameters)
    names = [description[0] for description in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]


def table_columns(name):
    spec = TABLES[name]
    primary = [("_key", "TEXT PRIMARY KEY"), ("source_entity", "TEXT"), ("source_position", "TEXT"), ("source_record_id", "TEXT")]
    fields = [(field, "BOOLEAN" if column.kind == "bool" else "TEXT") for field, column in spec.fields.items()]
    amounts = [(field + "_minor", "BIGINT") for field, column in spec.fields.items() if column.kind == "money"]
    additions = []
    if name in INHERITED_DATE:
        additions.append(("date", "TEXT"))
    if name in PAYMENT_TABLES:
        additions.append(("date_inferred_from_parent", "BOOLEAN"))
    if name == "products":
        additions.append(("category_key", "TEXT"))
    return primary + fields + amounts + additions


def table_ddl(name):
    columns = ", ".join(f'"{column}" {kind}' for column, kind in table_columns(name))
    return f'CREATE TABLE IF NOT EXISTS "{name}" ({columns})'


def view_ddl(name):
    backing = VIEWS.get(name)
    if backing:
        return f'CREATE VIEW "{name}" AS SELECT * FROM "{backing}"'
    return SPECIAL_SQL[name]


def schema_statements():
    indexes = [
        f'CREATE INDEX IF NOT EXISTS "ix_{table}_{field}" ON "{table}" ("{field}")'
        for table, spec in TABLES.items() for field in ("id", *spec.relationship)
    ]
    views = [view_ddl(name).replace("CREATE VIEW ", "CREATE VIEW IF NOT EXISTS ", 1) for name in (*VIEWS, *SPECIAL_VIEWS)]
    return [*META_DDL, *(table_ddl(name) for name in TABLES), *indexes, *views]


def initialize(connection):
    for statement in schema_statements():
        connection.execute(statement)
    invoice_columns = {column[0] for column in connection.execute("SELECT * FROM invoices LIMIT 0").description}
    if "recorded_sales_name" not in invoice_columns:
        connection.execute("ALTER TABLE invoices ADD COLUMN recorded_sales_name TEXT")
    connection.commit()


def get_state(connection, state_key, default=None):
    row = connection.execute("SELECT value FROM warehouse_state WHERE state_key=?", (state_key,)).fetchone()
    return json.loads(row[0]) if row else default


def set_state(connection, state_key, value):
    connection.execute("DELETE FROM warehouse_state WHERE state_key=?", (state_key,))
    connection.execute("INSERT INTO warehouse_state VALUES (?,?)", (state_key, canonical_json(value)))


def read_backup(path):
    if path.suffix.casefold() == ".zip":
        try:
            with ZipFile(path) as source:
                files = [item for item in source.infolist() if not item.is_dir() and item.filename.casefold().endswith(".json") and "__macosx" not in item.filename.casefold()]
                if len(files) != 1:
                    raise ValueError("A retail backup ZIP must contain exactly one JSON file.")
                if files[0].file_size > MAX_SOURCE_BYTES:
                    raise ValueError("The JSON backup exceeds the configured ingestion size limit.")
                return source.read(files[0])
        except BadZipFile as error:
            raise ValueError("The retail backup ZIP is invalid.") from error
    if path.suffix.casefold() not in {".json"} | TABULAR:
        raise ValueError("Use a JSON/ZIP snapshot, UTF-8 named CSV, XLSX or standalone SQLite database.")
    if path.suffix.casefold() in {".db", ".sqlite", ".sqlite3"}:
        journal = (Path(f"{path}-wal"), Path(f"{path}-journal"))
        if any(sidecar.is_file() and sidecar.stat().st_size for sidecar in journal):
            raise ValueError("Use a standalone SQLite backup with committed data rather than an active journal.")
    if path.stat().st_size > MAX_SOURCE_BYTES:
        raise ValueError("The JSON backup exceeds the configured ingestion size limit.")
    return path.read_bytes()


def parse_backup(contents):
    def reject_constant(_):
        raise ValueError("The backup contains a non-finite JSON numeric value.")

    def unique_keys(items):
        result = dict(items)
        if len(result) != len(items):
            raise ValueError("The JSON backup contains duplicate object keys.")
        return result

    try:
        payload = json.loads(contents.decode("utf-8-sig"), parse_float=Decimal,
                             parse_constant=reject_constant, object_pairs_hook=unique_keys)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("The backup is not valid UTF-8 JSON.") from error
    return payload, source_store_map(payload)


def summary_for(transform):
    metrics = {}
    for name in METRICS:
        checked = transform.counters[name]["checked"]
        passed = transform.counters[name]["passed"]
        metrics[name] = {"passed": passed, "checked": checked, "percent": round(100 * passed / checked, 4) if checked else None}
    by_entity = Counter(issue["entity"] for issue in transform.issues.values())
    by_severity = Counter(issue["severity"] for issue in transform.issues.values())
    loaded = sum(map(len, transform.rows.values()))
    source_totals = sum(len(records) for records in transform.stores.values())
    lineage = {}
    for table, spec in TABLES.items():
        extracted = transform.extractions[table]
        loaded_table = len(transform.rows[table])
        lineage[table] = {
            "source": spec.source,
            "grain": spec.grain,
            "extracted": extracted,
            "loaded": loaded_table,
            "rejected": extracted - loaded_table,
            "nested": bool(spec.parent),
        }
    return {
        "source_loaded": True,
        "total_records": source_totals,
        "total_records_inspected": source_totals,
        "curated_records": loaded,
        "quarantined_records": len(transform.quarantine),
        "quality_metrics": metrics,
        **{name: metric["percent"] for name, metric in metrics.items()},
        "issue_count": len(transform.issues),
        "by_entity": dict(sorted(by_entity.items())),
        "by_severity": dict(by_severity),
        "source_inventory": transform.inventory,
        "data_dictionary": transform.dictionary,
        "reconciliation": lineage,
        "currency_policy": "EGP reporting context, because monetary records do not declare a currency. Explicit non-EGP source values are flagged and require separate review.",
    }


def stage_projection(table, source_record):
    indexed = index(source_record)
    return {
        field: safe_evidence(pick(indexed, column.aliases), column.kind)
        for field, column in TABLES[table].fields.items()
        if pick(indexed, column.aliases) is not None
    }


def stage_records(transform):
    staged = []
    for table, spec in TABLES.items():
        for row in transform.rows[table]:
            original = original_for(transform, table, row)
            digest = sha256(canonical_json(source_fingerprint_input(original)).encode("utf-8")).hexdigest()
            staged.append((row["_key"], spec.source, row["source_position"], digest, canonical_json(stage_projection(table, original))))
    return staged


def synchronize(connection, table, columns, incoming, batch_size):
    """Apply row-key deltas inside the caller's snapshot transaction."""
    fields = ", ".join(f'"{column}"' for column in columns)
    existing = {row[0]: tuple(row) for row in connection.execute(f'SELECT {fields} FROM "{table}"').fetchall()}
    pending = {row[0]: row for row in incoming}
    if len(pending) != len(incoming):
        raise ValueError("The curated batch has duplicate row keys.")
    removed = [(key,) for key, row in existing.items() if pending.get(key) != row]
    updated = [row for key, row in pending.items() if existing.get(key) != row]
    statement = f'DELETE FROM "{table}" WHERE "{columns[0]}"=?'
    for start in range(0, len(removed), batch_size):
        connection.executemany(statement, removed[start:start + batch_size])
    placeholders = ", ".join("?" for _ in columns)
    statement = f'INSERT INTO "{table}" ({fields}) VALUES ({placeholders})'
    for start in range(0, len(updated), batch_size):
        connection.executemany(statement, updated[start:start + batch_size])
    changed = len(existing.keys() & pending.keys()) - (len(pending) - len(updated))
    return {"added": len(updated) - changed, "changed": changed, "removed": len(removed) - changed}


def load_warehouse(connection, transformed, run_id, staged, classifications):
    classified = {row["id"]: row["category"] for row in classifications}
    batch_size = int(os.environ.get("ABO_ETL_BATCH_SIZE", "1000"))
    if not 1 <= batch_size <= 100_000:
        raise ValueError("ETL batch size must be between 1 and 100000.")
    changes = {}
    for name, entries in transformed.rows.items():
        spec = TABLES[name]
        category_ids = {category["id"] for category in transformed.rows["categories"]} if name == "products" else set()
        for row in entries:
            for field, column in spec.fields.items():
                if column.kind == "money":
                    row[field + "_minor"] = minor(row[field])
            if name == "products":
                code = classified.get(row["id"])
                row["category_key"] = (row["category_id"] if row["category_id"] in category_ids else
                                       f"taxonomy:{code}" if code in TAXONOMY else "__UNCLASSIFIED__")
        cols = [column for column, _ in table_columns(name)]
        changes[name] = synchronize(connection, name, cols,
                                    [tuple(row.get(column) for column in cols) for row in entries], batch_size)

    connection.execute("DELETE FROM dq_issues")
    connection.execute("DELETE FROM dw_quarantine")
    if transformed.issues:
        issue_records = [(key, canonical_json(row)) for key, row in transformed.issues.items()]
        connection.executemany("INSERT INTO dq_issues VALUES (?,?)", issue_records)
        connection.executemany("INSERT INTO dq_issue_history VALUES (?,?,?)", [(run_id, key, payload) for key, payload in issue_records])
    if transformed.quarantine:
        connection.executemany("INSERT INTO dw_quarantine VALUES (?,?)", [(key, canonical_json(row)) for key, row in transformed.quarantine.items()])
    synchronize(connection, "stage_records", ("row_key", "entity", "source_position", "fingerprint", "payload"), staged, batch_size)
    return changes


def run(source_path=None, db_path=None):
    """Ingest a local authorized backup. Refresh and run completion commit atomically."""
    path = _warehouse_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    run_id = str(uuid4())
    started = timestamp()
    begin = perf_counter()
    selected = None
    fingerprint = None
    run_name = None
    try:
        selected = locate_source(source_path)
        run_name = selected.name
        contents = read_backup(selected)
        fingerprint = sha256(contents).hexdigest()
        with WRITE_LOCK, connect(path, write=True) as connection:
            initialize(connection)
            try:
                connection.execute("BEGIN IMMEDIATE" if _engine(path) == "SQLite" else "BEGIN TRANSACTION")
                active = get_state(connection, "active", {})
                demo_mode = bool(os.environ.get("ABO_DEMO") == "1")
                if active and bool(active.get("demo_mode")) != demo_mode:
                    raise ValueError("Demo and authorized records must use separate sources and warehouses.")
                same_fingerprint = active.get("source_fingerprint") == fingerprint and active.get("schema_version") == SCHEMA_VERSION
                if same_fingerprint:
                    warehouse_summary = get_state(connection, "summary", {})
                    run_status = "skipped_unchanged"
                else:
                    if selected.suffix.casefold() in TABULAR:
                        payload = read_tabular(selected, contents, MAX_SOURCE_BYTES)
                        stores = source_store_map(payload)
                        prior = get_state(connection, "summary", {}).get("source_inventory", [])
                        existing = {item["entity"] for item in prior if item["record_count"]}
                        if not existing.issubset(stores):
                            raise ValueError("The import omits existing collections. Use a separate warehouse for partial snapshots.")
                    else:
                        payload, stores = parse_backup(contents)
                    marked_demo = isinstance(payload.get("metadata"), dict) and payload["metadata"].get("abo_demo") is True
                    if demo_mode != marked_demo:
                        raise ValueError("Demo and authorized records must use separate sources and warehouses.")
                    profile = source_profile(stores)
                    transformed = Transform(stores).run()
                    comparison, transformations = compare_layers(transformed)
                    product_names = {row["id"]: safe_evidence(pick(index(original_for(transformed, "products", row)),
                                                                    TABLES["products"].fields["name"].aliases), "name")
                                     for row in transformed.rows["products"] if row["name"] is not None}
                    gold = build_gold(Retail(transformed.rows), product_names)
                    staged = stage_records(transformed)
                    warehouse_summary = summary_for(transformed)
                    if active and all(not group for group in transformed.rows.values()):
                        raise ValueError("The incoming snapshot produced no curated rows. The last committed snapshot was retained.")
                    previous = Counter((row["entity"], row["fingerprint"]) for row in
                                       rows(connection, "SELECT entity,fingerprint FROM stage_records"))
                    incoming = Counter((row[1], row[3]) for row in staged)
                    warehouse_summary["snapshot_delta"] = {"added": sum((incoming - previous).values()),
                                                           "removed": sum((previous - incoming).values()),
                                                           "unchanged": sum((previous & incoming).values())}
                    if connection.execute("SELECT 1 FROM bronze_backups WHERE fingerprint=?", (fingerprint,)).fetchone() is None:
                        archive_hash = sha256()
                        with selected.open("rb") as archive:
                            for chunk in iter(lambda: archive.read(1024 * 1024), b""):
                                archive_hash.update(chunk)
                        connection.execute("INSERT INTO bronze_backups VALUES (?,?,?,?,?,?)",
                                           (fingerprint, timestamp(), archive_hash.hexdigest(), run_name, len(contents), contents))
                    connection.execute("INSERT INTO governed_snapshots VALUES (?,?,?,?,?,?)",
                                       (run_id, fingerprint, SCHEMA_VERSION, canonical_json(profile), canonical_json(comparison), canonical_json(gold)))
                    if transformations:
                        connection.executemany("INSERT INTO silver_transform_audit VALUES (?,?,?,?,?)",
                                               [(run_id, *item) for item in transformations])
                    if demo_mode:
                        for item in warehouse_summary["source_inventory"]:
                            item["documented_count"] = None
                            item["count_matches_documented"] = None
                    latest = max((row["date"] for row in transformed.rows["invoices"] if row["date"] and row["status"] not in {"cancelled", "draft", "void", "rejected"} and not row["is_draft"] and not row["archived"]), default=None)
                    warehouse_summary["observation_date"] = latest
                    warehouse_summary["backup_created_at"] = safe_evidence(payload.get("createdAt"))
                    warehouse_summary["curated_delta"] = load_warehouse(connection, transformed, run_id, staged, gold["taxonomy"])
                    connection.execute("DROP VIEW IF EXISTS dim_category")
                    connection.execute(view_ddl("dim_category"))
                    set_state(connection, "summary", warehouse_summary)
                    run_status = "completed"
                completed = timestamp()
                duration = round(1000 * (perf_counter() - begin))
                loaded = warehouse_summary.get("curated_records", 0)
                rejected = warehouse_summary.get("quarantined_records", 0)
                if run_status == "completed":
                    active = {
                        "run_id": run_id, "source_fingerprint": fingerprint, "source_name": run_name,
                        "schema_version": SCHEMA_VERSION, "demo_mode": demo_mode, "completed_at": completed, "duration_ms": duration,
                        "records_loaded": loaded, "records_rejected": rejected,
                        "data_freshness": warehouse_summary.get("observation_date"),
                    }
                    set_state(connection, "active", active)
                connection.execute("INSERT INTO etl_runs VALUES (?,?,?,?,?,?,?,?,?,?)", (run_id, run_status, started, completed, duration, fingerprint, run_name, loaded, rejected, None))
                connection.commit()
            except Exception:
                connection.rollback()
                raise
        return {
            "run_id": run_id, "status": run_status, "started_at": started, "completed_at": completed,
            "duration_ms": duration, "source_fingerprint": fingerprint, "source_name": run_name,
            "records_loaded": loaded, "records_rejected": rejected, "error": None,
        }
    except Exception as error:
        if isinstance(error, (FileNotFoundError, ValueError)):
            reason = str(error)
        else:
            reason = "Warehouse operation failed. The last committed snapshot was retained."
        completed = timestamp()
        duration = round(1000 * (perf_counter() - begin))
        try:
            with WRITE_LOCK, connect(path, write=True) as connection:
                initialize(connection)
                connection.execute("INSERT INTO etl_runs VALUES (?,?,?,?,?,?,?,?,?,?)", (run_id, "failed", started, completed, duration, fingerprint, run_name, 0, 0, reason))
                connection.commit()
        except (sqlite3.Error, OSError, RuntimeError):
            logging.getLogger(__name__).warning("Could not persist failed ETL run history.")
        return {
            "run_id": run_id, "status": "failed", "started_at": started, "completed_at": completed,
            "duration_ms": duration, "source_fingerprint": fingerprint, "source_name": run_name,
            "records_loaded": 0, "records_rejected": 0, "error": reason,
        }


def empty_summary():
    return {
        "source_loaded": False, "total_records": 0, "total_records_inspected": 0, "curated_records": 0,
        "quarantined_records": 0, "quality_metrics": {name: {"passed": 0, "checked": 0, "percent": None} for name in METRICS},
        **{name: None for name in METRICS}, "issue_count": 0, "by_entity": {}, "by_severity": {},
        "source_inventory": [], "data_dictionary": [], "reconciliation": {}, "observation_date": None,
    }


def audit(db_path=None):
    path = _warehouse_path(db_path)
    summary = empty_summary()
    issues = []
    if path.is_file():
        with connect(path) as connection:
            summary = get_state(connection, "summary", summary)
            actions = {
                item["issue_id"]: item for item in rows(connection, "SELECT issue_id, action, acted_at FROM dq_actions ORDER BY acted_at")
            }
            for issue_row in rows(connection, "SELECT payload FROM dq_issues"):
                issue = json.loads(issue_row["payload"])
                if issue["issue_id"] in actions:
                    action = actions[issue["issue_id"]]
                    issue["review_status"] = action["action"]
                    issue["reviewed_at"] = action["acted_at"]
                issues.append(issue)
    rank = {"critical": 0, "high": 1, "warning": 2, "info": 3}
    issues.sort(key=lambda issue: (rank.get(issue["severity"], 4), issue["entity"], issue["issue_id"]))
    summary["issues"] = issues
    summary["manual_review_count"] = sum(issue["review_status"] == "open" for issue in issues)
    return summary


def scheduler_status(path):
    default = {"active": False, "interval_minutes": None, "last_heartbeat": None}
    try:
        state = json.loads((path.parent / "scheduler.json").read_text(encoding="utf-8"))
        interval = float(state["interval_minutes"])
        heartbeat = datetime.fromisoformat(state["last_heartbeat"].replace("Z", "+00:00"))
        age = (utcnow() - heartbeat).total_seconds()
        active = bool(state["active"] and 0 <= age <= min(75, max(30, interval * 60 + 15)))
        return {"active": active, "interval_minutes": interval, "last_heartbeat": heartbeat.isoformat()}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return default


def table_grain(name):
    if name in SPECIAL_VIEWS:
        return SPECIAL_VIEWS[name]
    return TABLES[VIEWS.get(name, name)].grain


def list_tables(connection=None):
    result = []
    for name in (*TABLES, *VIEWS, *SPECIAL_VIEWS):
        count = connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0] if connection is not None else 0
        result.append({"name": name, "kind": "table" if name in TABLES else "view", "grain": table_grain(name), "count": count})
    return result


def status(db_path=None):
    path = _warehouse_path(db_path)
    active, runs, tables = {}, [], []
    if path.is_file():
        with connect(path) as connection:
            active = get_state(connection, "active", {})
            runs = rows(connection, "SELECT * FROM etl_runs ORDER BY started_at DESC LIMIT 50")
            tables = list_tables(connection)
    return {
        "source_loaded": bool(active), "demo_mode": bool(active.get("demo_mode")), "engine": _engine(path),
        "last_successful_refresh": active.get("completed_at"), "data_freshness": active.get("data_freshness"),
        "source_fingerprint": active.get("source_fingerprint"), "source_name": active.get("source_name"),
        "run_id": active.get("run_id"), "schema_version": active.get("schema_version"),
        "records_loaded": active.get("records_loaded", 0), "records_rejected": active.get("records_rejected", 0),
        "duration_ms": active.get("duration_ms"), "scheduler": scheduler_status(path),
        "runs": runs, "tables": tables or list_tables(),
    }


def snapshot(db_path=None):
    result = {name: [] for name in TABLES}
    path = _warehouse_path(db_path)
    if not path.is_file():
        return result
    with connect(path) as connection:
        connection.execute("BEGIN TRANSACTION")
        for name in TABLES:
            entries = rows(connection, f'SELECT * FROM "{name}" ORDER BY source_position')
            flags = [field for field, column in TABLES[name].fields.items() if column.kind == "bool"]
            flags.append("date_inferred_from_parent")
            for row in entries:
                row.pop("_key", None)
                for flag in flags:
                    if row.get(flag) is not None:
                        row[flag] = bool(row[flag])
            result[name] = entries
    return result


def governed_snapshot(db_path=None, *, fingerprint=None):
    path = _warehouse_path(db_path)
    if not path.is_file():
        return {}
    with connect(path) as connection:
        connection.execute("BEGIN TRANSACTION")
        active = get_state(connection, "active", {})
        if active.get("schema_version") != SCHEMA_VERSION or (fingerprint and active.get("source_fingerprint") != fingerprint):
            return {}
        row = connection.execute("SELECT profile,comparison,gold FROM governed_snapshots WHERE snapshot_id=?",
                                 (active["run_id"],)).fetchone()
        if row is None:
            return {}
        quarantine = [json.loads(item["payload"]) for item in rows(connection, "SELECT payload FROM dw_quarantine ORDER BY quarantine_key")]
        return {**dict(zip(("profile", "comparison", "gold"), map(json.loads, row))), "quarantine": quarantine}


def governed_trace(table, position, db_path=None):
    table = VIEWS.get(table, table)
    if table not in TABLES:
        return None
    path = _warehouse_path(db_path)
    if not path.is_file():
        return None
    with connect(path) as connection:
        connection.execute("BEGIN TRANSACTION")
        active = get_state(connection, "active", {})
        if active.get("schema_version") != SCHEMA_VERSION:
            return None
        key = f"{table}:{position}"
        staged = rows(connection, "SELECT entity,source_position,fingerprint,payload FROM stage_records WHERE row_key=?", (key,))
        if not staged:
            return None
        changes = rows(connection, "SELECT field,method FROM silver_transform_audit WHERE snapshot_id=? AND entity=? AND source_position=? ORDER BY field",
                       (active["run_id"], table, position))
        return {**staged[0], "payload": json.loads(staged[0]["payload"]), "changes": changes, "snapshot": active["source_fingerprint"]}


def inspect_table(table, db_path=None, offset=0, limit=100):
    if table not in CURATED_NAMES:
        raise ValueError("Unknown warehouse table.")
    if not isinstance(offset, int) or offset < 0 or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise ValueError("Use offset ≥0 and a page size from 1 through 500.")
    path = _warehouse_path(db_path)
    grain = table_grain(table)
    canonical = VIEWS.get(table, table)
    relationship = TABLES[canonical].relationship if canonical in TABLES else {}
    records = []
    total = 0
    columns = [name for name, _ in table_columns(canonical) if name != "_key"] if canonical in TABLES else []
    if path.is_file():
        with connect(path) as connection:
            total = connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            cursor = connection.execute(f'SELECT * FROM "{table}" ORDER BY 1 LIMIT ? OFFSET ?', (limit, offset))
            raw_columns = [column[0] for column in cursor.description]
            columns = [column for column in raw_columns if column != "_key"]
            for entry in cursor.fetchall():
                records.append({column: value for column, value in zip(raw_columns, entry) if column != "_key"})
    return {
        "table": table, "columns": columns, "rows": records, "total": total, "offset": offset, "limit": limit,
        "grain": grain, "relationships": relationship,
        "fields": [
            {"name": name, "storage_type": storage_type, "semantic_type": TABLES[canonical].fields[name].kind if name in TABLES[canonical].fields else "metadata"}
            for name, storage_type in table_columns(canonical) if name != "_key"
        ] if canonical in TABLES else [],
    }


def apply_correction(issue_id, db_path=None):
    """Confirm an already-applied safe normalization and persist a review entry."""
    if not isinstance(issue_id, str) or re.fullmatch(r"[0-9a-f]{24}", issue_id) is None:
        raise ValueError("Invalid correction identifier.")
    path = _warehouse_path(db_path)
    if not path.is_file():
        raise ValueError("Load the authorized backup before reviewing corrections.")
    with WRITE_LOCK, connect(path, write=True) as connection:
        previous = connection.execute("SELECT payload FROM dq_issues WHERE issue_id=?", (issue_id,)).fetchone()
        if previous is None:
            raise ValueError("Unknown correction identifier.")
        issue = json.loads(previous[0])
        if issue["rule_id"] != "DQ07" or issue["applied_correction"] is None:
            raise ValueError("Only an automatically correctable transformation can be applied here.")
        previous_review = connection.execute("SELECT acted_at FROM dq_actions WHERE issue_id=? AND action=? ORDER BY acted_at DESC LIMIT 1", (issue_id, "applied")).fetchone()
        if previous_review:
            issue["reviewed_at"] = previous_review[0]
        else:
            issue["reviewed_at"] = timestamp()
            connection.execute("INSERT INTO dq_actions VALUES (?,?,?,?,?)", (str(uuid4()), issue_id, "applied", issue["reviewed_at"], "Confirmed the deterministic curated normalization. Raw and staged source values were preserved."))
            connection.commit()
        issue["review_status"] = "applied"
        return issue


def export_parquet(directory, db_path=None):
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as error:
        raise RuntimeError("PyArrow is required to generate Parquet exports.") from error
    path = _warehouse_path(db_path)
    if not status(path)["source_loaded"]:
        raise ValueError("Load the authorized backup before exporting warehouse tables.")
    output = Path(directory)
    output.mkdir(parents=True, exist_ok=True)
    exported = []
    with connect(path) as connection:
        for table in EXPORT_TABLES:
            records = rows(connection, f'SELECT * FROM "{table}"')
            columns = [column[0] for column in connection.execute(f'SELECT * FROM "{table}" LIMIT 0').description if column[0] != "_key"]
            data = {column: [record[column] for record in records] for column in columns}
            arrow_table = pa.table(data)
            destination = output / (table + ".parquet")
            pq.write_table(arrow_table, destination, compression="snappy")
            exported.append({"table": table, "rows": arrow_table.num_rows, "file": destination.name})
    return exported


def main(argv=None):
    parser = argparse.ArgumentParser(description="Retail intelligence ETL and analytical warehouse")
    parser.add_argument("operation", choices=("run", "status", "audit", "parquet", "schema"))
    parser.add_argument("--source")
    parser.add_argument("--db")
    parser.add_argument("--out")
    arguments = parser.parse_args(argv)
    if arguments.operation == "run":
        result = run(arguments.source, arguments.db)
    elif arguments.operation == "status":
        result = status(arguments.db)
    elif arguments.operation == "audit":
        result = audit(arguments.db)
    elif arguments.operation == "parquet":
        result = export_parquet(arguments.out or PRIVATE / "parquet", arguments.db)
    else:
        statements = "\n\n".join(statement.strip() + ";" for statement in schema_statements()) + "\n"
        if arguments.out:
            Path(arguments.out).write_text(statements, encoding="utf-8")
        else:
            print(statements)
        return 0
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return int(isinstance(result, dict) and result.get("status") == "failed")


if __name__ == "__main__":
    raise SystemExit(main())
