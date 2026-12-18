"""Loopback API and single-process browser application."""

from collections import OrderedDict
from contextlib import closing
from csv import DictWriter
from datetime import date, datetime, timezone
from decimal import Decimal
from io import StringIO
import os
import logging
from pathlib import Path
import sqlite3
from threading import RLock, Thread
from time import monotonic, perf_counter
from uuid import uuid4
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Path as ApiPath, Query, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import access, advanced_views, commerce, operations, semantic, studio, warehouse
from .copilot import answer, INTENTS
from .business import Retail, Scope, eid
from .views import PAGE_NAMES, Reports, display_page, visible_invoice_rows


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "frontend" / "dist"
RESEARCH_DATA = "Abo Setta backup · realistic fictional names"
Identifier = Annotated[str, ApiPath(min_length=1, max_length=180, pattern=r"^[^/\\\x00-\x1f\x7f]+$")]
ReviewID = Annotated[str, ApiPath(min_length=24, max_length=24, pattern=r"^[0-9a-f]{24}$")]
TextFilter = Annotated[str | None, Query(max_length=180)]

app = FastAPI(title="ABU SITTA OS — The Living Business Intelligence System", version="3.0.0", docs_url=None, redoc_url=None, openapi_url="/api/v1/openapi.json")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


@app.middleware("http")
async def local_security(request: Request, call_next):
    start = perf_counter()
    request_id = uuid4().hex
    path = request.url.path
    logical = path.replace("/api/v1/", "/api/", 1) if path.startswith("/api/v1/") else path
    public = {"/api/health", "/api/ready", "/api/session", "/api/session/login", "/api/session/logout"}
    if logical.startswith("/api/") and logical not in public:
        request.state.identity = access.identity(request)
        if not request.state.identity:
            return JSONResponse({"detail": "يلزم تسجيل الدخول.", "request_id": request_id}, status_code=401)
        if not access.allowed(logical, request.method, request.state.identity[1]):
            return JSONResponse({"detail": "الصلاحية غير متاحة.", "request_id": request_id}, status_code=403)
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        host = request.headers.get("host", "")
        origin = request.headers.get("origin")
        if origin not in {None, f"{request.url.scheme}://{host}"} or request.headers.get("sec-fetch-site") == "cross-site":
            return JSONResponse({"detail": "Write requests must originate from the local application."}, status_code=403)
        if request.headers.get("content-type", "").partition(";")[0].strip().lower() != "application/json":
            return JSONResponse({"detail": "Write requests require a JSON body."}, status_code=415)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; base-uri 'self'; frame-ancestors 'none'"
    if path.startswith("/api/"):
        elapsed = (perf_counter() - start) * 1000
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Request-ID"] = request_id
        response.headers["Server-Timing"] = f"app;dur={elapsed:.1f}"
        route = request.scope.get("route")
        logging.getLogger("abo.request").info("request=%s method=%s route=%s status=%s duration_ms=%.1f",
                                             request_id, request.method, getattr(route, "path", "?"), response.status_code, elapsed)
    return response


class AlertReview(BaseModel):
    model_config = {"extra": "forbid"}
    status: Literal["open", "acknowledged", "resolved"]
    owner: str | None = Field(default=None, max_length=100)
    note: str | None = Field(default=None, max_length=500)


class Confirm(BaseModel):
    model_config = {"extra": "forbid"}


class DataCache:
    def __init__(self):
        self.lock = RLock()
        self.checked = -10.0
        self.state = {}
        self.revision = None
        self.retail = Retail({})
        self.audit_value = None
        self.governed_value = None
        self.page_views = OrderedDict()

    def invalidate(self):
        with self.lock:
            self.checked = -10.0
            self.revision = None
            self.page_views.clear()
            self.audit_value = None
            self.governed_value = None

    def collect(self, force=False):
        with self.lock:
            now = monotonic()
            database = os.environ.get("ABO_DB")
            if force or now - self.checked > .8 or not self.revision or self.revision[0] != database:
                self.state = warehouse.status()
                self.checked = now
            revision = (database, self.state.get("source_fingerprint"), self.state.get("last_successful_refresh"))
            if self.revision != revision:
                self.retail = Retail(warehouse.snapshot()) if self.state.get("source_loaded") else Retail({})
                self.revision = revision
                self.page_views.clear()
                self.audit_value = None
                self.governed_value = None
            return self.retail, dict(self.state)

    def governed(self, state):
        with self.lock:
            fingerprint = state.get("source_fingerprint")
            if not self.revision or self.revision[1:] != (fingerprint, state.get("last_successful_refresh")):
                return {}
            if self.governed_value is None:
                self.governed_value = warehouse.governed_snapshot(fingerprint=fingerprint)
            return self.governed_value

    def audit(self):
        with self.lock:
            if self.audit_value is None:
                self.audit_value = warehouse.audit()
            return self.audit_value


