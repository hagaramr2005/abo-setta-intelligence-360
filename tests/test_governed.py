"""Regression tests for governed snapshots, human approval and source isolation."""

import json
import sqlite3
from datetime import date
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend import warehouse
from backend.advanced_views import PAGES
from backend.app import app, cache
from backend.profiling import source_profile
from backend.taxonomy import classify_name


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    source = tmp_path / "backup.json"
    db = tmp_path / "warehouse.sqlite3"
    data = {"stores": {
        "users": [{"id": "u1", "phone": "+201001234567", "passwordHash": "private-credential-value"}],
        "customers": [{"id": "c1", "name": " Client  One ", "branchId": "b1"}, {"id": "c2", "name": "Second Client", "branchId": "b1"}],
        "products": [{"id": "p1", "name": "ستان ٢ سم", "costPrice": 3}, {"id": "p2", "name": "Unnamed fabric"}],
        "branches": [{"id": "b1", "name": "Branch A"}],
        "sales": [{"id": "historic", "name": "Historical Representative", "branchId": "b1"}],
        "invoices": [{"id": "i1", "date": "2026-01-01", "branchId": "b1", "accountPartyType": "customer", "customerId": "c1",
                      "status": "new", "subtotal": 100, "discount": 5, "total": 95, "items": [
                          {"productId": "p1", "name": "ستان ٢ سم", "quantity": 1, "price": 100, "total": 100}
                      ], "payments": [{"id": "pay-1", "amount": 50, "date": "2026-01-02"}]}],
        "inventoryBalances": [{"id": "stock1", "productId": "p1", "locationId": "loc1", "qty": 11, "updatedAt": "2026-01-01"}],
    }}
    source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setenv("ABO_DB", str(db))
    monkeypatch.setenv("ABO_RUNTIME", str(tmp_path))
    monkeypatch.setenv("ABO_SOURCE", str(source))
    monkeypatch.delenv("ABO_DEMO", raising=False)
    cache.invalidate()
    assert warehouse.run(source, db)["status"] == "completed"
    yield TestClient(app, base_url="http://localhost"), db, source, data
    cache.invalidate()


def test_profile_counts_nested_values_and_restricts_contacts():
    profile = source_profile({"users": [{"phone": "+201001234567"}, {"phone": "x"}, {}],
                              "invoices": [{"items": [{"quantity": 5}, {"quantity": 10}, {}]}, {"items": []}, {}]})
    invoices = {row["field"]: row for row in profile["invoices"]["fields"]}
    assert invoices["items"]["missing_pct"] == 66.67
    assert invoices["items[].quantity"]["absent"] == 1
    assert invoices["items[].quantity"]["denominator"] == 3
    assert invoices["items[].quantity"]["statistics"]["median"] == 7.5
    assert sum(row["count"] for row in invoices["items[].quantity"]["histogram"]) == 2
    phone = profile["users"]["fields"][0]
    assert phone["phone_quality"] == {"checked": 2, "plausible": 1, "invalid": 1}
    assert phone["frequencies"] == []
    assert "+201001234567" not in json.dumps(profile)


def test_bronze_provenance_delta_rollback_and_trace(workspace):
    client, db, source, data = workspace
    fingerprint = warehouse.status(db)["source_fingerprint"]
    start_bytes = source.read_bytes()
    assert warehouse.run(source, db)["status"] == "skipped_unchanged"
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT raw_json FROM bronze_backups").fetchone()[0] == start_bytes
        assert connection.execute("SELECT COUNT(*) FROM governed_snapshots").fetchone()[0] == 1
    trace = client.get("/api/lineage/dim_customer", params={"position": "0"}).json()
    assert trace["payload"]["name"] == " Client  One "
    assert trace["changes"] == [{"field": "name", "method": "normalize"}]
    assert client.get("/api/lineage/users", params={"position": "0"}).status_code == 404
    assert client.get("/api/warehouse/bronze_backups").status_code == 404
    source.write_text('{"stores":{},"stores":{}}', encoding="utf-8")
    assert warehouse.run(source, db)["status"] == "failed"
    assert warehouse.status(db)["source_fingerprint"] == fingerprint
    data["stores"]["products"].append({"id": "p3", "name": "Gift box"})
    source.write_text(json.dumps(data), encoding="utf-8")
    assert warehouse.run(source, db)["status"] == "completed"
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT COUNT(*) FROM bronze_backups").fetchone()[0] == 2
        assert connection.execute("SELECT raw_json FROM bronze_backups WHERE fingerprint=?", (fingerprint,)).fetchone()[0] == start_bytes
    assert warehouse.audit(db)["snapshot_delta"]["added"] == 1


