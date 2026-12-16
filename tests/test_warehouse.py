import json
import sqlite3
from zipfile import ZipFile

import pytest

from backend.warehouse import apply_correction, audit, export_parquet, inspect_table, run, snapshot, status


@pytest.fixture
def fixture_data():
    return {
        "stores": {
            "users": [{"id": "u1", "email": "private@example.net", "passwordHash": "forbidden-hash"}],
            "customers": [{"id": "c1", "name": "  Client  One ", "phone": "+1-234-567-8901"}],
            "products": [
                {"id": "p1", "name": "Product", "salePrice": "12.00"},
                {"id": "p2", "name": "Product", "costPrice": 6},
                {"id": "p2", "name": "Product", "costPrice": 6},
            ],
            "sales": [{"id": "s1", "name": "Representative"}],
            "categories": [],
            "suppliers": [{"id": "v1", "name": "Vendor", "type": "supplier"}],
            "branches": [{"id": "b1", "name": "Branch"}],
            "invoices": [
                {
                    "id": "i1", "number": "INV-1", "invoiceDate": "2026-10-01", "status": "new",
                    "customerId": "c1", "salesId": "s1", "branchId": "b1", "accountPartyType": "customer",
                    "subtotal": 24, "discount": 4, "shippingCost": 1.25, "total": 21.25,
                    "items": [{"productId": "p1", "name": "Product", "qty": 2, "unitPrice": 12, "lineTotal": 24}],
                    "payments": [{"id": "pay1", "amount": 6.25, "method": "Cash"}, {"id": "pay2", "amount": 8, "method": "Card"}],
                    "versions": [{"version": 1, "at": "2026-10-02T00:30:00Z", "snapshot": {
                        "total": 28, "items": [], "paymentNotes": "forbidden version content"
                    }}],
                },
                {
                    "id": "i2", "invoiceDate": "2026-10-01", "status": "cancelled", "archived": True, "customerId": "c1",
                    "subtotal": 50, "total": 50, "amountOnly": True, "items": [], "payments": [{"id": "pay3", "amount": 5}],
                },
                {"id": "bad", "invoiceDate": "2026-02-30", "status": "new", "total": 13},
            ],
            "supplierPurchases": [{
                "id": "purchase1", "supplierId": "v1", "date": "2026-10-01", "total": 8, "items": [
                    {"productId": "p1", "qty": 2, "unitCost": 4, "lineTotal": 8}
                ], "payments": [{"id": "pp1", "amount": 4}]
            }],
            "returns": [{
                "id": "r1", "invoiceId": "i1", "date": "2026-10-02", "returnedValue": 12, "replacementValue": 9,
                "amount": 0, "returnedItems": [{"productId": "p1", "qty": 1, "unitPrice": 12}],
                "replacementItems": [{"productId": "p2", "qty": 1, "unitPrice": 9}],
            }],
            "ledger": [{"id": "l1", "sourceId": "posting-1", "partyId": "v1", "partyType": "supplier", "amount": 8, "date": "2026-10-02"}],
            "audit": [{"id": "log", "detail": "forbidden audit content"}],
            "approvals": [{"id": "a1", "status": "pending", "createdAt": "2026-10-01", "invoiceId": "i1", "payload": {"private": "forbidden approval contents"}}],
        }
    }