cache = DataCache()
review_lock = RLock()
pipeline_lock = RLock()
pipeline_job = {}


def scope_query(
    start: Annotated[date | None, Query()] = None,
    end: Annotated[date | None, Query()] = None,
    branch: TextFilter = None,
    customer: TextFilter = None,
    product: TextFilter = None,
    supplier: TextFilter = None,
    representative: TextFilter = None,
    status: TextFilter = None,
    horizon: Annotated[int, Query(ge=1, le=42)] = 7,
    lead_time: Annotated[int, Query(ge=1, le=90)] = 14,
    category: TextFilter = None,
):
    if start and end and start > end:
        raise HTTPException(422, "Start date must be on or before the end date.")
    return Scope(start, end, branch or None, customer or None, product or None, supplier or None,
                 representative or None, status.casefold() if status else None, horizon, lead_time, category or None)


def review_file():
    db = os.environ.get("ABO_DB")
    target = Path(os.environ.get("ABO_RUNTIME") or (Path(db).parent if db else ROOT / "runtime"))
    return target / "alert_reviews.sqlite3"


def review_rows(fingerprint, alert_id=None):
    target = review_file()
    if not fingerprint or not target.is_file():
        return []
    try:
        with review_lock, sqlite3.connect(target) as connection:
            connection.row_factory = sqlite3.Row
            if alert_id is None:
                rows = connection.execute(
                    "SELECT event_id, alert_id, status, owner, note, reviewed_at FROM alert_review "
                    "WHERE fingerprint=? ORDER BY event_id", (fingerprint,),
                )
            else:
                rows = connection.execute(
                    "SELECT event_id, alert_id, status, owner, note, reviewed_at FROM alert_review "
                    "WHERE fingerprint=? AND alert_id=? ORDER BY event_id DESC LIMIT 100", (fingerprint, alert_id),
                )
            return [dict(row) for row in rows]
    except sqlite3.OperationalError as error:
        if "no such table" in str(error):
            return []
        raise


def review_state(fingerprint):
    return {row["alert_id"]: row for row in review_rows(fingerprint)}


def store_review(fingerprint, alert_id, body):
    target = review_file()
    target.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    owner = (body.owner or "").strip() or None
    note = (body.note or "").strip() or None
    with review_lock, sqlite3.connect(target) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS alert_review (event_id INTEGER PRIMARY KEY, "
            "fingerprint TEXT NOT NULL, alert_id TEXT NOT NULL, status TEXT NOT NULL, owner TEXT, note TEXT, reviewed_at TEXT NOT NULL)"
        )
        connection.execute(
            "INSERT INTO alert_review (fingerprint,alert_id,status,owner,note,reviewed_at) VALUES (?,?,?,?,?,?)",
            (fingerprint, alert_id, body.status, owner, note, timestamp),
        )
    with cache.lock:
        cache.page_views.clear()
    return {"id": alert_id, "status": body.status, "owner": owner, "note": note, "reviewed_at": timestamp}


