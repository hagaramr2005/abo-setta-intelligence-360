"""Local operational sales records and explicitly approved review decisions."""

from collections import Counter, defaultdict
from contextlib import closing
from datetime import date, datetime, timezone
from decimal import Decimal
from hashlib import sha256
import os
from pathlib import Path
import re
import sqlite3
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .business import UNKNOWN, ZERO, money, observed, rate, total
from .intelligence import receipt_evidence
from .invoice_review import LINK_SCHEMA, saved_links, write_link
from .taxonomy import TAXONOMY, taxonomy_labels
from .warehouse_quality import canonical_json, normalized


Id = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180, pattern=r"^[^/\x00-\x1f\x7f]+$")]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Fingerprint = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]
RequestKey = Annotated[str, StringConstraints(pattern=r"^[a-f0-9-]{36}$")]
Month = Annotated[str, StringConstraints(pattern=r"^[1-9]\d{3}-(0[1-9]|1[0-2])$")]

SCHEMA = (
    LINK_SCHEMA,
    "CREATE TABLE IF NOT EXISTS representatives (id TEXT PRIMARY KEY, name TEXT NOT NULL, branch_id TEXT, territory TEXT, active INTEGER NOT NULL, note TEXT, origin TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS assignments (customer_id TEXT PRIMARY KEY, representative_id TEXT NOT NULL, approved_at TEXT NOT NULL)",
    "CREATE INDEX IF NOT EXISTS ix_assignment_rep ON assignments(representative_id)",
    "CREATE TABLE IF NOT EXISTS targets (representative_id TEXT NOT NULL, month TEXT NOT NULL, target_minor INTEGER NOT NULL, PRIMARY KEY(representative_id,month))",
    "CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, representative_id TEXT NOT NULL, customer_id TEXT NOT NULL, due TEXT NOT NULL, kind TEXT NOT NULL, title TEXT NOT NULL, completed_at TEXT)",
    "CREATE INDEX IF NOT EXISTS ix_tasks_rep_due ON tasks(representative_id,due)",
    "CREATE TABLE IF NOT EXISTS decisions (snapshot TEXT NOT NULL, queue TEXT NOT NULL, id TEXT NOT NULL, status TEXT NOT NULL, category TEXT, subcategory TEXT, note TEXT, reviewed_at TEXT NOT NULL, PRIMARY KEY(snapshot,queue,id))",
    "CREATE TABLE IF NOT EXISTS entity_aliases (snapshot TEXT NOT NULL, entity TEXT NOT NULL, alias_id TEXT NOT NULL, canonical_id TEXT NOT NULL, candidate_id TEXT NOT NULL, PRIMARY KEY(snapshot,entity,alias_id))",
    "CREATE TABLE IF NOT EXISTS operations_log (event_id INTEGER PRIMARY KEY, request_key TEXT NOT NULL UNIQUE, request_hash TEXT NOT NULL, action TEXT NOT NULL, subject TEXT NOT NULL, occurred_at TEXT NOT NULL, payload TEXT NOT NULL)",
    "CREATE INDEX IF NOT EXISTS ix_operations_subject ON operations_log(subject)",
)


class CommandBase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_key: RequestKey
    snapshot: Fingerprint


class Profile(CommandBase):
    action: Literal["profile"]
    id: Id | None = None
    name: Text
    branch_id: Id | None = None
    territory: Text | None = None
    active: bool = True
    note: str | None = Field(default=None, max_length=500)


class Assignment(CommandBase):
    action: Literal["assignment"]
    customer_id: Id
    representative_id: Id | None
    expected_representative_id: Id | None
    approved: Literal[True]


class Target(CommandBase):
    action: Literal["target"]
    representative_id: Id
    month: Month
    amount: Decimal = Field(gt=0, le=1000000000, decimal_places=2)


class Task(CommandBase):
    action: Literal["task"]
    customer_id: Id
    representative_id: Id
    due: date
    kind: Literal["followup", "collection", "retention", "reactivation"]
    title: Text


class Complete(CommandBase):
    action: Literal["complete_task"]
    id: Id


class Review(CommandBase):
    action: Literal["review"]
    queue: Literal["taxonomy", "entity_candidates", "anomalies"]
    id: Id
    status: Literal["approved", "unclassified", "acknowledged", "dismissed", "confirmed_error", "needs_resolution", "approve_alias"]
    category: Id | None = None
    subcategory: Id | None = None
    canonical_id: Id | None = None
    note: str | None = Field(default=None, max_length=500)