def write_json(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_zip_ingestion_reconciles_without_expanding_header_grain(tmp_path, fixture_data):
    source = tmp_path / "backup.zip"
    with ZipFile(source, "w") as archive:
        archive.writestr("data/backup.json", json.dumps(fixture_data))
    db = tmp_path / "test.sqlite3"
    completed = run(source, db)
    assert completed["status"] == "completed"
    assert completed["records_rejected"] == 2
    data = snapshot(db)
    assert len(data["invoices"]) == 2
    assert data["sales"][0]["id"] == "s1"
    assert data["invoice_items"][0]["id"] == "i1/items/1"
    assert data["invoice_items"][0]["unit_cost"] is None
    assert data["invoice_items"][0]["date"] == "2026-10-01"
    assert data["invoice_versions"][0]["snapshot_total"] == "28"
    assert data["invoice_versions"][0]["snapshot_item_count"] == "0"
    assert data["ledger"][0]["source_id"] == "posting-1"
    assert data["ledger"][0]["supplier_id"] == "v1"
    assert {row["kind"] for row in data["return_items"]} == {"returned", "replacement"}
    assert data["returns"][0]["total"] == "12"
    assert data["purchase_payments"][0]["purchase_id"] == "purchase1"
    invoices = {row["id"]: row for row in inspect_table("v_invoice_reconciliation", db)["rows"]}
    assert invoices["i1"]["header_difference_minor"] == 0
    assert invoices["i1"]["line_difference_minor"] == 0
    assert invoices["i1"]["discount_minor"] == 400
    assert invoices["i1"]["payment_count"] == 2
    assert invoices["i1"]["payment_minor"] == 1425
    assert invoices["i2"]["line_difference_minor"] is None
    assert invoices["i2"]["status"] == "cancelled"
    assert len(inspect_table("dim_category", db)["rows"]) == 1


def test_refresh_is_idempotent_and_a_failed_refresh_preserves_snapshot(tmp_path, fixture_data):
    data_path = write_json(tmp_path / "test.json", fixture_data)
    db = tmp_path / "test.sqlite3"
    first = run(data_path, db)
    repeated = run(data_path, db)
    assert first["status"] == "completed"
    assert repeated["status"] == "skipped_unchanged"
    assert repeated["source_fingerprint"] == first["source_fingerprint"]
    data_path.write_text("{invalid json", encoding="utf-8")
    invalid = run(data_path, db)
    assert invalid["status"] == "failed"
    assert len(snapshot(db)["invoices"]) == 2
    state = status(db)
    assert state["last_successful_refresh"] == first["completed_at"]
    assert {entry["status"] for entry in state["runs"]} == {"completed", "skipped_unchanged", "failed"}
    assert state["scheduler"]["active"] is False


def test_quality_findings_and_review_avoid_private_fields(tmp_path, fixture_data):
    source = write_json(tmp_path / "test.json", fixture_data)
    db = tmp_path / "test.sqlite3"
    run(source, db)
    result = audit(db)
    assert result["total_records"] == sum(map(len, fixture_data["stores"].values()))
    assert result["quality_metrics"]["uniqueness"]["percent"] < 100
    assert result["quality_metrics"]["completeness"]["checked"] > 0
    assert result["quarantined_records"] == 2
    assert any(issue["rule_id"] == "DQ10" for issue in result["issues"])
    auto = next(issue for issue in result["issues"] if issue["rule_id"] == "DQ07")
    assert auto["original_value"] == "  Client  One "
    assert auto["applied_correction"] == "Client One"
    assert apply_correction(auto["issue_id"], db)["review_status"] == "applied"
    assert apply_correction(auto["issue_id"], db)["review_status"] == "applied"
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT COUNT(*) FROM dq_actions").fetchone()[0] == 1
    with pytest.raises(ValueError):
        apply_correction("not-a-controlled-correction", db)
    with pytest.raises(ValueError):
        apply_correction(next(issue["issue_id"] for issue in result["issues"] if issue["rule_id"] == "DQ10"), db)
    serialized = json.dumps((snapshot(db), result, status(db)))
    for forbidden in ("passwordHash", "forbidden-hash", "private@example.net", "234-567-8901", "forbidden audit content", "forbidden approval contents", "forbidden version content"):
        assert forbidden not in serialized
    assert "Client One" in serialized
    assert len(snapshot(db)["products"]) == 2


def test_conflicting_identity_quarantines_both_but_repeated_amounts_do_not(tmp_path, fixture_data):
    products = fixture_data["stores"]["products"]
    products[-1]["name"] = "Distinct payload"
    invoices = fixture_data["stores"]["invoices"]
    duplicate_like = dict(invoices[0], id="i3", number="INV-3")
    invoices.append(duplicate_like)
    source = write_json(tmp_path / "test.json", fixture_data)
    db = tmp_path / "test.sqlite3"
    assert run(source, db)["status"] == "completed"
    assert {product["id"] for product in snapshot(db)["products"]} == {"p1"}
    invoice_ids = {invoice["id"] for invoice in snapshot(db)["invoices"]}
    assert {"i1", "i3"} <= invoice_ids
    issues = audit(db)["issues"]
    assert sum(issue["rule_id"] == "DQ04" for issue in issues) == 2
    assert {issue["record_id"] for issue in issues if issue["rule_id"] == "DQ17"} == {"i1", "i3"}


def test_nested_exact_and_conflicting_ids_are_quarantined_by_parent(tmp_path, fixture_data):
    payments = fixture_data["stores"]["invoices"][0]["payments"]
    payments.append(dict(payments[0]))
    payments.append(dict(payments[1], amount=3))
    source = write_json(tmp_path / "test.json", fixture_data)
    db = tmp_path / "test.sqlite3"
    assert run(source, db)["records_rejected"] == 5
    data = snapshot(db)
    assert [payment["id"] for payment in data["invoice_payments"]] == ["pay1", "pay3"]
    with sqlite3.connect(db) as connection:
        current = connection.execute("SELECT COUNT(*) FROM dq_issues").fetchone()[0]
        history = connection.execute("SELECT COUNT(*) FROM dq_issue_history").fetchone()[0]
    assert current == history


def test_empty_and_invalid_operations(tmp_path):
    db = tmp_path / "empty.sqlite3"
    assert audit(db)["completeness"] is None
    assert not status(db)["source_loaded"]
    assert inspect_table("fact_sales", db)["rows"] == []
    assert run(write_json(tmp_path / "empty.json", {"stores": {}}), db)["status"] == "completed"
    assert status(db)["source_loaded"]
    assert audit(db)["total_records"] == 0
    assert snapshot(db)["invoices"] == []
    assert run(write_json(tmp_path / "broken.json", {"stores": ["invalid"]}), db)["status"] == "failed"
    with pytest.raises(ValueError):
        inspect_table("fact_sales; DROP TABLE invoices", db)
    with pytest.raises(ValueError):
        inspect_table("fact_sales", db, limit=-1)


def test_parquet_round_trip_preserves_integer_minor_units(tmp_path, fixture_data):
    parquet = pytest.importorskip("pyarrow.parquet")
    source = write_json(tmp_path / "test.json", fixture_data)
    db = tmp_path / "test.sqlite3"
    run(source, db)
    manifest = export_parquet(tmp_path / "parquet", db)
    assert any(item["table"] == "fact_invoice_headers" for item in manifest)
    result = parquet.read_table(tmp_path / "parquet" / "fact_invoice_headers.parquet")
    assert result.column("total_minor").to_pylist() == [2125, 5000]
    assert "_key" not in result.column_names