def reports(scope, reviews=False):
    retail, state = cache.collect()
    fingerprint = state.get("source_fingerprint")
    taxonomy_reviews = {}
    operational = operations.operational_state(retail, fingerprint) if fingerprint else None
    if operational:
        decisions = operational["decisions"]
        taxonomy_reviews = {key: row for key, row in decisions.items() if key[0] == "taxonomy"}
        if taxonomy_reviews:
            effective = operations.reviewed_rows(retail.product_categories.values(), "taxonomy", taxonomy_reviews)
            retail = retail.with_taxonomy(effective)
        if operational["invoice_links"]:
            retail = retail.with_invoice_links(operational["invoice_links"])
    report = Reports(retail, scope, state, cache.audit, review_state(fingerprint) if reviews else {})
    report.taxonomy_revision = tuple(sorted((key[1], row["status"], row["category"] or "", row["subcategory"] or "", row["reviewed_at"])
                                            for key, row in taxonomy_reviews.items()))
    report.operational = operational
    report.link_revision = tuple(sorted((key, row["revision"]) for key, row in (operational or {}).get("invoice_links", {}).items()))
    return report


def governed_report(page, report):
    snapshot = cache.governed(report.state)
    state = report.operational or operations.operational_state(report.retail, report.state.get("source_fingerprint"))
    queue = None
    if page == "engineering" and snapshot:
        base = Reports(report.retail, Scope(), report.state, cache.audit, {})
        queue = advanced_views.safe_queue(snapshot["gold"], base)
    return advanced_views.page_data(page, report, snapshot, state, queue)


def page_output(page, scope, financial_decisions=False):
    if page in studio.PAGES:
        ret = reports(Scope() if page in {"memory", "experiments"} else scope)
        data = {"page": page, "source_loaded": bool(ret.state.get("source_loaded")), "tables": [],
                "demo_mode": bool(ret.state.get("demo_mode")), "data_version": commerce.version(ret)}
        if not data["source_loaded"]:
            return data
        if page in {"memory", "experiments"}:
            data["experiments"] = studio.experiments(decision_connection, ret)
            if page == "memory":
                with closing(decision_connection()) as conn:
                    data["events"] = [dict(row) for row in conn.execute(
                        "SELECT w.state,w.created_at,w.note,w.decision_id,m.subject,m.assumption,m.expected,m.actual,m.proposal "
                        "FROM decision_workflow w LEFT JOIN studio_notes m USING(fingerprint,decision_id,revision) "
                        "ORDER BY w.created_at DESC")]
        else:
            data.update(studio.content(page, ret))
        return data
    if page in advanced_views.PAGES:
        ret = reports(scope)
        return {"page": page, "source_loaded": bool(ret.state.get("source_loaded")),
                "demo_mode": bool(ret.state.get("demo_mode")), "updated_at": ret.state.get("last_successful_refresh"),
                **governed_report(page, ret)}
    if page not in PAGE_NAMES | commerce.PAGES:
        raise HTTPException(404, "Unknown report.")
    ret = reports(scope, page == "actions")
    review_version = max((row["event_id"] for row in ret.reviews.values()), default=None)
    key = (os.environ.get("ABO_DB"), page, scope, financial_decisions, ret.state.get("source_fingerprint"),
           ret.state.get("last_successful_refresh"), review_version, ret.taxonomy_revision, ret.link_revision)
    if page not in {"etl", "quality"}:
        with cache.lock:
            match = cache.page_views.get(key)
            if match is not None:
                cache.page_views.move_to_end(key)
                return match
    result = {
        "page": page, "source_loaded": bool(ret.state.get("source_loaded")), "demo_mode": bool(ret.state.get("demo_mode")),
        "updated_at": ret.state.get("last_successful_refresh"), **(commerce.content(page, ret, financial_decisions) if page in commerce.PAGES else display_page(ret, page)),
    }
    if page == "decisions":
        states = {row["decision_id"]: row["state"] for row in decision_rows(ret.state.get("source_fingerprint"))}
        for row in result["decisions"]:
            row["state"] = states.get(row["id"], "pending")
    if page not in {"etl", "quality"}:
        with cache.lock:
            cache.page_views[key] = result
            if len(cache.page_views) > 32:
                cache.page_views.popitem(last=False)
    return result


@app.get("/api/v1/health")
@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Abo Setta Intelligence 360"}