class LineComponent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: Id
    quantity: Decimal = Field(gt=0, le=1000000, decimal_places=4, allow_inf_nan=False)
    unit_price: Decimal = Field(ge=0, le=1000000000, decimal_places=2, allow_inf_nan=False)


class LinkInvoice(CommandBase):
    action: Literal["link_invoice"]
    kind: Literal["branch", "representative", "product_alias", "split_line"]
    subject: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300, pattern=r"^[^\x00-\x1f\x7f]+$")]
    decision: Literal["confirm", "entry_operator", "clear"]
    approved: Literal[True]
    expected_revision: RequestKey | None
    target_id: Id | None = None
    unit: Literal["standard", "amount_only"] | None = None
    components: list[LineComponent] = Field(default_factory=list, max_length=12)
    evidence: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


Command = Annotated[Profile | Assignment | Target | Task | Complete | Review | LinkInvoice, Field(discriminator="action")]


def database_path():
    from .warehouse import ROOT, _warehouse_path

    runtime = os.environ.get("ABO_RUNTIME")
    directory = Path(runtime) if runtime else _warehouse_path().parent if os.environ.get("ABO_DB") else ROOT / "runtime"
    return directory / "sales_operations.sqlite3"


def list_rows(connection, sql, values=()):
    return [dict(row) for row in connection.execute(sql, values)]


def operational_state(retail, snapshot, connection=None):
    result = {
        "representatives": {key: {"id": key, "name": row["name"], "branch_id": row["branch_id"],
                                   "active": row["active"] is not False, "origin": "source",
                                   "source_active": row["active"], "source_target": row["target"], "territory": None}
                            for key, row in retail.representatives.items()},
        "assignments": {}, "targets": [], "tasks": [], "decisions": {}, "aliases": [], "events": [], "invoice_links": {},
    }
    if connection is not None:
        for profile in list_rows(connection, "SELECT * FROM representatives ORDER BY name,id"):
            base = result["representatives"].get(profile["id"])
            if profile["origin"] == "source_override" and not base:
                continue
            result["representatives"][profile["id"]] = {**(base or {}), **profile, "active": bool(profile["active"])}
        result["assignments"] = {row["customer_id"]: row for row in list_rows(connection, "SELECT * FROM assignments")}
        result["targets"] = list_rows(connection, "SELECT * FROM targets ORDER BY month DESC,representative_id")
        result["tasks"] = list_rows(connection, "SELECT * FROM tasks ORDER BY due,id")
        result["decisions"] = {(row["queue"], row["id"]): row for row in list_rows(connection, "SELECT * FROM decisions WHERE snapshot=?", (snapshot,))}
        result["aliases"] = list_rows(connection, "SELECT entity,alias_id,canonical_id,candidate_id FROM entity_aliases WHERE snapshot=? ORDER BY entity,alias_id", (snapshot,))
        result["events"] = list_rows(connection, "SELECT event_id,action,subject,occurred_at FROM operations_log ORDER BY event_id DESC LIMIT 100")
        result["invoice_links"] = saved_links(connection, snapshot)
        return result
    path = database_path()
    if not path.is_file():
        return result
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        exists = db.execute("SELECT 1 FROM sqlite_master WHERE name='operations_log'").fetchone()
        return operational_state(retail, snapshot, db) if exists else result