def test_new_workspaces_and_offline_evidence(workspace):
    client, _, _, _ = workspace
    for page in PAGES:
        response = client.get(f"/api/view/{page}")
        assert response.status_code == 200, (page, response.text)
        assert response.json()["source_loaded"] is True
        assert len(response.json()["notes_ar"]) > 0
        assert "private-credential-value" not in response.text
        assert "+201001234567" not in response.text
    for intent in ("categories", "unclassified", "rep_attention", "assignments", "receivables", "preprocessing", "anomalies", "lineage"):
        result = client.get("/api/copilot", params={"intent": intent, "language": "ar"}).json()
        assert result["source_loaded"] is True
        assert result["evidence_table"]
    assert client.get("/api/export/engineering/anomalies.csv").status_code == 404
    assert client.get("/api/export/profiling/field_profiles.csv").status_code == 200
    assert classify_name("ستان ٢ سم")[:2] == ("textiles", "ribbon")
    assert classify_name("توب ورد وخرز")[:2] == ("embellishments", None)
    assert classify_name("ستان وخرز")[0] is None


def test_approval_assignments_targets_tasks_and_historical_attribution(workspace):
    client, db, _, _ = workspace
    fingerprint = warehouse.status(db)["source_fingerprint"]

    def post(action, **fields):
        return client.post("/api/operations", json={"action": action, "snapshot": fingerprint, "request_key": str(uuid4()), **fields})

    payload = {"action": "profile", "snapshot": fingerprint, "request_key": str(uuid4()), "name": "Operational Representative",
               "branch_id": "b1", "active": True}
    assert client.post("/api/operations", json=payload, headers={"Origin": "https://outside.example"}).status_code == 403
    result = client.post("/api/operations", json=payload)
    assert result.status_code == 200, result.text
    rep = result.json()["id"]
    repeated = client.post("/api/operations", json=payload).json()
    assert repeated["id"] == rep and repeated["replayed"]
    assert client.post("/api/operations", json={**payload, "name": "Altered"}).status_code == 409
    assert post("assignment", customer_id="c1", representative_id=rep, expected_representative_id=None, approved=False).status_code == 422
    assert post("assignment", customer_id="c1", representative_id=rep, expected_representative_id=None, approved=True).status_code == 200
    assert post("assignment", customer_id="c1", representative_id="historic", expected_representative_id=None, approved=True).status_code == 409
    assert post("target", representative_id=rep, month="2020-01", amount="100.00").status_code == 409
    assert post("target", representative_id=rep, month=str(date.today())[:7], amount="100.00").status_code == 200
    task = post("task", customer_id="c1", representative_id=rep, due=str(date.today()), kind="collection", title="Review allocation")
    assert task.status_code == 200, task.text
    assert post("complete_task", id=task.json()["id"]).status_code == 200
    assert post("profile", id=rep, name="Operational Representative", branch_id="b1", active=False).status_code == 200
    assert post("assignment", customer_id="c2", representative_id=rep, expected_representative_id=None, approved=True).status_code == 409
    page = client.get("/api/view/representatives").json()
    tables = {item["key"]: item["rows"] for item in page["tables"]}
    assert {row["key"]: row["value"] for row in page["kpis"]}["attributed"] == 0
    assert tables["tasks"][0]["status"] == "completed"
    assert tables["assignments"][0]["representative_id"] == rep
    assert warehouse.snapshot(db)["invoices"][0]["sales_rep_id"] is None
    assert client.get("/api/export/representatives/tasks.csv").status_code == 404