@app.get("/api/ready")
def ready():
    try:
        _, state = cache.collect(force=True)
        loaded = bool(state.get("source_loaded"))
        return JSONResponse({"ready": loaded, "demo_mode": bool(state.get("demo_mode"))}, status_code=200 if loaded else 503)
    except (OSError, RuntimeError, sqlite3.Error):
        logging.getLogger(__name__).exception("Warehouse readiness failed")
        return JSONResponse({"ready": False}, status_code=503)


@app.get("/api/v1/copilot")
@app.get("/api/copilot")
def copilot(request: Request, scope: Annotated[Scope, Depends(scope_query)], intent: str | None = Query(default=None, max_length=32), language: Literal["en", "ar"] = "ar",
            entity: TextFilter = None, position: TextFilter = None, question: TextFilter = None, prior: TextFilter = None):
    if question:
        intent = commerce.question_intent(question) or (prior if prior in INTENTS and any(word in question.casefold() for word in ("والفرع", "بالفرع", "وضح", "more", "branch", "details")) else None)
        if intent is None:
            return {"method": "offline_deterministic", "intent": None, "metrics": [], "evidence_rows": [],
                    "answer": "جرّب سؤال عن المبيعات أو المخزون أو التحصيل أو الموردين." if language == "ar" else "Try a question about sales, stock, collections or suppliers."}
    if request.state.identity[1] == "analyst" and intent in {"lineage", "preprocessing", "anomalies", "quality", "rep_attention", "assignments"}:
        raise HTTPException(403, "الصلاحية غير متاحة.")
    if intent not in INTENTS:
        raise HTTPException(422, "Unsupported evidence question.")
    report = reports(scope, intent == "priorities")
    result = answer(report, intent, language, lambda page: governed_report(page, report))
    result.update(intent=intent, freshness=report.state.get("data_freshness"))
    if question and intent in {"inventory", "categories", "performance"}:
        products = commerce.catalogue(report)
        if intent == "inventory":
            products.sort(key=lambda row: (row["risk"] not in commerce.RISK, -(row["reference_value"] or 0)))
        named = [row for row in products if len(row["name"]) >= 3 and row["name"].casefold() in question.casefold()]
        result["products"] = (named or products)[:4]
    if question and intent in {"performance", "sales", "forecast", "categories", "receivables", "inventory", "suppliers"}:
        result["canvas"] = studio.content("assistant", report)
    if intent == "lineage" and (entity or position):
        trace = warehouse.governed_trace(entity, position) if entity and position else None
        if not trace or trace["snapshot"] != result["snapshot"]:
            raise HTTPException(404, "Select an available table and source position.")
        result["answer"] = ("التحويلات المسجلة لهذا الصف." if language == "ar" else "Recorded transformations for the selected row.")
        result["evidence_rows"] = trace["changes"]
        result["evidence_count"] = len(trace["changes"])
        result["evidence_columns"] = [{"key": "field", "label": "Field", "label_ar": "الحقل"},
                                      {"key": "method", "label": "Transformation", "label_ar": "التحويل"}]
        result["scope"].update(entity=entity, position=position)
        result["page"] = "warehouse"
    return result


@app.get("/api/v1/meta")
@app.get("/api/meta")
def metadata(request: Request):
    ret = reports(Scope())
    retail, state = ret.retail, ret.state
    filters = retail.metadata()
    known = {row["category_id"]: (row["category"], row["category_ar"]) for row in
             (retail.line_classification(key, name) for key, name in retail.catalog.items())}
    filters["categories"] = [{"value": key, "label": labels[0], "label_ar": labels[1]} for key, labels in sorted(known.items()) if key]
    role = request.state.identity[1]
    if role in {"technical", "manager"}:
        for name in ("customers", "representatives", "suppliers"):
            filters.pop(name, None)
    return {
        "source_loaded": bool(state.get("source_loaded")), "demo_mode": bool(state.get("demo_mode")), "source_label": "DEMO MODE — synthetic records" if state.get("demo_mode") else RESEARCH_DATA,
        "last_refresh": state.get("last_successful_refresh"), "updated_at": state.get("last_successful_refresh"),
        "data_freshness": state.get("data_freshness"), "database_engine": state.get("engine"),
        "data_version": commerce.version(ret), "filters": filters, "role": role,
    }


