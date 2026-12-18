"""Scoped retail workspaces backed by the reporting model."""

from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from typing import Literal

from pydantic import BaseModel, Field

from .business import ZERO, decimal, eid, normalized, observed, rate, total
from .views import balances, table


Page = Literal["home", "store", "catalog", "decisions", "assistant"]
DecisionState = Literal["pending", "under_review", "approved", "rejected", "postponed", "completed"]
PAGES = {"home", "store", "catalog", "decisions", "assistant"}
RISK = {"Negative stock", "Zero recorded stock", "Potential stockout"}


class DecisionReview(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    state: DecisionState
    note: str = Field(min_length=4, max_length=500)
    confirmed: Literal[True]
    expected_revision: int = Field(ge=0)
    data_version: str = Field(min_length=3, max_length=300)
    assumption: str = Field(default="", max_length=500)
    proposal: str = Field(default="", max_length=500)
    expected: float | None = Field(default=None, allow_inf_nan=False)
    actual: float | None = Field(default=None, allow_inf_nan=False)


def version(report):
    state = report.state
    if not state.get("source_loaded"):
        return None
    revisions = repr((report.taxonomy_revision, report.link_revision))
    return ":".join((state["source_fingerprint"], state["last_successful_refresh"], sha256(revisions.encode()).hexdigest()[:16]))


def catalogue(report):
    inventory = {row["id"]: row for row in report.stock_rows}
    sales = defaultdict(list)
    for line in report.lines:
        sales[line["product_key"]].append(line)
    rows = []
    for key, product in report.retail.products.items():
        if report.scope.product and report.scope.product != key:
            continue
        classification = report.retail.line_classification(key, product.get("name") or "")
        if report.scope.category and report.scope.category != classification["category_id"]:
            continue
        if any((report.scope.branch, report.scope.supplier)) and key not in inventory and key not in sales:
            continue
        if any((report.scope.customer, report.scope.representative, report.scope.status)) and key not in sales:
            continue
        lines = sales.get(key, [])
        costed = [line for line in lines if line["recorded_cost"] is not None and line["net"] is not None]
        priced = observed(line["net"] for line in lines)
        costed_sales = observed(line["net"] for line in costed)
        margin = rate(costed_sales - total(line["recorded_cost"] for line in costed), costed_sales) if priced and len(costed) == len(lines) else None
        stock = inventory.get(key, {})
        rows.append({"id": key, "name": report.retail.catalog.get(key, key), "category_id": classification["category_id"],
                     "category": classification["category"], "category_ar": classification["category_ar"],
                     "sku": product.get("sku") or product.get("code"), "quantity": stock.get("quantity"),
                     "sales": priced, "margin": margin, "risk": stock.get("review"),
                     "reference_value": stock.get("reference_exposure"), "coverage_days": stock.get("stock_days"),
                     "reorder_quantity": stock.get("reorder_quantity"), "snapshot_date": stock.get("snapshot_date")})
    return sorted(rows, key=lambda row: (-(row["sales"] or ZERO), normalized(row["name"]), row["id"]))


def departments(report, products):
    groups = defaultdict(list)
    sales = defaultdict(list)
    for row in products:
        groups[row["category_id"]].append(row)
    for line in report.lines:
        sales[line["category_id"]].append(line)
        groups.setdefault(line["category_id"], [])
    result = []
    for key, items in groups.items():
        lines = sales[key]
        first = (items or lines)[0]
        result.append({"id": key, "label": first["category"], "label_ar": first["category_ar"], "products": len(items),
                       "sales": observed(line["net"] for line in lines),
                       "reference_value": observed(row["reference_value"] for row in items),
                       "risk_count": sum(row["risk"] in RISK for row in items),
                       "slow_count": sum(row["risk"] == "Slow-movement candidate" for row in items)})
    return sorted(result, key=lambda row: (-(row["sales"] or ZERO), -row["products"], row["id"]))


STORY_TEXT = {
    "sales": (("Customer sales in this period", "مبيعات العملاء في الفترة"),
              ("Recorded merchandise sales after invoice discounts.", "مبيعات البضائع المسجلة بعد خصومات الفواتير."),
              ("Inspect the invoices and compare branches.", "افتح الفواتير وقارن أداء الفروع."),
              ("Shipping, tax and payment receipts are excluded.", "المبلغ يستبعد الشحن والضريبة والمقبوضات.")),
    "stock": (("Stock needs a count", "أصناف تحتاج جرد"),
              ("The latest stock records show zero, negative or short coverage.", "في أحدث لقطة مخزون، فيه أرصدة صفرية أو سالبة أو تغطيتها قصيرة."),
              ("Count these products before approving a purchase.", "ابدأ بجرد الأصناف دي قبل اعتماد الشراء."),
              ("Recorded stock can differ from physical inventory.", "الرصيد المسجل ممكن يختلف عن نتيجة الجرد الفعلي.")),
    "cash": (("Open customer balances", "أرصدة عملاء مفتوحة"),
             ("Eligible invoices have balances after recorded allocations.", "في فواتير عملاء عليها أرصدة بعد الدفعات المسجلة."),
             ("Reconcile the documents before following up.", "راجع المستندات والدفعات قبل متابعة التحصيل."),
             ("Settlements outside linked documents are not inferred.", "التسويات خارج المستندات المرتبطة تحتاج مراجعة.")),
    "opportunity": (("Top priced department", "الفئة الأعلى في المبيعات المسعّرة"),
                    ("This department has the largest attributable line value.", "الفئة دي عندها أعلى قيمة من بنود البيع القابلة للإسناد."),
                    ("Review the assortment and check available stock.", "راجع تشكيلة الفئة وتحقق من الرصيد المتاح."),
                    ("Description-only lines may contribute without an inventory link.", "ممكن تدخل بنود مصنفة من الوصف من غير ربط بالمخزون.")),
}


def stories(report, products, groups):
    state = report.state
    start, end = report.scope.start or report.retail.first, report.scope.end or report.retail.last
    highest = next((group for group in groups if group["sales"] and group["sales"] > ZERO and group["id"] not in
                    {"needs_description", "non_itemized_description", "mixed_merchandise"}), None)
    candidates = [
        ("sales", report.customer_revenue(), "EGP", "sales", "invoices", "info", None),
        ("stock", sum(row["risk"] in RISK for row in products), "count", "inventory", "stock", "high", None),
        ("cash", balances(report.sales), "EGP", "finance", "invoices", "medium", None),
        ("opportunity", highest["sales"] if highest else None, "EGP", "store", "departments", "info", highest),
    ]
    return [{"id": f"{kind}:{state['source_fingerprint'][:16]}:{sha256(repr(report.scope).encode()).hexdigest()[:12]}",
             "kind": kind, "title": STORY_TEXT[kind][0], "explanation": STORY_TEXT[kind][1],
             "action": STORY_TEXT[kind][2], "limit": STORY_TEXT[kind][3], "value": value, "unit": unit,
             "page": page, "table": source, "severity": severity, "start": start, "end": end,
             "freshness": state.get("data_freshness"), "subject": subject}
            for kind, value, unit, page, source, severity, subject in candidates if value is not None]


def recommendations(report, products, financial=False):
    rows = []
    for product in products:
        if product["risk"] not in RISK | {"Slow-movement candidate"}:
            continue
        risk = product["risk"]
        action = ("Review a promotion after checking margin", "راجع فرصة عرض بعد التحقق من الهامش") if risk == "Slow-movement candidate" else (
            "Check stock and replenishment", "تحقق من الرصيد واحتياج الشراء")
        key = sha256(f"{product['id']}\0{report.scope.branch or ''}\0{risk}".encode()).hexdigest()[:24]
        rows.append({"id": key, "subject": product["name"], "product_id": product["id"], "kind": risk,
                     "action": action, "quantity": product["quantity"], "reorder_quantity": product["reorder_quantity"],
                     "coverage_days": product["coverage_days"], "snapshot_date": product["snapshot_date"],
                     "reference_value": product["reference_value"], "lead_time": report.scope.lead_time,
                     "uncertainty": ("Verify physical count. Estimated quantities use verified demand and assumed lead time.",
                                     "أكد الرصيد بالجرد. الكمية المقترحة تعتمد على الطلب الموثق ومهلة التوريد المفترضة.")})
    if not report.scope.branch:
        by_product = defaultdict(list)
        wanted = {row["id"] for row in products if row["risk"] in RISK or row["quantity"] and row["quantity"] > ZERO}
        by_location = defaultdict(list)
        for balance in report.retail.rows("inventory"):
            key, branch = eid(balance, "product_id"), report.retail.branch(balance)
            if key in wanted and branch in report.retail.branches and balance.get("date"):
                by_location[(key, branch, str(balance["date"]))].append(decimal(balance.get("quantity")))
        for (key, branch, date), quantities in by_location.items():
            if all(quantity is not None and quantity >= ZERO for quantity in quantities):
                by_product[key].append((date, branch, total(quantities)))
        for product in products:
            if not product["snapshot_date"]:
                continue
            options = [row for row in by_product[product["id"]] if row[0] == str(product["snapshot_date"])]
            donor = max((row for row in options if row[2] > ZERO), default=None, key=lambda row: (row[2], row[1]))
            target = min((row for row in options if row[2] == ZERO), default=None)
            if donor and target:
                key = sha256(f"transfer|{product['id']}|{donor[1]}|{target[1]}".encode()).hexdigest()[:24]
                subject = f"{product['name']} · {report.retail.display(report.retail.branches, donor[1])} → {report.retail.display(report.retail.branches, target[1])}"
                rows.append({"id": key, "subject": subject, "product_id": product["id"], "kind": "Stock redistribution",
                             "action": ("Check inter-branch stock transfer", "راجع نقل المخزون بين الفرعين"),
                             "quantity": donor[2], "snapshot_date": donor[0],
                             "uncertainty": ("Check reservation and demand at both branches before choosing a quantity.",
                                             "راجع الحجوزات والطلب بالفرعين قبل اختيار كمية النقل.")})
    if financial:
        for row in report.all_alerts:
            if row["entity"] not in {"invoices", "suppliers"}:
                continue
            supplier = row["entity"] == "suppliers"
            rows.append({"id": row["id"], "subject": row["title"], "kind": row["severity"],
                         "action": ("Review supplier evidence", "راجع مستندات المورد") if supplier else
                                   ("Investigate the recorded invoice signal", "راجع إشارة الفاتورة المسجلة"),
                         "evidence": row["evidence"], "evidence_page": "suppliers" if supplier else "finance",
                         "uncertainty": ("Confirm against the source documents before authorizing action.",
                                         "تحقق من أصل المستندات قبل اعتماد الإجراء.")})
    return sorted(rows, key=lambda row: (row["kind"] not in RISK and row["kind"] != "critical",
                                         -(row.get("reference_value") or ZERO), row["id"]))


def content(page, report, financial=False):
    products = catalogue(report)
    groups = departments(report, products)
    data_stories = stories(report, products, groups) if report.state.get("source_loaded") else []
    result = {"data_version": version(report), "stories": data_stories, "tables": [],
              "data_freshness": report.state.get("data_freshness"),
              "start": report.scope.start or report.retail.first, "end": report.scope.end or report.retail.last,
              "summary": {"orders": len(report.sales), "departments": len(groups), "products": len(products)}}
    if page == "home":
        from .studio import history
        result["history"] = history(report)
        result["operating_brief"] = report.operating_brief()
        result["recent"] = sorted(report.sales, key=lambda row: (str(row["date"]), row["id"]), reverse=True)[:3]
        result["recent"] = [{key: row[key] for key in ("id", "number", "date", "net")} for row in result["recent"]]
    if page == "store":
        result["departments"] = groups
        result["tables"].append(table("departments", "Departments", groups,
                                      "label products sales reference_value risk_count slow_count"))
    if page == "catalog":
        result["products"] = products
        result["tables"].append(table("catalog", "Product catalog", products,
                                      "name category sku quantity sales margin reference_value risk"))
    if page == "decisions":
        result["decisions"] = recommendations(report, products, financial)
    return result


QUESTIONS = (
    ("performance", ("ربح", "ارباح", "أرباح", "هامش", "بتكسب", "profit", "margin", "business health")),
    ("forecast", ("توقع", "تنبؤ", "forecast", "demand")),
    ("inventory", ("بضاع", "تخلص", "متجمد", "مخزون", "اشتري", "عروض", "replenish", "stock", "discount", "dead stock")),
    ("suppliers", ("ميزاني", "مورد", "توريد", "supplier", "budget", "purchase")),
    ("receivables", ("تحصيل", "مديوني", "رصيد عم", "receivable", "collection")),
    ("categories", ("اكتر منتج", "أكتر منتج", "أكثر منتج", "فئ", "top product", "category", "best seller")),
    ("sales", ("مبيع", "قلت", "زادت", "sales", "revenue", "growth")),
    ("quality", ("جودة", "data quality")),
)


@lru_cache(maxsize=1)
def question_index():
    from sklearn.feature_extraction.text import TfidfVectorizer

    examples = {
        "performance": ["مكسب المحل راح فين", "المكسب قل ليه", "are we making money"],
        "forecast": ["هنبيع كام الشهر الجاي", "إيه المنتظر الأسبوع الجاي", "how much will we sell next week"],
        "inventory": ["ايه اللي قرب ينفد", "إيه اللي ناقص في المخزن", "what is running low"],
        "receivables": ["مين عليه فلوس", "مين لسه مدفعش", "who owes us money"],
        "categories": ["ايه اللي بيتباع كتير", "which items sell most"],
        "sales": ["بعنا بكام", "البيع قل ليه", "how much did we sell"],
        "suppliers": ["اشترينا من مين", "who did we buy from"],
    }
    phrases = [(label, phrase) for label, values in examples.items() for phrase in values]
    index = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    matrix = index.fit_transform([normalized(phrase) for _, phrase in phrases])
    return index, matrix, [label for label, _ in phrases]


def question_intent(question):
    term = normalized(question)
    for intent, words in QUESTIONS:
        if any(token in term for token in words):
            return intent
    index, matrix, labels = question_index()
    scores = (matrix @ index.transform([term]).T).toarray().ravel()
    best = int(scores.argmax())
    return labels[best] if scores[best] >= 0.62 else None