def test_taxonomy_review_is_snapshot_bound_and_keeps_source_unchanged(workspace):
    client, db, source, data = workspace
    fingerprint = warehouse.status(db)["source_fingerprint"]
    command = {"action": "review", "snapshot": fingerprint, "request_key": str(uuid4()), "queue": "taxonomy", "id": "p2",
               "status": "approved", "category": "packaging", "subcategory": "bags"}
    assert client.post("/api/operations", json={**command, "subcategory": "ribbon"}).status_code == 409
    result = client.post("/api/operations", json=command)
    assert result.status_code == 200, result.text
    page = client.get("/api/view/taxonomy").json()
    table = next(row for row in page["tables"] if row["key"] == "catalog_taxonomy")
    row = next(row for row in table["rows"] if row["id"] == "p2")
    assert row["review_status"] == "approved" and row["category"] == "packaging"
    assert warehouse.snapshot(db)["products"][1]["category_id"] is None
    data["stores"]["products"][1]["name"] = "Renamed"
    source.write_text(json.dumps(data), encoding="utf-8")
    warehouse.run(source, db)
    cache.invalidate()
    assert client.post("/api/operations", json={**command, "request_key": str(uuid4())}).status_code == 409
    classified = warehouse.governed_snapshot(db)["gold"]["taxonomy"]
    assert next(row for row in classified if row["id"] == "p2")["category"] is None


def test_empty_source_has_no_artificial_kpis_or_profiles(tmp_path, monkeypatch):
    source = tmp_path / "empty.json"
    source.write_text('{"stores":{}}', encoding="utf-8")
    db = tmp_path / "empty.sqlite3"
    monkeypatch.setenv("ABO_DB", str(db))
    monkeypatch.setenv("ABO_RUNTIME", str(tmp_path))
    cache.invalidate()
    assert warehouse.run(source, db)["status"] == "completed"
    client = TestClient(app, base_url="http://localhost")
    page = client.get("/api/view/engineering").json()
    assert page["kpis"][0]["value"] == 0
    assert page["kpis"][2]["value"] is None
    assert warehouse.governed_snapshot(db)["gold"]["representative_coverage"] == {"eligible": 0, "attributed": 0}
    cache.invalidate()


def test_identity_alias_approval_requires_evidence_and_keeps_source_keys(workspace):
    client, db, source, data = workspace
    data["stores"]["customers"].append({"id": "c3", "name": "CLIENT ONE", "branchId": "b1"})
    source.write_text(json.dumps(data), encoding="utf-8")
    warehouse.run(source, db)
    cache.invalidate()
    tables = {row["key"]: row["rows"] for row in client.get("/api/view/engineering").json()["tables"]}
    candidate = next(row for row in tables["entity_candidates"] if {row["left_id"], row["right_id"]} == {"c1", "c3"})
    command = {"action": "review", "queue": "entity_candidates", "id": candidate["id"], "status": "approve_alias",
               "canonical_id": "c1", "snapshot": warehouse.status(db)["source_fingerprint"], "request_key": str(uuid4())}
    assert client.post("/api/operations", json=command).status_code == 409
    result = client.post("/api/operations", json={**command, "note": "Synthetic fixture reviewed."})
    assert result.status_code == 200, result.text
    tables = {row["key"]: row["rows"] for row in client.get("/api/view/engineering").json()["tables"]}
    assert tables["approved_aliases"][0]["canonical_id"] == "c1"
    assert tables["approved_aliases"][0]["alias_id"] == "c3"
    assert {"c1", "c3"}.issubset({row["id"] for row in warehouse.snapshot(db)["customers"]})