@app.get("/api/v1/view/{page}")
@app.get("/api/view/{page}")
def view(page: str, request: Request, scope: Annotated[Scope, Depends(scope_query)]):
    return page_output(page, scope, page == 'decisions' and request.state.identity[1] == 'owner')


@app.get("/api/v1/export/{page}/{table_key}.csv")
@app.get("/api/export/{page}/{table_key}.csv")
def export(page: str, table_key: str, scope: Annotated[Scope, Depends(scope_query)]):
    current = page_output(page, scope)
    table = next((candidate for candidate in current["tables"] if candidate["key"] == table_key), None)
    if table is None or table.get("exportable") is False:
        raise HTTPException(404, "Unknown export.")
    output = StringIO()
    keys = [column["key"] for column in table["columns"]]
    if current.get("demo_mode"):
        keys = ["data_mode", *keys]
    writer = DictWriter(output, keys)
    writer.writeheader()
    for row in table["rows"]:
        values = {}
        for key in keys:
            value = "DEMO MODE — synthetic" if key == "data_mode" and current.get("demo_mode") else row.get(key)
            if isinstance(value, str) and (value.startswith(("\r", "\n", "\t")) or value.lstrip().startswith(("=", "+", "-", "@"))):
                value = "'" + value
            values[key] = value
        writer.writerow(values)
    return Response(output.getvalue().encode("utf-8-sig"), media_type="text/csv; charset=utf-8",
                    headers={"X-ABO-Data-Mode": "demo" if current.get("demo_mode") else "authorized", "Content-Disposition": f'attachment; filename="{"DEMO-" if current.get("demo_mode") else ""}{page}-{table_key}.csv"'})


@app.get("/api/warehouse/{table}")
def warehouse_table(table: Identifier, offset: Annotated[int, Query(ge=0)] = 0,
                    limit: Annotated[int, Query(ge=1, le=500)] = 100):
    try:
        return warehouse.inspect_table(table, offset=offset, limit=limit)
    except ValueError as error:
        raise HTTPException(404, "Warehouse object unavailable.") from error


@app.get("/api/v1/detail/{resource}/{record_id}")
@app.get("/api/detail/{resource}/{record_id}")
def detail(resource: str, record_id: Identifier, scope: Annotated[Scope, Depends(scope_query)]):
    ret = reports(scope, resource == "alerts")
    if resource in {"invoices", "partner_invoices"}:
        row = ret.retail.invoices.get(record_id)
        if row is not None and ret.retail.includes_invoice(row, scope):
            item = ret.retail.invoice_record(row, scope)
            item["returns"] = ret.retail.invoice_returns.get(record_id, [])
            item["version_history"] = [version for version in ret.retail.rows("invoice_versions") if eid(version, "invoice_id") == record_id]
            return item
    elif resource == "customers":
        item = next((row for row in ret.clients if row["id"] == record_id), None)
        if item:
            evidence = [row for row in ret.sales if row["customer_id"] == record_id]
            return {**item, "purchase_history": visible_invoice_rows(evidence), "item_preferences": [
                line for row in evidence for line in row["lines"]
            ]}
    elif resource == "suppliers":
        item = next((row for row in ret.vendors if row["id"] == record_id), None)
        if item:
            return {**item, "purchases": [row for row in ret.purchases if row["supplier_id"] == record_id]}
    elif resource in {"inventory", "stock"}:
        item = next((row for row in ret.stock_rows if row["id"] == record_id), None)
        if item:
            return {**item, "recorded_snapshots": [row for row in ret.retail.rows("inventory") if eid(row, "product_id") == record_id],
                    "recorded_movements": [row for row in ret.retail.rows("movements") if eid(row, "product_id") == record_id and scope.contains(row.get("date"))]}
    elif resource == "purchases":
        item = next((row for row in ret.purchases if row["id"] == record_id), None)
        if item:
            return item
    elif resource == "alerts":
        item = next((row for row in ret.all_alerts if row["id"] == record_id), None)
        if item:
            linked_id = item["record_id"]
            entity = item["entity"]
            if entity == "invoices" and linked_id in ret.retail.invoices:
                supporting = ret.retail.invoice_record(ret.retail.invoices[linked_id], scope)
            else:
                candidates = {"customers": ret.clients, "suppliers": ret.vendors, "inventory": ret.stock_rows}.get(entity, [])
                supporting = next((row for row in candidates if row["id"] == linked_id), None)
            return {**item, "supporting_record": supporting,
                    "review_history": review_rows(ret.state.get("source_fingerprint"), record_id)}
    elif resource == "issues":
        item = next((row for row in cache.audit().get("issues", []) if row["issue_id"] == record_id), None)
        if item:
            return item
    raise HTTPException(404, "Evidence record unavailable.")