def apply_command(connection, body, retail, state, available, now):
    if isinstance(body, LinkInvoice):
        return write_link(connection, body, retail, state["invoice_links"], now)
    reps = state["representatives"]

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    def can_assign(key):
        representative = reps.get(key)
        return bool(representative and representative["active"])

    if isinstance(body, Profile):
        key = body.id or ("rep-" + uuid4().hex)
        require(not body.id or key in reps, "Representative unavailable.")
        require(not body.branch_id or body.branch_id in retail.branches, "Unknown branch.")
        name = normalized(body.name, "name")
        require(name, "Enter a valid representative name.")
        origin = "source_override" if key in retail.representatives else "operational"
        connection.execute("INSERT INTO representatives VALUES (?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,"
                           "branch_id=excluded.branch_id,territory=excluded.territory,active=excluded.active,note=excluded.note",
                           (key, name, body.branch_id, body.territory, body.active, body.note, origin))
        return key
    if isinstance(body, Assignment):
        require(body.customer_id in retail.customers, "Unknown customer.")
        current = state["assignments"].get(body.customer_id, {}).get("representative_id")
        require(current == body.expected_representative_id, "The current assignment changed. Refresh before approving.")
        if body.representative_id:
            require(can_assign(body.representative_id), "Select an active representative.")
            connection.execute("INSERT INTO assignments VALUES (?,?,?) ON CONFLICT(customer_id) DO UPDATE SET "
                               "representative_id=excluded.representative_id,approved_at=excluded.approved_at",
                               (body.customer_id, body.representative_id, now))
        else:
            connection.execute("DELETE FROM assignments WHERE customer_id=?", (body.customer_id,))
        return body.customer_id
    if isinstance(body, Target):
        require(can_assign(body.representative_id), "Select an active representative.")
        require(body.month >= now[:7], "Set an operational target for the current or a future month.")
        connection.execute("INSERT INTO targets VALUES (?,?,?) ON CONFLICT(representative_id,month) DO UPDATE SET target_minor=excluded.target_minor",
                           (body.representative_id, body.month, int(body.amount * 100)))
        return body.representative_id
    if isinstance(body, Task):
        require(body.customer_id in retail.customers and can_assign(body.representative_id), "Select a customer and active representative.")
        require(state["assignments"].get(body.customer_id, {}).get("representative_id") == body.representative_id,
                "Approve the customer's assignment before scheduling work.")
        key = "task-" + uuid4().hex
        connection.execute("INSERT INTO tasks VALUES (?,?,?,?,?,?,NULL)",
                           (key, body.representative_id, body.customer_id, str(body.due), body.kind, body.title))
        return key
    if isinstance(body, Complete):
        task = next((row for row in state["tasks"] if row["id"] == body.id), None)
        require(task, "Task unavailable.")
        connection.execute("UPDATE tasks SET completed_at=COALESCE(completed_at,?) WHERE id=?", (now, body.id))
        return body.id
    record = available.get(body.queue, {}).get(body.id)
    require(record, "Review candidate unavailable in the active snapshot.")
    choices = {"taxonomy": {"approved", "unclassified"}, "entity_candidates": {"acknowledged", "dismissed", "needs_resolution", "approve_alias"},
               "anomalies": {"acknowledged", "dismissed", "confirmed_error"}}
    require(body.status in choices[body.queue], "Invalid review decision for this queue.")
    if body.queue == "taxonomy" and body.status == "approved":
        require(body.category in TAXONOMY or (body.category == "source" and record["source_category"]), "Select a supported category.")
        require(not body.subcategory or body.category in TAXONOMY and body.subcategory in TAXONOMY[body.category][2], "Invalid subcategory for this category.")
    else:
        require(body.category is None and body.subcategory is None, "Only approved taxonomy decisions can select a category.")
    if body.status in {"confirmed_error", "needs_resolution", "approve_alias"}:
        require(bool((body.note or "").strip()), "Add review evidence for this decision.")
    if body.status == "approve_alias":
        left, right = record["left_id"], record["right_id"]
        require(body.canonical_id in {left, right}, "Select one of the two records as the canonical entity.")
        alias = right if body.canonical_id == left else left
        current = [row for row in state["aliases"] if row["entity"] == record["entity"] and row["candidate_id"] != body.id]
        require(not any(row["alias_id"] in {alias, body.canonical_id} or row["canonical_id"] == alias for row in current),
                "Resolve the existing identity mapping before approving an overlapping alias.")
        connection.execute("DELETE FROM entity_aliases WHERE snapshot=? AND candidate_id=?", (body.snapshot, body.id))
        connection.execute("INSERT INTO entity_aliases VALUES (?,?,?,?,?)",
                           (body.snapshot, record["entity"], alias, body.canonical_id, body.id))
    else:
        require(body.canonical_id is None, "Canonical identity is only used when approving an alias.")
        if body.queue == "entity_candidates":
            connection.execute("DELETE FROM entity_aliases WHERE snapshot=? AND candidate_id=?", (body.snapshot, body.id))
    connection.execute("INSERT INTO decisions VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(snapshot,queue,id) DO UPDATE SET "
                       "status=excluded.status,category=excluded.category,subcategory=excluded.subcategory,note=excluded.note,reviewed_at=excluded.reviewed_at",
                       (body.snapshot, body.queue, body.id, body.status, body.category, body.subcategory, body.note, now))
    return body.id