def test_invoice_party_branch_and_recorded_representative_are_distinct(workspace):
    client, db, source, data = workspace
    stores = data["stores"]
    stores["suppliers"] = [{"id": "s1", "name": "Wholesale Supplier"}]
    stores["branches"].append({"id": "b2", "name": "Branch B"})
    template = {"date": "2026-01-01", "accountPartyType": "importer", "accountPartyId": "s1",
                "status": "new", "subtotal": 100, "total": 100}
    stores["invoices"].extend([
        {**template, "id": "partner-confirmed", "branchId": "b1", "salesId": "historic"},
        {**template, "id": "partner-suggested", "salesName": "Office"},
        {**template, "id": "partner-name-match", "salesName": " historical Representative "},
    ])
    stores["invoices"][0]["salesName"] = "Administration"
    source.write_text(json.dumps(data), encoding="utf-8")
    assert warehouse.run(source, db)["status"] == "completed"
    cache.invalidate()

    def partner_rows(params=None):
        response = client.get("/api/view/executive", params=params)
        assert response.status_code == 200
        table = next(row for row in response.json()["tables"] if row["key"] == "partner_invoices")
        return {row["id"]: row for row in table["rows"]}

    rows = partner_rows()
    assert rows["partner-confirmed"]["account_party"] == "Wholesale Supplier"
    assert rows["partner-confirmed"]["branch_source"] == "invoice_branch"
    assert rows["partner-suggested"]["branch"] == "Unassigned"
    assert rows["partner-suggested"]["suggested_branch"] == "Branch A"
    assert rows["partner-suggested"]["branch_source"] == "other_invoices_branch"
    assert rows["partner-suggested"]["branch_id"] == "__unknown__"
    assert rows["partner-suggested"]["representative"] == "Unassigned"
    assert rows["partner-suggested"]["recorded_representative"] == "Office"
    assert rows["partner-suggested"]["representative_id"] == "__unknown__"
    assert rows["partner-name-match"]["representative_id"] == "historic"
    assert rows["partner-name-match"]["representative_source"] == "exact_rep_name"
    assert set(partner_rows({"branch": "b1"})) == {"partner-confirmed"}
    assert set(partner_rows({"representative": "historic"})) == {"partner-confirmed", "partner-name-match"}
    detail = client.get("/api/detail/partner_invoices/partner-suggested").json()
    assert detail["branch_display"] == "Branch A" and detail["recorded_representative"] == "Office"

    stores["invoices"].append({**template, "id": "partner-another-branch", "branchId": "b2"})
    source.write_text(json.dumps(data), encoding="utf-8")
    assert warehouse.run(source, db)["status"] == "completed"
    cache.invalidate()
    assert partner_rows()["partner-suggested"]["branch_source"] == "conflicting_party_branches"


def test_manual_description_and_warehouse_taxonomy_are_visible(workspace):
    client, db, source, data = workspace
    data["stores"]["invoices"][0]["items"] = [
        {"name": "لولي + سوستة", "manual": True, "quantity": 1, "price": 80, "total": 80},
        {"name": "الإجمالي", "manual": True, "quantity": 1, "price": 20, "total": 20},
    ]
    source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    assert warehouse.run(source, db)["status"] == "completed"
    cache.invalidate()
    page = client.get("/api/view/executive").json()
    product_mix = next(row for row in page["tables"] if row["key"] == "product_mix")
    assert {row["category_ar"] for row in product_mix["rows"]} == {"بند مجمّع من فئات مختلفة", "بند إجمالي دون تفصيل"}
    assert round(sum(row["sales"] for row in product_mix["rows"]), 2) == 95
    products = client.get("/api/warehouse/dim_product").json()["rows"]
    assert next(row for row in products if row["id"] == "p1")["category_key"] == "taxonomy:textiles"
    categories = client.get("/api/warehouse/dim_category").json()["rows"]
    assert any(row["id"] == "taxonomy:textiles" for row in categories)
    assert warehouse.snapshot(db)["invoice_items"][0]["product_id"] is None


