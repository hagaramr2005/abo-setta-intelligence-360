"""Verify the release against the supplied December backup and record aggregate-only evidence."""

import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from statistics import median, quantiles
from time import perf_counter
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen

from backend import warehouse
from backend.advanced_views import PAGES
from backend.copilot import INTENTS
from scripts.verify_original import FINGERPRINT, amount, require


def money_check(connection, raw):
    def sum_minor(rows, field):
        values = [row[field] for row in rows if row.get(field) is not None]
        return sum(int(amount(value) * 100) for value in values) if values else None

    collections = {
        "invoice_total": (raw["invoices"], "total", "invoices", "total_minor"),
        "invoice_line_total": ([line for row in raw["invoices"] for line in row["items"]], "lineTotal", "invoice_items", "total_minor"),
        "invoice_allocations": ([line for row in raw["invoices"] for line in row.get("payments", [])], "amount", "invoice_payments", "amount_minor"),
        "purchase_total": (raw["supplierPurchases"], "total", "purchases", "total_minor"),
        "purchase_line_total": ([line for row in raw["supplierPurchases"] for line in row["items"]], "lineTotal", "purchase_items", "total_minor"),
        "purchase_allocations": ([line for row in raw["supplierPurchases"] for line in row.get("payments", [])], "amount", "purchase_payments", "amount_minor"),
        "recorded_return_value": (raw["returns"], "returnedValue", "returns", "returned_value_minor"),
        "recorded_replacement_value": (raw["returns"], "replacementValue", "returns", "replacement_value_minor"),
        "operating_expenses": (raw["expenses"], "amount", "expenses", "amount_minor"),
        "ledger_amount": (raw["ledger"], "amount", "ledger", "amount_minor"),
    }
    result = {}
    for label, (records, field, table, column) in collections.items():
        source = sum_minor(records, field)
        curated = connection.execute(f"SELECT SUM({column}) FROM {table}").fetchone()[0]
        require(source == curated, "Source-to-Silver discrepancy: " + label)
        result[label] = {"source_minor": source, "silver_minor": curated, "difference_minor": 0}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--base", default="http://127.0.0.1:8765")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    url = urlsplit(args.base)
    require(url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1"}, "Use an HTTP loopback service.")
    contents = warehouse.read_backup(args.source.resolve())
    fingerprint = sha256(contents).hexdigest()
    require(fingerprint == FINGERPRINT, "Expected the supplied December backup.")
    raw = json.loads(contents.decode("utf-8-sig"), parse_float=Decimal)["stores"]
    state = warehouse.status(args.db)
    require(state["source_fingerprint"] == fingerprint and not state["demo_mode"], "Original source warehouse required.")
    snapshot = warehouse.governed_snapshot(args.db)
    require(bool(snapshot), "Run the governed ETL before validation.")
    audit = warehouse.audit(args.db)
    profile, comparison, gold = snapshot["profile"], snapshot["comparison"], snapshot["gold"]
    require(set(profile) == set(raw), "Collection discovery differs from the source.")

    def get(path, params=None):
        query = "?" + urlencode(params) if params else ""
        with urlopen(args.base.rstrip("/") + "/api/" + path + query, timeout=60) as response:
            return json.load(response)

    timings = {}
    views = {}
    for page in sorted(PAGES | {"executive", "finance"}):
        samples = []
        for _ in range(9):
            begin = perf_counter()
            view = get("view/" + page)
            samples.append(round(1000 * (perf_counter() - begin), 2))
        require(view["source_loaded"] and not view["demo_mode"], "Unexpected source mode")
        views[page] = view
        timings[page] = {"first_request_ms": samples[0], "warm_median_ms": round(median(samples[1:]), 2),
                         "warm_p95_ms": round(quantiles(samples[1:], n=20, method="inclusive")[18], 2)}
    for intent in INTENTS:
        for language in ("en", "ar"):
            answer = get("copilot", {"intent": intent, "language": language})
            require(answer["snapshot"] == fingerprint and answer["method"] == "offline_deterministic", "Copilot snapshot mismatch")
    raw_path = args.db.resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(raw_path, uri=True) as connection:
        require(connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "SQLite integrity check failed.")
        stored = connection.execute("SELECT raw_json, byte_count FROM bronze_backups WHERE fingerprint=?", (fingerprint,)).fetchone()
        require(sha256(stored[0]).hexdigest() == fingerprint and stored[1] == len(contents), "Bronze bytes differ.")
        source_money = money_check(connection, raw)
        differences = connection.execute("SELECT SUM(CASE WHEN header_difference_minor<>0 THEN 1 ELSE 0 END), "
                                         "SUM(CASE WHEN line_difference_minor<>0 THEN 1 ELSE 0 END) "
                                         "FROM v_invoice_reconciliation WHERE status='new'").fetchone()
        payments = {
            "customer_invoices_with_allocations": connection.execute(
                "SELECT COUNT(*) FROM invoices WHERE status='new' AND party_type='customer' AND EXISTS "
                "(SELECT 1 FROM invoice_payments WHERE invoice_id=invoices.id)").fetchone()[0],
            "eligible_purchases_with_allocations": connection.execute(
                "SELECT COUNT(*) FROM purchases WHERE COALESCE(status,'')<>'cancelled' AND EXISTS "
                "(SELECT 1 FROM purchase_payments WHERE purchase_id=purchases.id)").fetchone()[0],
        }
        customer_lines = connection.execute(
            "SELECT COUNT(*) FROM invoice_items AS l JOIN invoices AS i ON l.invoice_id=i.id "
            "WHERE i.status='new' AND i.party_type='customer'").fetchone()[0]
        linked_customer_lines = connection.execute(
            "SELECT COUNT(*) FROM invoice_items AS l JOIN invoices AS i ON l.invoice_id=i.id "
            "JOIN products AS p ON l.product_id=p.id WHERE i.status='new' AND i.party_type='customer' AND COALESCE(l.manual,0)=0").fetchone()[0]
    classified = sum(bool(row["category"]) for row in gold["taxonomy"])
    dispositions = {row["key"]: row["rows"] for row in views["engineering"]["tables"]}
    anomaly_methods = Counter(row["method"] for row in dispositions["anomalies"])
    duplicates = Counter(issue["rule_id"] for issue in audit["issues"] if issue["rule_id"] in {"DQ03", "DQ04"})
    totals = comparison["totals"]
    stats = {
        "source": {"fingerprint": fingerprint, "collections": len(profile), "records": audit["total_records"],
                   "profiled_fields": sum(len(row["fields"]) for row in profile.values()),
                   "top_level_exact_copies": sum(row["exact_copies"] for row in profile.values()),
                   "top_level_conflicting_ids": sum(row["conflicting_ids"] for row in profile.values())},
        "silver": {"curated_rows": audit["curated_records"], "quarantined": audit["quarantined_records"],
                   "by_table": {key: item["loaded"] for key, item in audit["reconciliation"].items()},
                   "quality_findings": audit["issue_count"], "quality_severity": audit["by_severity"],
                   "validation_scorecard": audit["quality_metrics"], "deduplicated_exact_copies": duplicates["DQ03"],
                   "conflicting_id_findings": duplicates["DQ04"], "mapping_methods": comparison["methods"],
                   "unmatched_reference_count": sum(item["violations"] for item in comparison["relationships"]),
                   "comparison": {**totals, "missing_before": totals["checked"] - totals["before"], "missing_after": totals["checked"] - totals["after"]},
                   "missing_reasons": dict(sum((Counter(row["reasons"]) for row in comparison["fields"]), Counter()))},
        "gold": {"analytical_rows": {key: len(value) for key, value in gold.items() if isinstance(value, list)},
                 "feature_definitions": len(dispositions["features"]), "catalog_products": len(gold["taxonomy"]),
                 "catalog_classified": classified, "catalog_unclassified": len(gold["taxonomy"]) - classified,
                 "customer_segments": dict(Counter(row["segment"] for row in gold["customer_segments"])),
                 "repeat_customer_rate": gold["repeat_purchase_rate"],
                 "supplier_segments": dict(Counter(row["segment"] for row in gold["supplier_segments"])),
                 "representatives_in_source": len(raw["sales"]), **gold["representative_coverage"], "customer_invoice_lines": customer_lines,
                 "catalog_linked_customer_invoice_lines": linked_customer_lines, "inventory_abc_profiles": sum(bool(row["abc"]) for row in gold["inventory_features"]),
                 "inventory_xyz_profiles": sum(bool(row["xyz"]) for row in gold["inventory_features"]),
                 "duplicate_candidate_pairs": len(gold["entity_candidates"]), "anomaly_signals": len(dispositions["anomalies"]),
                 "anomaly_methods": dict(anomaly_methods),
                 "confirmed_data_errors": sum(row["review_status"] == "confirmed_error" for row in dispositions["anomalies"])},
        "finance": {"explicit_field_checks": source_money, "eligible_header_differences": differences[0],
                    "eligible_line_differences": differences[1], **payments},
        "verification": {"schema_version": state["schema_version"], "sqlite_integrity": "ok", "etls": [
                    {"status": row["status"], "duration_ms": row["duration_ms"]} for row in state["runs"][:2]],
                    "original_bronze_bytes_verified": len(contents), "response_times": timings,
                    "copilot_requests": len(INTENTS) * 2, "governed_report_apis": len(PAGES)},
    }
    args.output.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(profile)} collections, {len(PAGES)} governed reports, {len(INTENTS) * 2} Copilot requests, "
          f"{len(source_money)} independent monetary field checks. Aggregate evidence saved to {args.output}.")


if __name__ == "__main__":
    main()
