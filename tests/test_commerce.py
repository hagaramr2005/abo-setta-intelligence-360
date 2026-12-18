from decimal import Decimal
import json
import sqlite3

from fastapi.testclient import TestClient
from openpyxl import Workbook
import pytest

from backend.access import hash_password, sessions, attempts
from backend.app import app, cache
from backend.warehouse import run, status


@pytest.fixture
def instance(tmp_path, monkeypatch):
    db = tmp_path / "warehouse.sqlite3"
    monkeypatch.setenv("ABO_DB", str(db))
    monkeypatch.setenv("ABO_RUNTIME", str(tmp_path))
    monkeypatch.delenv("ABO_DEMO", raising=False)
    monkeypatch.delenv("ABO_ACCOUNTS_FILE", raising=False)
    source = tmp_path / "snapshot.json"
    payload = {"stores": {
        "products": [{"id": "pearl", "name": "لولي"}, {"id": "zip", "name": "سوستة"}],
        "branches": [{"id": "branch", "name": "الفرع"}],
        "invoices": [{"id": "i", "invoiceDate": "2026-01-04", "accountPartyType": "customer", "branchId": "branch",
                      "subtotal": 100, "discount": 10, "total": 90, "items": [
                          {"id": "l1", "productId": "pearl", "qty": 2, "lineTotal": 60},
                          {"id": "l2", "productId": "zip", "qty": 2, "lineTotal": 40}]}],
        "inventoryBalances": [{"id": "s1", "productId": "pearl", "branchId": "branch", "quantity": 0},
                              {"id": "s2", "productId": "zip", "branchId": "branch", "quantity": 7}],
    }}
    source.write_text(json.dumps(payload), encoding="utf8")
    cache.invalidate()
    assert run(source, db)["status"] == "completed"
    yield TestClient(app, base_url="http://localhost"), source, db, payload
    cache.invalidate()
    sessions.clear()
    attempts.clear()


def test_workspaces_semantic_scope_and_query(instance):
    client, _, _, _ = instance
    home = client.get("/api/v1/view/home").json()
    executive = client.get("/api/v1/view/executive").json()
    assert home["stories"][0]["value"] == executive["kpis"][0]["value"] == 90
    store = client.get("/api/v1/view/store").json()
    assert sum(Decimal(str(row["sales"] or 0)) for row in store["departments"]) == 90
    catalogue = client.get("/api/v1/view/catalog").json()
    product = next(row for row in catalogue["products"] if row["id"] == "pearl")
    category = product["category_id"]
    query = {"category": category, "branch": "branch"}
    scoped = client.get("/api/v1/view/catalog", params=query).json()
    assert all(row["category_id"] == category for row in scoped["products"])
    registry = client.get("/api/v1/metrics", params=query).json()["metrics"]
    assert registry["revenue"]["value"] == product["sales"] == 54
    assert registry["receivables"]["value"] is None
    assert registry["net_profit"]["available"] is False
    report = client.get("/api/v1/reports/catalog/catalog", params={"limit": 1, "sort": "sales", "direction": "desc"})
    assert report.status_code == 200 and report.json()["total"] == 2
    assert report.json()["rows"][0]["sales"] == 54
    assert report.headers["x-request-id"] and report.headers["server-timing"]
    reply = client.get("/api/v1/copilot", params={"question": "إيه المنتجات اللي قربت تخلص؟", "language": "ar"}).json()
    assert reply["intent"] == "inventory" and reply["products"][0]["id"] == "pearl"
    assert client.get("/api/v1/copilot", params={"question": "SELECT credit_cards"}).json()["intent"] is None
    for question, intent in [("ليه الأرباح قلت؟", "performance"), ("توقع المبيعات", "forecast"),
                             ("مين عليه فلوس؟", "receivables"), ("how much will we sell next week", "forecast")]:
        reply = client.get("/api/v1/copilot", params={"question": question}).json()
        assert reply["intent"] == intent
        assert "invoices" not in reply["canvas"]
        for row in reply["canvas"]["history"]:
            assert sum(group["sales"] for group in row["branches"].values()) == pytest.approx(row["sales"])
    assert client.get("/api/v1/openapi.json").json()["info"]["version"] == "3.0.0"