def test_invoice_review_updates_only_verified_reports_and_preserves_original(workspace):
    client, db, source, data = workspace
    stores = data["stores"]
    header = stores["invoices"][0]
    header.pop("branchId")
    header["salesName"] = "Office"
    header["items"] = [{"manual": True, "name": "ساتان خاص", "quantity": 1, "price": 100, "total": 100}]
    source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    assert warehouse.run(source, db)["status"] == "completed"
    cache.invalidate()
    page = client.get("/api/view/invoice_review").json()
    queue = next(t["rows"] for t in page["tables"] if t["key"] == "invoice_review_queue")
    by_kind = {row["kind"]: row for row in queue}
    assert {"branch", "representative", "product_alias"} <= by_kind.keys()

    def decide(kind, target, decision="confirm", expected=None, **fields):
        return client.post("/api/operations", json={
            "action": "link_invoice", "kind": kind, "subject": by_kind[kind]["id"],
            "approved": True, "request_key": str(uuid4()), "snapshot": page["snapshot"],
            "decision": decision, "expected_revision": expected, "target_id": target,
            "evidence": "السجل الورقي للفواتير", **fields,
        })

    assert decide("branch", "fake").status_code == 409
    assert decide("branch", "b1").status_code == 200
    assert decide("branch", "b1").status_code == 409
    assert decide("representative", None, "entry_operator").status_code == 200
    assert decide("product_alias", "p1", unit="amount_only").status_code == 200
    detail = client.get("/api/detail/invoices/i1").json()
    assert detail["branch_source"] == "approved_invoice_branch"
    assert detail["representative_source"] == "entry_operator_approved"
    assert detail["representative_id"] == "__unknown__"
    assert detail["lines"][0]["product_key"] == "p1"
    assert detail["lines"][0]["stock_quantity"] is None
    assert detail["net"] == 95 and detail["balance"] == 45
    scoped = client.get("/api/view/executive?branch=b1&product=p1").json()
    assert next(k["value"] for k in scoped["kpis"] if k["key"] == "revenue") == 95
    approved = next(t["rows"] for t in client.get("/api/view/invoice_review").json()["tables"]
                    if t["key"] == "invoice_review_approved")
    representative = next(row for row in approved if row["kind"] == "representative")
    assert decide("representative", "historic", expected=representative["revision"]).status_code == 200
    assert client.get("/api/detail/invoices/i1").json()["representative_id"] == "historic"
    raw = warehouse.snapshot(db)
    assert raw["invoices"][0]["branch_id"] is None and raw["invoices"][0]["sales_rep_id"] is None
    assert raw["invoice_items"][0]["product_id"] is None
    assert b"invoice_links" not in client.get("/api/export/invoice_review/invoice_review_queue.csv").content


def test_reviewed_bundle_requires_amount_reconciliation(workspace):
    client, db, source, data = workspace
    data["stores"]["invoices"][0]["items"] = [
        {"manual": True, "name": "ستان + قماش", "quantity": 1, "price": 100, "total": 100},
    ]
    source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    assert warehouse.run(source, db)["status"] == "completed"
    cache.invalidate()
    page = client.get("/api/view/invoice_review").json()
    queue = next(t["rows"] for t in page["tables"] if t["key"] == "invoice_review_queue")
    row = next(row for row in queue if row["kind"] == "split_line")
    command = {"action": "link_invoice", "kind": "split_line", "decision": "confirm", "approved": True,
               "subject": row["id"], "snapshot": page["snapshot"], "request_key": str(uuid4()),
               "expected_revision": None, "evidence": "مستند تفصيل البند الورقي",
               "components": [{"product_id": "p1", "quantity": "2", "unit_price": "30"},
                              {"product_id": "p2", "quantity": "1", "unit_price": "39.99"}]}
    assert client.post("/api/operations", json=command).status_code == 409
    command["components"][1]["unit_price"] = "40"
    assert client.post("/api/operations", json=command).status_code == 200
    assert warehouse.snapshot(db)["invoice_items"][0]["total"] == "100"
    detail = client.get("/api/detail/invoices/i1").json()
    assert [row["product_key"] for row in detail["lines"]] == ["p1", "p2"]
    assert sum(line["line_total"] for line in detail["lines"]) == 100
    assert sum(line["net"] for line in detail["lines"]) == 95
    assert detail["paid"] == 50
    assert client.get("/api/detail/invoices/i1?product=p1").json()["net"] == 57