@app.post("/api/etl/run")
def run_etl(_body: Confirm):
    try:
        result = warehouse.run()
        if result.get("status") == "failed":
            raise HTTPException(409, "Refresh failed. The previously committed warehouse remains available. Check pipeline history.")
        return result
    except (RuntimeError, OSError, ValueError) as error:
        raise HTTPException(409, "Refresh could not complete. Check local source configuration and pipeline history.") from error
    finally:
        cache.invalidate()


@app.post("/api/quality/{record_id}/apply")
def apply_quality(record_id: ReviewID, _body: Confirm):
    try:
        return warehouse.apply_correction(record_id)
    except ValueError as error:
        raise HTTPException(409, "This finding is unavailable or does not allow safe correction.") from error
    finally:
        cache.invalidate()


@app.post("/api/alerts/{record_id}/review")
def alert_review(record_id: ReviewID, body: AlertReview, scope: Annotated[Scope, Depends(scope_query)]):
    ret = reports(scope, reviews=True)
    fingerprint = ret.state.get("source_fingerprint")
    if not fingerprint or not any(row["id"] == record_id for row in ret.all_alerts):
        raise HTTPException(404, "Alert unavailable in the selected scope.")
    return store_review(fingerprint, record_id, body)


@app.get("/api/lineage/{table}")
def lineage(table: Identifier, position: Annotated[str, Query(max_length=180)]):
    result = warehouse.governed_trace(table, position)
    if not result:
        raise HTTPException(404, "Lineage record unavailable.")
    return result


@app.post("/api/operations")
def operation(body: operations.Command):
    retail, state = cache.collect(force=True)
    snapshot = cache.governed(state)
    if not snapshot:
        raise HTTPException(409, "Run ETL before making operational changes.")
    available = {}
    if isinstance(body, operations.Review):
        gold = snapshot["gold"]
        rows = gold[body.queue]
        if body.queue == "anomalies":
            base = Reports(retail, Scope(), state, cache.audit, {})
            rows = advanced_views.safe_queue(gold, base)
        available[body.queue] = {row["id"]: row for row in rows}
    try:
        return operations.execute(body, retail, state["source_fingerprint"], available)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@app.get("/api/v1/session")
def session(request: Request):
    user = access.identity(request)
    return {"required": bool(access.accounts_path()), "role": user[1] if user else None}


@app.post("/api/v1/session/login")
def sign_in(body: access.SignIn, request: Request, response: Response):
    if not access.accounts_path():
        raise HTTPException(409, "التطبيق يعمل في الجلسة المحلية.")
    try:
        status, token = access.login(body.username, body.password, request.client.host)
    except (OSError, ValueError, TypeError, AttributeError):
        logging.getLogger(__name__).exception("Account configuration unavailable")
        raise HTTPException(503, "خدمة الحسابات غير متاحة.")
    logging.getLogger("abo.security").info("sign_in=%s", status)
    if status != "ok":
        raise HTTPException(429 if status == "rate_limited" else 401, "تعذر تسجيل الدخول.")
    response.set_cookie(access.COOKIE, token, max_age=access.MAX_AGE, httponly=True,
                        secure=request.url.scheme == "https", samesite="strict")
    return {"signed_in": True}


@app.post("/api/v1/session/logout")
def sign_out(request: Request, response: Response, _body: Confirm):
    access.logout(request)
    response.delete_cookie(access.COOKIE)
    return {"signed_in": False}


