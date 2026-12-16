"""Financial, time-series and API checks with small independent fixtures."""

import csv
from datetime import date, timedelta
from decimal import Decimal
from io import StringIO
import json

from fastapi.testclient import TestClient
import pytest

from backend.app import app, cache
from backend.business import Retail, Scope
from backend.planning import customers, forecast, stock, vendor_metrics
from backend.views import Reports, sales_trend
from backend.warehouse import run


def invoice(key, date_iso="2026-02-10", **values):
    return {"id": key, "date": date_iso, "party_type": "customer", "customer_id": "c1",
            "branch_id": "b1", "sales_rep_id": "r1", "status": "new", "subtotal": "300", "discount": "30",
            "shipping": "12", "total": "282", **values}


def line(key, invoice_id, product, gross, cost):
    return {"id": key, "invoice_id": invoice_id, "product_id": product, "quantity": "1",
            "total": gross, "unit_price": gross, "unit_cost": cost}


@pytest.fixture
def source_snapshot():
    return {
        "customers": [{"id": "c1", "name": "Fixture Customer"}],
        "products": [{"id": "p1", "name": "Fixture SKU 1", "unit_cost": "10"},
                     {"id": "p2", "name": "Fixture SKU 2", "unit_cost": "100"}],
        "suppliers": [{"id": "v1", "name": "Fixture Supplier"}],
        "sales": [{"id": "r1", "name": "Fixture Rep"}],
        "branches": [{"id": "b1", "name": "Fixture Branch"}],
        "invoices": [invoice("i1"), invoice("i2", status="cancelled"),
                     invoice("i3", party_type="importer", party_id="v1"), invoice("i4", currency="USD")],
        "invoice_items": [line("l1", "i1", "p1", "100", "10"), line("l2", "i1", "p2", "200", "0")],
        "invoice_payments": [
            {"id": "pay1", "invoice_id": "i1", "amount": "40", "date": "2026-02-10", "payment_method": "Cash"},
            {"id": "pay2", "invoice_id": "i1", "amount": "50", "date": "2026-02-12", "payment_method": "كاش"},
            {"id": "pay3", "invoice_id": "i2", "amount": "100", "date": "2026-02-10"},
        ],
        "returns": [{"id": "returned", "invoice_id": "i1", "date": "2026-02-11", "returned_value": "20",
                     "replacement_value": "0", "cash_effect": "0", "type": "refund"}],
        "return_items": [{"id": "ret-line", "return_id": "returned", "product_id": "p1", "kind": "returned"}],
        "purchases": [{"id": "purchase", "supplier_id": "v1", "date": "2026-02-10", "total": "60"}],
        "purchase_items": [{"id": "purchase-line", "purchase_id": "purchase", "product_id": "p1",
                            "quantity": "3", "unit_cost": "20", "total": "60"}],
        "inventory": [{"id": "inv1", "product_id": "p1", "quantity": "5", "location_id": "l1",
                       "branch_id": "b1", "date": "2026-02-10"}],
        "ledger": [{"id": "entry", "date": "2026-02-10", "amount": "40", "treasury_effect": "40", "invoice_id": "i1"}],
    }


def make_report(snapshot, scope=None):
    return Reports(Retail(snapshot), scope or Scope(), {"source_loaded": True}, lambda: {}, {})


def test_decimal_sales_discounts_returns_and_payment_grains(source_snapshot):
    reports = make_report(source_snapshot)
    assert len(reports.sales) == 1
    assert reports.customer_revenue() == Decimal("270.00")
    assert reports.return_adjusted() == Decimal("250.00")
    assert reports.sales[0]["header_residual"] == Decimal(0)
    assert [row["net"] for row in reports.lines] == [Decimal("90.00"), Decimal("180.00")]
    assert reports.sales[0]["paid"] == Decimal("90.00")
    assert reports.sales[0]["balance"] == Decimal("192.00")
    assert reports.sales[0]["payments"][0]["payment_method"] == reports.sales[0]["payments"][1]["payment_method"] == "Cash"
    indicators = {item["key"]: item["value"] for item in reports.finance()["kpis"]}
    assert indicators["payments"] == Decimal("90.00")
    assert indicators["ledger_treasury"] == Decimal("40.00")
    assert indicators["excluded_billings"] == Decimal("282.00")


def test_positive_cost_coverage_and_no_master_cost_imputation(source_snapshot):
    reports = make_report(source_snapshot)
    assert reports.costs()["cogs"] == Decimal("10.00")
    assert reports.costs()["gross_profit"] == Decimal("80.00")
    assert reports.costs()["margin"] is None
    assert Decimal(33) < reports.costs()["coverage"] < Decimal(34)
    source_snapshot["invoice_items"][0]["unit_cost"] = None
    assert make_report(source_snapshot).costs()["cogs"] is None


def test_filter_consistency_product_payment_ambiguity_and_as_of(source_snapshot):
    p1 = make_report(source_snapshot, Scope(product="p1"))
    assert len(p1.sales) == 1
    assert p1.customer_revenue() == Decimal("90.00")
    assert p1.return_adjusted() == Decimal("70.00")
    assert p1.sales[0]["paid"] is None and p1.sales[0]["balance"] is None
    assert len(p1.purchases) == 1 and p1.purchases[0]["expenditure"] == Decimal("60.00")
    assert make_report(source_snapshot, Scope(branch="other")).sales == []
    assert make_report(source_snapshot, Scope(supplier="v1")).customer_revenue() is None
    earlier = make_report(source_snapshot, Scope(end=date(2026, 2, 10)))
    assert earlier.sales[0]["paid"] == Decimal("40.00")
    assert earlier.return_adjusted() == Decimal("270.00")