def test_studio_scope_experiments_and_memory(instance):
    from uuid import uuid4
    from backend.studio import PAGES, baskets, retention
    client, _, _, _ = instance
    for page in PAGES:
        response = client.get(f"/api/v1/view/{page}")
        assert response.status_code == 200 and response.json()["source_loaded"]
    model = client.get("/api/v1/view/dna?product=pearl").json()
    assert model["summary"]["sales"] == 54 and model["summary"]["costs"]["gross_profit"] is None
    assert len(model["products"]) == 1 and not model["product_forecasts"]
    assert not model["rules"]
    lines = [{"product_key": key, "quantity": 1} for key in ["a", "a", "b"]]
    rules = baskets([{"lines": lines}, {"lines": lines}, {"lines": lines[:1]}])["rules"]
    assert len(rules) == 1 and rules[0]["count"] == 2 and rules[0]["forward"] == 2/3
    assert rules[0]["reverse"] == 1
    assert retention([]) is None
    payload = {"key": str(uuid4()), "version": model["data_version"], "name": "Price test",
               "kind": "price", "assumption": "Compare sales", "start": "2026-01-04",
               "days": 7, "target": 12, "product": "pearl"}
    assert client.post("/api/v1/experiments", json={**payload, "version": "old"}).status_code == 409
    for _ in range(2):
        assert client.post("/api/v1/experiments", json=payload).status_code == 200
    assert client.post("/api/v1/experiments", json={**payload, "days": 9}).status_code == 409
    log = client.get("/api/v1/view/experiments").json()["experiments"]
    assert len(log) == 1 and log[0]["during"]["sales"] == 54 and log[0]["before"]["sales"] is None
    decision = client.get("/api/v1/view/decisions").json()["decisions"][0]
    review = {"expected_revision": 0, "state": "under_review", "note": "check stock", "confirmed": True,
              "data_version": model["data_version"], "proposal": "recount", "expected": 24, "actual": 12}
    assert client.post("/api/v1/decisions/" + decision["id"], json=review).status_code == 200
    event = client.get("/api/v1/view/memory").json()["events"][0]
    assert event["proposal"] == "recount" and event["expected"] == 24 and event["actual"] == 12


def test_workspace_separates_documents_and_excludes_unreconciled_lines(instance):
    client, source, db, payload = instance
    stores = payload["stores"]
    stores["invoices"].extend([
        {"id": "difference", "invoiceDate": "2026-01-05", "accountPartyType": "customer",
         "subtotal": 100, "total": 100, "items": [{"id": "l3", "productId": "pearl", "qty": 1, "lineTotal": 130}]},
        {"id": "partner", "invoiceDate": "2026-01-05", "accountPartyType": "importer",
         "subtotal": 40, "total": 40, "items": [{"id": "l4", "productId": "pearl", "qty": 1, "lineTotal": 40}]},
    ])
    stores["supplierPurchases"] = [{"id": "purchase", "date": "2026-01-05", "total": 70,
                                   "items": [{"id": "pl", "productId": "pearl", "qty": 1, "lineTotal": 70}]}]
    source.write_text(json.dumps(payload), encoding="utf8")
    assert run(source, db)["status"] == "completed"
    cache.invalidate()
    brief = client.get("/api/v1/view/home").json()["operating_brief"]
    assert brief["sales"]["amount"] == 190
    assert brief["purchases"]["amount"] == 70
    assert brief["account_documents"]["amount"] == 40
    assert brief["attention"]["item_reconciliation"] == 1

    query = {"product": "pearl"}
    result = client.get("/api/v1/view/executive", params=query).json()
    assert result["operating_brief"]["sales"]["amount"] == 54
    assert result["operating_brief"]["sales"]["paid"] is None
    table = next(table for table in result["tables"] if table["key"] == "invoices")
    assert {"paid", "balance"}.isdisjoint(column["key"] for column in table["columns"])
    assert next(column for column in table["columns"] if column["key"] == "billed")["label_ar"] == "إجمالي المستند بالكامل"
    rows = {row["id"]: row for row in table["rows"]}
    assert rows["i"]["net"] == 54 and rows["i"]["billed"] == 90
    assert rows["difference"]["net"] is None
    catalog = client.get("/api/v1/view/catalog", params=query).json()
    assert catalog["products"][0]["sales"] == 54
    finance = client.get("/api/v1/view/finance").json()
    assert {row["party_type"] for row in next(table for table in finance["tables"] if table["key"] == "invoices")["rows"]} == {"customer"}
    assert {row["party_type"] for row in next(table for table in finance["tables"] if table["key"] == "partner_invoices")["rows"]} == {"importer"}


