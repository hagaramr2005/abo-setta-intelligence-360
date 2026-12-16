"""Approved invoice links and the evidence needed to review them."""

from collections import defaultdict
from decimal import Decimal
import json
import re

from .business import UNKNOWN, ZERO, Scope, eligible, eid, money
from .taxonomy import NON_ITEMIZED_CATEGORY, classify_description
from .warehouse_quality import canonical_json


LINK_SCHEMA = """CREATE TABLE IF NOT EXISTS invoice_links (
    snapshot TEXT NOT NULL,
    kind TEXT NOT NULL,
    subject TEXT NOT NULL,
    decision TEXT NOT NULL,
    evidence TEXT NOT NULL,
    revision TEXT NOT NULL,
    reviewed_at TEXT NOT NULL,
    data TEXT NOT NULL,
    PRIMARY KEY(snapshot,kind,subject)
)"""


def saved_links(connection, snapshot):
    if not connection.execute("SELECT 1 FROM sqlite_master WHERE name='invoice_links'").fetchone():
        return {}
    return {(row["kind"], row["subject"]): {**dict(row), **json.loads(row["data"])} for row in
            connection.execute("SELECT kind,subject,decision,evidence,revision,reviewed_at,data FROM invoice_links WHERE snapshot=?",
                               (snapshot,))}


def bundle_description(value):
    return len([part for part in re.split(r"[+＋&،]", value or "") if part.strip()]) > 1


def reviewable_lines(retail):
    for invoice in retail.invoices.values():
        if not eligible(invoice):
            continue
        for row in retail.lines.get(eid(invoice), []):
            key = retail.raw_product_key(row)
            if key.startswith("manual-"):
                yield invoice, row, key


def evidence_requirement(condition, message):
    if not condition:
        raise ValueError(message)


def write_link(connection, body, retail, links, now):
    require = evidence_requirement
    kind, subject = body.kind, body.subject
    current = links.get((kind, subject), {})
    require(current.get("revision") == body.expected_revision, "اتغيّر قرار السجل. حدّث الصفحة وراجع آخر اعتماد.")
    data = {}
    target = body.target_id
    decision = body.decision
    if decision == "clear":
        require(bool(current) and current["decision"] != "clear", "مفيش اعتماد سارٍ على السجل ده.")
        require(target is None and not body.components and not body.unit, "إلغاء الاعتماد لا يحتاج بيانات ربط جديدة.")
    elif kind in {"branch", "representative"}:
        invoice = retail.invoices.get(subject)
        require(invoice is not None and eligible(invoice), "الفاتورة المطلوبة مش متاحة للاعتماد.")
        require(not body.components and not body.unit, "القرار ده لا يقبل مكونات أصناف.")
        if kind == "branch":
            require(retail.branch(invoice) == UNKNOWN, "الفرع موجود في الفاتورة الأصلية.")
            require(decision == "confirm" and target in retail.branches, "اختار فرع موجود في سجل الفروع.")
        else:
            require(retail.representative_evidence(invoice)[0] == UNKNOWN, "المندوب موثّق بالفعل في الفاتورة الأصلية.")
            if decision == "entry_operator":
                require(target is None, "اختار دور تسجيل الفاتورة بدون تعيين مندوب.")
                require(bool(invoice.get("recorded_sales_name")), "الفاتورة لا تحتوي على اسم مسجّل لتحديد دوره.")
            else:
                require(decision == "confirm" and target in retail.representatives, "اختار مندوب من سجل المندوبين.")
        data["target_id"] = target
    elif kind == "product_alias":
        require(decision == "confirm" and target in retail.products and body.unit in {"standard", "amount_only"} and not body.components,
                "اختار صنف من الكتالوج وحدد هل وحدات الكمية متطابقة.")
        matched = [row for _, row, key in reviewable_lines(retail) if key == subject]
        require(bool(matched), "وصف البند غير موجود في الفواتير المؤهلة.")
        require(all(not bundle_description(row.get("name")) and
                    classify_description(row.get("name"))[0] != NON_ITEMIZED_CATEGORY for row in matched),
                "البنود المجمّعة وبنود الإجمالي تحتاج دليل تفصيل مستقل لكل فاتورة.")
        data.update(target_id=target, unit_compatible=body.unit == "standard")
    else:
        require(decision == "confirm" and target is None and not body.unit and len(body.components) >= 2,
                "أضف مكوّنين على الأقل بكميات وأسعار موثقة.")
        source = next((row for _, row, _ in reviewable_lines(retail) if retail.source_line_key(row) == subject), None)
        require(source is not None and bundle_description(source.get("name")), "التفصيل متاح لبند مجمّع من الفاتورة الأصلية.")
        raw_amount = money(source.get("total"))
        require(raw_amount is not None and raw_amount >= 0, "البند يحتاج مبلغًا أصليًا مسجلًا يمكن مطابقته.")
        require(all(component.product_id in retail.products for component in body.components), "أحد الأصناف مش موجود في الكتالوج.")
        parts = [{"product_id": part.product_id, "quantity": str(part.quantity), "unit_price": str(part.unit_price),
                  "line_amount": str(money(part.quantity * part.unit_price))} for part in body.components]
        require(sum(Decimal(part["line_amount"]) for part in parts) == raw_amount,
                "مجموع قيمة المكونات لازم يساوي مبلغ البند الأصلي بالضبط.")
        data["components"] = parts
    connection.execute(
        "INSERT INTO invoice_links VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(snapshot,kind,subject) DO UPDATE SET "
        "decision=excluded.decision,evidence=excluded.evidence,revision=excluded.revision,"
        "reviewed_at=excluded.reviewed_at,data=excluded.data",
        (body.snapshot, kind, subject, decision, body.evidence, body.request_key, now, canonical_json(data)),
    )
    return subject