def test_customer_vendor_and_stock_logic(source_snapshot):
    retail = Retail(source_snapshot)
    invoices = retail.sales(retail.invoice_records(Scope()))
    people = customers(retail, invoices, date(2026, 2, 12))
    assert len(people) == 1 and people[0]["frequency"] == 1
    assert people[0]["segment"] == "New Customers" and people[0]["recency"] == 2
    supplier = vendor_metrics(retail, retail.purchase_records(Scope()))[0]
    assert supplier["expenditure"] == Decimal("60.00")
    assert supplier["lead_time"] is None and supplier["linked_payment_coverage"] == 0
    item = stock(retail, Scope(), invoices)[0]
    assert item["reference_exposure"] == Decimal("50.00")
    assert item["stock_days"] is None and item["reorder_quantity"] is None
    assert sum(row["orders"] for row in sales_trend(invoices, "week")) == 1


def test_active_day_forecast_validation_and_unobserved_calendar_dates():
    start = date(2026, 1, 1)
    history = [{"date": str(start + timedelta(days=2 * i)), "sales": float(i + 20)} for i in range(30)]
    result = forecast(history, 3)
    assert len(result["models"]) == 3
    assert result["backtest"][0]["date"] == history[-result["holdout"]]["date"]
    assert result["predictions"][0]["step"] == "+1" and "date" not in result["predictions"][0]
    assert result["predictions"][0]["lower"] <= result["predictions"][0]["forecast"] <= result["predictions"][0]["upper"]
    for model in result["models"]:
        assert model["rmse"] >= model["mae"]
    assert forecast(history[:4], 3)["selected"] is None


@pytest.fixture
def api(tmp_path, monkeypatch):
    target = tmp_path / "warehouse.sqlite3"
    source = tmp_path / "fixture.json"
    source.write_text(json.dumps({
        "stores": {
            "users": [{"id": "user", "passwordHash": "secret-marker-a"}],
            "customers": [{"id": "c1", "name": "Test Client", "email": "secret-marker-b"}],
            "invoices": [{
                "id": "inv", "number": "=TEST-77", "invoiceDate": "2026-02-10", "customerId": "c1", "accountPartyType": "customer",
                "status": "new", "subtotal": 300, "discount": 30, "shippingCost": 12, "total": 282,
                "items": [{"id": "item", "name": "Test Item", "qty": 1, "lineTotal": 300, "costPrice": 0}],
                "payments": [{"id": "p", "amount": 20, "method": "كاش", "date": "2026-02-10", "notes": "secret-marker-c"}],
            }],
        },
    }), encoding="utf-8")
    monkeypatch.setenv("ABO_DB", str(target))
    monkeypatch.setenv("ABO_SOURCE", str(source))
    monkeypatch.setenv("ABO_RUNTIME", str(tmp_path))
    cache.invalidate()
    yield TestClient(app, base_url="http://localhost"), target, source
    cache.invalidate()


def test_empty_api_and_invalid_inputs(api):
    client, _, _ = api
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/api/meta").json()["source_loaded"] is False
    assert client.get("/api/view/executive").json()["kpis"][0]["value"] is None
    assert client.get("/api/view/executive?start=2026-02-12&end=2026-02-11").status_code == 422
    assert client.get("/api/view/forecast?horizon=0").status_code == 422
    assert client.get("/api/warehouse/users").status_code == 404
    assert client.get("/api/warehouse/fact_sales?limit=2000").status_code == 422
    assert client.get("/api/view/unknown").status_code == 404
    assert client.get("/api/abandoned").status_code == 404


def test_ingested_api_exports_protection_and_alert_lifecycle(api):
    client, db, source = api
    result = run(source, db)
    assert result["status"] == "completed"
    assert run(source, db)["status"] == "skipped_unchanged"
    assert client.get("/api/meta").json()["source_loaded"] is True
    for page in ("executive", "sales", "finance", "customers", "suppliers", "inventory", "forecast", "actions", "quality", "etl", "warehouse", "reports"):
        response = client.get(f"/api/view/{page}")
        assert response.status_code == 200
        assert "secret-marker" not in response.text
    evidence = client.get("/api/detail/invoices/inv")
    assert "secret-marker" not in evidence.text and evidence.json()["paid"] == 20.0
    export = client.get("/api/export/executive/invoices.csv")
    csv_row = next(csv.DictReader(StringIO(export.content.decode("utf-8-sig"))))
    assert csv_row["number"] == "'=TEST-77" and csv_row["billed"] == "282.00"
    assert client.get("/api/view/executive?branch=foreign").json()["kpis"][1]["value"] == 0
    action = next(row for row in client.get("/api/view/actions").json()["tables"][0]["rows"] if row["rule"] == "missing_invoice_cost")
    location = f"/api/alerts/{action['id']}/review"
    assert client.post(location, json={"status": "resolved"}, headers={"origin": "https://example.test"}).status_code == 403
    assert client.post(location, json={"status": "acknowledged", "owner": "Finance", "note": "Inspect cost"}).status_code == 200
    assert client.post(location, json={"status": "resolved", "owner": "Finance"}).status_code == 200
    reviewed = client.get(f"/api/detail/alerts/{action['id']}").json()
    assert reviewed["status"] == "resolved"
    assert reviewed["supporting_record"]["id"] == "inv"
    assert [row["status"] for row in reviewed["review_history"]] == ["resolved", "acknowledged"]
    source.write_text("invalid JSON", encoding="utf-8")
    assert client.post("/api/etl/run", json={}).status_code == 409
    assert client.get("/api/meta").json()["source_loaded"] is True
    assert client.get("/api/view/etl").json()["tables"][0]["rows"][0]["status"] == "failed"