@app.get("/api/v1/freshness")
def freshness():
    ret = reports(Scope())
    return {"data_version": commerce.version(ret), "updated_at": ret.state.get("last_successful_refresh"),
            "data_freshness": ret.state.get("data_freshness"), "pipeline": pipeline_status()}


def pipeline_status():
    with pipeline_lock:
        return dict(pipeline_job)


def pipeline_worker():
    try:
        outcome = warehouse.run()
        with pipeline_lock:
            pipeline_job.update(status=outcome["status"], completed_at=outcome.get("completed_at"),
                                run_id=outcome.get("run_id"))
    except Exception:
        logging.getLogger(__name__).exception("Background ingestion failed")
        with pipeline_lock:
            pipeline_job.update(status="failed", completed_at=datetime.now(timezone.utc).isoformat())
    finally:
        cache.invalidate()


@app.get("/api/v1/etl/jobs")
def current_pipeline():
    return pipeline_status()


@app.post("/api/v1/etl/jobs", status_code=202)
def start_pipeline(_body: Confirm):
    with pipeline_lock:
        if pipeline_job.get("status") != "running":
            pipeline_job.clear()
            pipeline_job.update(status="running", job_id=uuid4().hex,
                                started_at=datetime.now(timezone.utc).isoformat())
            Thread(target=pipeline_worker, daemon=True, name="abo-etl").start()
        return dict(pipeline_job)


@app.get("/api/v1/metrics")
def metrics(scope: Annotated[Scope, Depends(scope_query)]):
    ret = reports(scope)
    return {"data_version": commerce.version(ret), "metrics": semantic.snapshot(ret)}


@app.get("/api/v1/reports/{page}/{table_key}")
def report_table(page: Identifier, table_key: Identifier, scope: Annotated[Scope, Depends(scope_query)],
                 offset: Annotated[int, Query(ge=0)] = 0, limit: Annotated[int, Query(ge=1, le=100)] = 25,
                 search: TextFilter = None, sort: TextFilter = None,
                 direction: Literal["asc", "desc"] = "asc"):
    payload = page_output(page, scope)
    source = next((item for item in payload["tables"] if item["key"] == table_key), None)
    if source is None:
        raise HTTPException(404, "الجدول غير متاح.")
    rows = source["rows"]
    columns = [column["key"] for column in source["columns"]]
    if search:
        term = search.casefold()
        rows = [row for row in rows if any(term in str(row.get(key, "")).casefold() for key in columns)]
    if sort:
        if sort not in columns:
            raise HTTPException(422, "عمود الترتيب غير متاح.")
        numeric = (int, float, Decimal)

        def sort_key(row):
            value = row.get(sort)
            return (0, value) if isinstance(value, numeric) else (1, str(value).casefold())

        observed_rows = [row for row in rows if row.get(sort) is not None]
        rows = sorted(observed_rows, key=sort_key, reverse=direction == "desc") + [row for row in rows if row.get(sort) is None]
    return {"columns": source["columns"], "rows": [{key: row.get(key) for key in columns} for row in rows[offset:offset + limit]],
            "offset": offset, "limit": limit, "total": len(rows), "updated_at": payload.get("updated_at")}


DECISION_TRANSITIONS = {
    "pending": {"under_review", "rejected", "postponed"},
    "under_review": {"approved", "rejected", "postponed"},
    "postponed": {"under_review", "rejected"},
    "approved": {"completed", "under_review"},
    "rejected": {"under_review"},
    "completed": set(),
}


def decision_connection():
    target = operations.database_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(target)
    connection.row_factory = sqlite3.Row
    connection.execute("CREATE TABLE IF NOT EXISTS decision_workflow ("
                       "fingerprint TEXT NOT NULL, decision_id TEXT NOT NULL, revision INTEGER NOT NULL, "
                       "state TEXT NOT NULL, note TEXT NOT NULL, actor TEXT NOT NULL, created_at TEXT NOT NULL, "
                       "PRIMARY KEY (fingerprint, decision_id, revision))")
    connection.execute("CREATE TABLE IF NOT EXISTS studio_notes (fingerprint TEXT, decision_id TEXT, revision INTEGER, "
                       "subject TEXT, assumption TEXT, expected REAL, actual REAL, proposal TEXT, "
                       "PRIMARY KEY (fingerprint, decision_id, revision))")
    connection.execute("CREATE TABLE IF NOT EXISTS studio_experiments (id TEXT PRIMARY KEY, payload TEXT, "
                       "actor TEXT, created TEXT, version TEXT)")
    return connection