def execute(body, retail, snapshot, available):
    if not snapshot or body.snapshot != snapshot:
        raise ValueError("The active source changed. Refresh and review the current snapshot.")
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    payload = canonical_json(body.model_dump(mode="json", exclude={"request_key"}))
    digest = sha256(payload.encode()).hexdigest()
    with closing(sqlite3.connect(path, timeout=10)) as connection, connection:
        connection.row_factory = sqlite3.Row
        connection.execute("BEGIN IMMEDIATE")
        for statement in SCHEMA:
            connection.execute(statement)
        previous = connection.execute("SELECT request_hash,subject,occurred_at FROM operations_log WHERE request_key=?",
                                      (body.request_key,)).fetchone()
        if previous:
            if previous["request_hash"] != digest:
                raise ValueError("This request key has already been used for another edit.")
            return {"id": previous["subject"], "occurred_at": previous["occurred_at"], "replayed": True}
        state = operational_state(retail, snapshot, connection)
        subject = apply_command(connection, body, retail, state, available, now)
        connection.execute("INSERT INTO operations_log(request_key,request_hash,action,subject,occurred_at,payload) VALUES (?,?,?,?,?,?)",
                           (body.request_key, digest, body.action, subject, now, payload))
        return {"id": subject, "occurred_at": now, "replayed": False}


def reviewed_rows(rows, queue, decisions):
    result = []
    for original in rows:
        review = decisions.get((queue, original["id"]))
        row = dict(original)
        if review:
            row.update(review_status=review["status"], review_note=review["note"], reviewed_at=review["reviewed_at"])
            if queue == "taxonomy":
                row.update(category=review["category"], subcategory=review["subcategory"], method="human_review",
                           certainty="approved" if review["status"] == "approved" else "unclassified",
                           category_label=None, category_ar=None, subcategory_label=None, subcategory_ar=None)
                row.update(taxonomy_labels(review["category"], review["subcategory"]))
        result.append(row)
    return result


def assignment_suggestions(retail, state, segments):
    reps = state["representatives"]
    active = [key for key, rep in reps.items() if rep["active"]]
    workload = Counter(row["representative_id"] for key, row in state["assignments"].items() if key in retail.customers)
    candidates = []
    def priority_for(customer):
        return "collection" if customer.get("payment_followup") else (
            "retention" if customer["segment"] in {"VIP Customers", "High-Value At-Risk Customers", "At Risk"} else
            "reactivation" if customer["segment"] == "Inactive Customers" else "followup")

    priorities = {"collection": 0, "retention": 1, "reactivation": 2, "followup": 3}
    projected = workload.copy()
    for customer in sorted(segments, key=lambda row: (priorities[priority_for(row)], row["id"])):
        key, branch = customer["id"], customer.get("branch_id")
        current = state["assignments"].get(key, {}).get("representative_id")
        if current in active:
            continue
        same_branch = [rep for rep in active if branch in retail.branches and reps[rep]["branch_id"] == branch]
        candidate = min(same_branch or active, key=lambda rep: (projected[rep], workload[rep], rep), default=None)
        reason = "matched_branch_lowest_workload" if same_branch else "lowest_workload_branch_unverified" if candidate else "no_active_representative"
        priority = priority_for(customer)
        if candidate:
            projected[candidate] += 1
        candidates.append({"id": key, "customer": customer["customer"], "branch_id": branch, "current_rep": current,
                           "representative_id": candidate, "representative": reps[candidate]["name"] if candidate else None,
                           "workload": workload[candidate] if candidate else None, "projected_load": projected[candidate] if candidate else None,
                           "reason": reason, "priority": priority,
                           "segment": customer["segment"], "open_balance": customer.get("open_balance"), "review_status": "pending"})
    return candidates