def queue_rows(retail):
    review = {}
    alias_index = defaultdict(list)
    raw_invoices = retail.invoices

    for invoice in retail.invoice_records(Scope()):
        if not invoice["eligible"]:
            continue
        key = invoice["id"]
        raw = raw_invoices[key]
        document = {"reference": invoice["number"], "party": invoice["account_party"], "date": invoice["date"],
                    "impact": abs(invoice["net"] or invoice["billed"] or ZERO), "affected": 1}
        if invoice["branch_id"] == UNKNOWN:
            branch, basis = retail.branch_evidence(raw)
            review[("branch", key)] = {
                **document, "kind": "branch", "id": key, "source": basis,
                "description": invoice["branch_display"], "suggested_id": branch if branch != UNKNOWN else None,
                "related_branches": invoice["related_party_branches"],
            }
        if invoice["representative_id"] == UNKNOWN and invoice["representative_source"] != "entry_operator_approved":
            review[("representative", key)] = {
                **document, "kind": "representative", "id": key, "source": invoice["representative_source"],
                "description": invoice["recorded_representative"] or "الاسم غير مسجّل بالفاتورة",
                "suggested_id": None, "related_branches": invoice["related_party_branches"],
            }
        for line in invoice["lines"]:
            if not line.get("source_key"):
                continue
            source_key = line["source_key"]
            manual_key = line.get("manual_key")
            if not manual_key or line.get("link_source"):
                continue
            description = line["product"]
            if classify_description(description)[0] == NON_ITEMIZED_CATEGORY:
                continue
            if bundle_description(description):
                review[("split_line", source_key)] = {
                    **document, "kind": "split_line", "id": source_key, "source": "bundle_requires_document",
                    "description": description, "impact": abs(line["line_total"] or ZERO), "suggested_id": None,
                    "source_quantity": line["quantity"], "source_amount": line["line_total"],
                }
            else:
                alias_index[manual_key].append((line, invoice["number"]))
    for key, occurrences in alias_index.items():
        first, first_invoice = occurrences[0]
        review[("product_alias", key)] = {
            "kind": "product_alias", "id": key, "source": "manual_product_description",
            "description": first["product"], "impact": sum(abs(line["net"] or line["line_total"] or ZERO) for line, _ in occurrences),
            "affected": len(occurrences), "reference": first_invoice, "suggested_id": None,
            "sample_invoices": list(dict.fromkeys(number for _, number in occurrences))[:5],
            "category": first.get("category_ar") or first.get("category"),
        }
    return review