@app.post("/api/v1/experiments")
def new_experiment(body: studio.Experiment, request: Request):
    return studio.write_experiment(decision_connection, reports(Scope()), body, request.state.identity[0])


def decision_rows(fingerprint, decision_id=None):
    if not fingerprint or not operations.database_path().is_file():
        return []
    with closing(decision_connection()) as connection:
        sql = ("SELECT w.*,m.assumption,m.expected,m.actual,m.proposal FROM decision_workflow w "
               "LEFT JOIN studio_notes m USING(fingerprint,decision_id,revision) WHERE fingerprint=?")
        params = (fingerprint, decision_id) if decision_id else (fingerprint,)
        if decision_id:
            sql += " AND decision_id=?"
        return [dict(row) for row in connection.execute(sql + " ORDER BY revision", params)]


@app.get("/api/v1/decisions/{record_id}")
def decision_history(record_id: ReviewID, request: Request, scope: Annotated[Scope, Depends(scope_query)]):
    ret = reports(scope)
    if not any(row["id"] == record_id for row in commerce.recommendations(ret, commerce.catalogue(ret), request.state.identity[1] == "owner")):
        raise HTTPException(404, "حالة القرار غير متاحة.")
    return {"events": decision_rows(ret.state.get("source_fingerprint"), record_id)}


@app.post("/api/v1/decisions/{record_id}")
def review_decision(record_id: ReviewID, body: commerce.DecisionReview, request: Request,
                    scope: Annotated[Scope, Depends(scope_query)]):
    ret = reports(scope)
    if body.data_version != commerce.version(ret):
        raise HTTPException(409, "تغيرت البيانات. حدّث التوصية قبل الحفظ.")
    selected = next((row for row in commerce.recommendations(ret, commerce.catalogue(ret), request.state.identity[1] == "owner")
                     if row["id"] == record_id), None)
    if not selected:
        raise HTTPException(404, "حالة القرار غير متاحة.")
    fingerprint = ret.state["source_fingerprint"]
    with closing(decision_connection()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        latest = connection.execute("SELECT state,revision FROM decision_workflow WHERE fingerprint=? AND decision_id=? "
                                    "ORDER BY revision DESC LIMIT 1", (fingerprint, record_id)).fetchone()
        state, revision = tuple(latest) if latest else ("pending", 0)
        if revision != body.expected_revision or body.state not in DECISION_TRANSITIONS[state]:
            raise HTTPException(409, "حدّث القرار ثم اختر حالة متاحة.")
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        connection.execute("INSERT INTO decision_workflow VALUES (?,?,?,?,?,?,?)",
                           (fingerprint, record_id, revision + 1, body.state, body.note, request.state.identity[0], timestamp))
        connection.execute("INSERT INTO studio_notes VALUES (?,?,?,?,?,?,?,?)",
                           (fingerprint, record_id, revision + 1, selected["subject"], body.assumption,
                            body.expected, body.actual, body.proposal))
    with cache.lock:
        cache.page_views.clear()
    return {"revision": revision + 1, "state": body.state}


@app.get("/{asset:path}", include_in_schema=False)
def frontend(asset: str):
    if asset == "api" or asset.startswith("api/"):
        raise HTTPException(404, "Unknown endpoint.")
    dist = DIST.resolve()
    if asset:
        requested = (dist / asset).resolve()
        if not requested.is_relative_to(dist):
            raise HTTPException(404, "Unknown asset.")
        if requested.is_file():
            return FileResponse(requested, headers={"Cache-Control": "no-cache"})
        if "." in Path(asset).name or asset.startswith("assets/"):
            raise HTTPException(404, "Unknown asset.")
    index = dist / "index.html"
    if not index.is_file():
        raise HTTPException(503, "Build the bundled frontend before opening the application.")
    return FileResponse(index, headers={"Cache-Control": "no-cache"})