def representative_performance(retail, sales, state, scope):
    groups, monthly, branches = defaultdict(list), defaultdict(list), defaultdict(list)
    rep_ids = set(retail.representatives)
    for invoice in sales:
        key = invoice["representative_id"] if invoice["representative_id"] in rep_ids else UNKNOWN
        groups[key].append(invoice)
        if invoice["date"]:
            monthly[(key, invoice["date"][:7])].append(invoice)
        branches[(key, invoice["branch_id"])].append(invoice)
    assignments = Counter(row["representative_id"] for key, row in state["assignments"].items() if key in retail.customers)
    tasks = defaultdict(list)
    for row in state["tasks"]:
        if scope.contains(row["due"]):
            tasks[row["representative_id"]].append(row)
    thresholds = (125, 110, 100)
    values = os.environ.get("ABO_REP_PERFORMANCE_CUTS", "")
    if re.fullmatch(r"\d{1,3},\d{1,3},\d{1,3}", values):
        parsed = tuple(map(int, values.split(",")))
        if parsed[0] > parsed[1] > parsed[2] > 0:
            thresholds = parsed

    def metrics(rows):
        counted = Counter(row["customer_id"] for row in rows if row["customer_id"] in retail.customers)
        linked = [row for row in rows if receipt_evidence(retail, row)] if scope.product is None else []
        invoiced = observed(row["billed"] if scope.product is None else row["net"] for row in rows)
        return {"invoices": len(rows), "billed": invoiced, "receipt_coverage": rate(len(linked), len(rows)),
                "paid": observed(row["paid"] for row in linked), "balance": observed(row["balance"] for row in linked),
                "customers_served": len(counted) if rows else None, "repeat_rate": rate(sum(n > 1 for n in counted.values()), len(counted)),
                "average_invoice": money(invoiced / len(rows)) if invoiced is not None and
                all((row["billed"] if scope.product is None else row["net"]) is not None for row in rows) else None}

    def name(key):
        return state["representatives"].get(key, {}).get("name") or "Unassigned"

    summary = []
    for key in sorted(state["representatives"].keys() | {UNKNOWN}):
        profile = state["representatives"].get(key, {})
        if scope.branch and key != UNKNOWN and profile.get("branch_id") != scope.branch and not groups[key]:
            continue
        if scope.representative and key != scope.representative:
            continue
        current_tasks = tasks[key]
        relevant_assignments = {customer for customer, row in state["assignments"].items()
                                if row["representative_id"] == key and customer in retail.customers}
        served = {row["customer_id"] for row in groups[key]}
        summary.append({"id": key, "representative": name(key), "origin": profile.get("origin", "unassigned"),
                        **metrics(groups[key]), "assigned": assignments[key], "due_tasks": len(current_tasks),
                        "assignment_coverage": rate(len(relevant_assignments & served), len(relevant_assignments)) if groups[key] else None,
                        "completed": sum(bool(row["completed_at"]) for row in current_tasks),
                        "completion_pct": rate(sum(bool(row["completed_at"]) for row in current_tasks), len(current_tasks)),
                        "classification": "Insufficient Data"})
    selected_targets = {(row["representative_id"], row["month"]): Decimal(row["target_minor"]) / 100 for row in state["targets"]}
    trends = []
    for key, month in sorted(monthly.keys() | selected_targets.keys(), key=lambda item: (item[1], item[0]), reverse=True):
        rows = monthly[(key, month)]
        target = selected_targets.get((key, month))
        first = date.fromisoformat(month + "-01")
        if not rows and (scope.start and month < str(scope.start)[:7] or scope.end and month > str(scope.end)[:7] or
                         scope.representative and key != scope.representative or scope.branch and
                         state["representatives"].get(key, {}).get("branch_id") != scope.branch):
            continue
        first_next = date(first.year + (first.month == 12), first.month % 12 + 1, 1)
        observed_month = bool(retail.first and retail.last and retail.first <= first and retail.last >= first_next)
        fully_scoped = (scope.start is None or scope.start <= first) and (scope.end is None or scope.end.toordinal() >= first_next.toordinal() - 1)
        unrestricted = not any((scope.customer, scope.branch, scope.product, scope.supplier, scope.status))
        data = metrics(rows)
        achievement = rate(data["billed"], target) if target and observed_month and fully_scoped and unrestricted else None
        classification = "Insufficient Data" if achievement is None else (
            "Top Performer" if achievement >= thresholds[0] else "High Performer" if achievement >= thresholds[1] else
            "On Target" if achievement >= thresholds[2] else "Needs Improvement")
        trends.append({"id": f"{key}:{month}", "representative": name(key), "representative_id": key, "month": month,
                       **data, "target": target, "achievement": achievement, "classification": classification})
    branch_rows = [{"id": f"{rep}:{branch}", "representative": name(rep), "branch": retail.display(retail.branches, branch),
                    **metrics(rows)} for (rep, branch), rows in sorted(branches.items())]
    return summary, trends, branch_rows