def test_decision_transitions_and_role_protection(instance, tmp_path, monkeypatch):
    client, _, db, _ = instance
    path = tmp_path / "accounts.json"
    secret = "temporary password for test"
    hashed = hash_password(secret)
    path.write_text(json.dumps({"operator": {"password_hash": hashed, "role": "manager"}}), encoding="utf8")
    monkeypatch.setenv("ABO_ACCOUNTS_FILE", str(path))
    assert client.get("/api/v1/view/finance").status_code == 401
    assert client.post("/api/v1/session/login", json={"username": "operator", "password": "incorrect"}).status_code == 401
    signed_in = client.post("/api/v1/session/login", json={"username": "operator", "password": secret})
    assert signed_in.status_code == 200 and "HttpOnly" in signed_in.headers["set-cookie"]
    assert client.get("/api/view/finance").status_code == 403
    assert client.get("/api/v1/copilot", params={"intent": "performance"}).status_code == 403
    assert "customers" not in client.get("/api/v1/meta").json()["filters"]
    page = client.get("/api/v1/view/decisions").json()
    url = f"/api/v1/decisions/{page['decisions'][0]['id']}"
    review = {"expected_revision": 0, "state": "under_review", "note": "تمت مراجعة الرصيد", "confirmed": True,
              "data_version": page["data_version"]}
    assert client.post(url, json=review, headers={"origin": "https://foreign.example"}).status_code == 403
    assert client.post(url, json={**review, "confirmed": False}).status_code == 422
    assert client.post(url, json=review).status_code == 200
    assert client.post(url, json=review).status_code == 409
    assert client.post(url, json={**review, "state": "approved", "expected_revision": 1}).status_code == 200
    assert [event["state"] for event in client.get(url).json()["events"]] == ["under_review", "approved"]
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT quantity FROM inventory WHERE id='s1'").fetchone()[0] == "0"
    assert client.post("/api/v1/session/logout", json={}).status_code == 200
    assert client.get(url).status_code == 401


@pytest.mark.parametrize("extension", ["csv", "xlsx", "sqlite"])
def test_tabular_capture_and_incremental_storage(tmp_path, extension):
    source = tmp_path / f"products.{extension}"
    db = tmp_path / "warehouse.sqlite3"
    if extension == "csv":
        source.write_text("id,name\np1,لولي\n", encoding="utf8")
    elif extension == "xlsx":
        book = Workbook()
        book.active.title = "products"
        book.active.append(["id", "name"])
        book.active.append(["p1", "لولي"])
        book.save(source)
    else:
        with sqlite3.connect(source) as connection:
            connection.execute("CREATE TABLE products(id TEXT, name TEXT)")
            connection.execute("INSERT INTO products VALUES ('p1', 'لولي')")
    original = source.read_bytes()
    assert run(source, db)["status"] == "completed"
    assert run(source, db)["status"] == "skipped_unchanged"
    assert source.read_bytes() == original
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT raw_json FROM bronze_backups").fetchone()[0] == original
        rowid = connection.execute("SELECT rowid FROM products WHERE id='p1'").fetchone()[0]
    later = tmp_path / "next.json"
    later.write_text(json.dumps({"stores": {"products": [{"id": "p1", "name": "لولي"}, {"id": "p2", "name": "سوستة"}]}}), encoding="utf8")
    assert run(later, db)["status"] == "completed"
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT rowid FROM products WHERE id='p1'").fetchone()[0] == rowid
        assert connection.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 2
        summary = json.loads(connection.execute("SELECT value FROM warehouse_state WHERE state_key='summary'").fetchone()[0])
        assert summary["curated_delta"]["products"] == {"added": 1, "changed": 0, "removed": 0}
    assert status(db)["source_loaded"]
