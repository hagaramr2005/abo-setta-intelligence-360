"""User-facing reports and their restricted export schemas."""

from collections import Counter, defaultdict
from datetime import timedelta

from .business import UNKNOWN, ZERO, day, decimal, eid, money, observed, rate, strip_records, total, uses_egp
from .planning import alerts, customers, forecast, grouped_sales, products, stock, vendor_metrics


PAGE_NAMES = {"executive", "sales", "finance", "customers", "suppliers", "inventory", "forecast", "actions", "quality", "etl", "warehouse", "reports"}
LABELS = {
    "revenue": ("Customer sales revenue", "إيرادات مبيعات العملاء"),
    "net_sales": ("Net customer sales", "صافي مبيعات العملاء"),
    "orders": ("Valid customer orders", "طلبات العملاء الصالحة"),
    "gross": ("Customer sales before invoice discounts", "مبيعات العملاء قبل خصم الفاتورة"),
    "average_order": ("Average customer order", "متوسط طلب العميل"),
    "units": ("Itemized units sold", "الوحدات المباعة المفصلة"),
    "margin": ("Gross margin", "هامش الربح الإجمالي"),
    "receivables": ("Open customer invoice balance", "رصيد فواتير العملاء المفتوحة"),
    "stock_exposure": ("Stock reference value", "القيمة المرجعية للمخزون"),
    "customers": ("Identified active customers", "العملاء النشطون المحددون"),
    "vendor_spend": ("Eligible purchase expenditure", "نفقات المشتريات المؤهلة"),
    "returns": ("Recorded return value", "قيمة المرتجعات المسجلة"),
    "partner_invoices": ("Supplier and importer invoice activity", "نشاط فواتير الموردين والمستوردين"),
    "payments": ("Linked customer payment allocations", "دفعات العملاء المرتبطة"),
    "cost_coverage": ("Recorded sale cost coverage", "تغطية تكلفة البيع المسجلة"),
    "period_growth": ("Comparable-period change", "تغير الفترة المقارنة"),
}
COL_UNITS = {
    "net": "EGP", "billed": "EGP", "discount": "EGP", "subtotal": "EGP", "shipping": "EGP", "tax": "EGP", "total": "EGP",
    "paid": "EGP", "balance": "EGP", "amount": "EGP", "line_total": "EGP", "unit_cost": "EGP",
    "sales": "EGP", "monetary": "EGP", "expenditure": "EGP", "returned_value": "EGP", "cash_effect": "EGP",
    "reference_exposure": "EGP", "forecast": "EGP", "lower": "EGP", "upper": "EGP", "actual": "EGP",
    "rmse": "EGP", "mae": "EGP", "bias": "EGP", "treasury_effect": "EGP", "contribution": "%",
    "average_basket": "EGP", "average_purchase": "EGP", "linked_payments": "EGP", "document_gap": "EGP",
    "wape": "%", "share": "%", "linked_payment_coverage": "%", "cost_change": "%",
    "header_residual": "EGP", "item_residual": "EGP", "overpayment": "EGP", "error": "EGP",
    "replacement_value": "EGP", "net_adjustment": "EGP", "profit_effect": "EGP", "unallocated": "EGP",
    "percent": "%", "period_change": "%", "reference_unit_cost": "EGP",
}
INVOICE_PREFIX = ["number", "date", "party_type", "branch", "suggested_branch", "branch_source"]
INVOICE_SUFFIX = ["representative", "recorded_representative", "representative_source", "net", "billed", "paid", "balance", "status"]
INVOICE_COLUMNS = [*INVOICE_PREFIX, "customer", *INVOICE_SUFFIX]
PARTNER_INVOICE_COLUMNS = [*INVOICE_PREFIX, "account_party", *INVOICE_SUFFIX]
PRODUCT_MIX_COLUMNS = [*("label sales units lines category category_basis category_evidence".split())]
SUPPLIER_COLUMNS = "supplier party_type expenditure share transactions quantity average_purchase linked_payments linked_payment_coverage document_gap products cost_change score action"
RETURN_COLUMNS = "date invoice_id party_type type returned_value replacement_value net_adjustment cash_effect profit_effect"
PAYOUT_COLUMNS = "date number supplier branch expenditure quantity paid unallocated status"
SALES_NOTES_AR = [
    "تعتمد مبيعات العملاء على الفواتير الحالية المؤهلة المسجلة في حسابات العملاء. وتظهر فواتير الموردين والمستوردين في قسم مستقل لأن نوع الطرف وحركة دفتر الأستاذ لا يثبتان إيراد بيع بالتجزئة.",
    "إيراد البضائع هو المجموع الفرعي للفواتير بعد خصم الفاتورة، بدون الشحن والضريبة. ويطرح صافي مبيعات العملاء قيمة البضائع المرتجعة بعد قيمة الاستبدال، حسب تاريخ المرتجع.",
    "يحدد تاريخ الفاتورة نطاق المبيعات، وتظهر الدفعات المرتبطة حتى تاريخ نهاية الفترة عند تحديده. ويطبق مرشح المنتج الخصم التناسبي عند تسوية البنود مع الفاتورة، وتبقى الدفعات والأرصدة على مستوى الفاتورة.",
    "تُجمع الأوصاف اليدوية المتطابقة بعد توحيد النص. ولا يشكل تطابق الوصف وحده رابطًا موثقًا مع سجل المنتج أو رصيد المخزون.",
    "يعرض الفرع المقترح في عمود منفصل عند غياب الفرع المؤكّد. تستخدم الفلاتر وإجماليات الفروع الفرع الموثّق فقط.",
    "يظهر الاسم المكتوب بالفاتورة في عمود منفصل. تستخدم تقارير أداء المندوبين الهوية الموثقة، وتعرض الحالات الأخرى كغير مسندة.",
    "عند تصفية الأصناف أو الفئات تظهر قيمة البنود التي تسوّت مع إجمالي البضائع. يبقى إجمالي المستند كاملاً كمرجع، وتُخفى دفعاته وأرصدته لأن المصدر لا يوزعها على البنود.",
    "تُصنّف أوصاف بنود الفواتير دون إنشاء رابط بالمخزون. تُحتفظ قيمة البنود المجمّعة بالكامل ضمن فئتها.",
    "تعرض المبالغ بالجنيه المصري وفق سياق هذه النسخة الاحتياطية. حقل العملة غير معبأ، وتستبعد السجلات الموسومة صراحة بعملة أخرى.",
]
OPERATING_NOTES_AR = {
    "executive": [
        "يقارن التغير بفترة سابقة مباشرة بالمدة نفسها داخل حدود التواريخ المرصودة. يلزم أساس مقارنة صالح لإظهار النسبة.",
        "يحدد التاريخ نطاق الطلب وحركات المخزون، بينما يمثل رصيد المخزون أحدث لقطة متاحة. لا تنطبق مرشحات العميل أو المندوب على المشتريات أو المخزون.",
    ],
    "finance": [
        "تتحقق التسوية من المجموع الفرعي والخصم والشحن والضريبة. وتستثنى الفواتير المسجلة كمبلغ فقط من اختبارات اكتمال البنود. تبقى النسخ التاريخية خارج الإجماليات.",
        "تشير أرقام الإيصالات أو روابط المستندات المتطابقة إلى تداخل محتمل. يعرض أثر دفتر الأستاذ بصورة مستقلة عن دفعات المستندات.",
        "تعكس أرصدة المشتريات تخصيص الدفعات المرتبطة بالمستند. يتطلب اعتماد التزامات الموردين تسوية حسابات دفتر الأستاذ.",
        "تتبع المصروفات تاريخ القيد وفرعه الموثق عند توفره. ولا تنطبق مرشحات العميل أو المندوب أو المورد أو المنتج على المصروفات.",
    ],
    "customers": [
        "تستند الشرائح إلى حداثة آخر شراء، وعدد فواتير الشراء، وقيمة البضائع المسجلة.",
        "تستخدم الحدود رتبة كل عميل ضمن مجموعته، مع قواعد دنيا للحداثة والتكرار ومعاملة متسقة للقيم المتساوية.",
        "تعكس المساهمة المالية سجل الشراء. تؤجل نمذجة المجموعات الإحصائية إلى أن تتوفر عينة وفترة متابعة أكبر.",
    ],
    "suppliers": [
        "الوزن الافتراضي للتقييم ٤٠٪ لتكرار الشراء، و٣٥٪ لتنوع المنتجات ذات المعرّف الموثق، و٢٥٪ لمقلوب حصة الإنفاق. يمكن ضبط الأوزان محليًا.",
        "يستخدم تغير التكلفة وسيط التغير بين أول وآخر سعر شراء مسجل لنفس المورد والمنتج في تاريخين مختلفين.",
        "تقيس تغطية السداد نسبة مستندات الشراء المرتبطة بدفعة واحدة على الأقل. تتطلب التسويات والسلف والمقاصات مراجعة دفتر الأستاذ.",
        "لا تتوفر بيانات موثقة لجودة المورد أو مهل التسليم أو الالتزام بمواعيد التسليم أو جغرافيا التوريد. لا تنطبق مرشحات العملاء والمندوبين على سجلات الشراء.",
    ],
    "inventory": [
        "يمثل الرصيد أحدث لقطة للمنتج والموقع. نطاق التاريخ يقيّد الحركات والمبيعات المرتبطة، ولا يعيد بناء الرصيد في تاريخ سابق.",
        "تستند توصيات إعادة الطلب إلى مهلة افتراضية قابلة للتعديل، وتظهر فقط عند وجود رابط موثوق بين المنتج والمبيعات.",
        "تساوي سرعة البيع الوحدات المرتبطة مقسومة على أيام البيع المرصودة. الرصيد الصفري حالة قائمة، وتقدير خطر النفاد يحتاج إلى طلب موثق.",
    ],
    "forecast": [
        "تستخدم النماذج أيام مبيعات العملاء التي ظهرت في النسخة الاحتياطية. ولا يحوّل النموذج التواريخ غير المرصودة إلى طلب صفري، ولا يسند خطوات التنبؤ إلى تواريخ تقويمية.",
        "تقارن النماذج بتنبؤ متدرج للأيام اللاحقة باستخدام متوسط الخطأ المطلق، والجذر التربيعي لمتوسط مربع الخطأ، والخطأ النسبي الموزون عند توفر أساس صالح، والانحياز.",
        "يتطلب النموذج الموسمي ٤٢ يومًا مرصودًا متتاليًا. وتستخدم النطاقات الاسترشادية ثمانية أخطاء اختبار على الأقل وتتسع مع أفق التنبؤ.",
        "تتعلق التقديرات بقيمة مبيعات البضائع. ويتطلب تخطيط الطلب على مستوى المنتج ربطًا موثقًا بين المبيعات والمخزون.",
    ],
    "actions": [
        "تحدد القواعد والإحصاءات المتينة ونموذج العزل الحالات الجديرة بالمراجعة. تحتاج الحالات الشاذة إلى تحقق مستقل.",
        "يحتفظ سجل المراجعة المحلي بالإقرار وتعيين المسؤول وإغلاق التنبيهات مع وقت كل إجراء.",
    ],
    "quality": [
        "تستند نسب الجودة إلى اختبارات موثقة. ويعرض سجل المشكلات معرّفات المصدر والأدلة بعد إزالة الحقول الحساسة.",
        "تبقى النسخة الاحتياطية الأصلية محفوظة، وتطبق المعالجات الآمنة على الطبقة التحليلية المنقحة.",
    ],
    "etl": [
        "يسجل التاريخ محاولات التشغيل الفعلية. وعندما تتطابق بصمة النسخة يعاد استخدام الحالة التحليلية القائمة مع تسجيل المحاولة.",
    ],
    "warehouse": [
        "تقتصر المعاينة على الجداول التحليلية المعتمدة. افتح السجل للاطلاع على مستوى التفصيل والعلاقات والبيانات المنقحة.",
    ],
    "reports": [
        "يولد أمر الطباعة تقريرًا تنفيذيًا وفق المرشحات المستخدمة. وتقتصر ملفات التصدير على الأعمدة المعروضة.",
    ],
}


def metric(key, value, unit, detail, evidence=None, caption=None, delta=None):
    label, translated = LABELS.get(key, (caption or key.replace("_", " ").capitalize(), None))
    return {"key": key, "label": label, "label_ar": translated, "value": value, "unit": unit,
            "detail": detail, "evidence": evidence, "table": evidence, "table_key": evidence, "delta": delta}


def chart(key, title, rows, y="sales", x="label", kind="bar", unit="EGP", subtitle=None, evidence=None, series=None, title_ar=None):
    result = {"key": key, "title": title, "title_ar": title_ar, "rows": rows, "y": y,
              "x": x, "kind": kind, "unit": unit, "subtitle": subtitle, "table": evidence, "table_key": evidence}
    if series is not None:
        result["series"] = series
    return result


def table(key, title, rows, columns, subtitle=None, title_ar=None):
    columns = columns.split() if isinstance(columns, str) else columns
    return {
        "key": key, "title": title, "title_ar": title_ar, "rows": rows, "subtitle": subtitle,
        "columns": [
            {"key": column, "label": column.replace("_", " ").capitalize(), "unit": COL_UNITS.get(column)}
            if isinstance(column, str) else column for column in columns
        ],
    }


def invoice_columns(scope, partner=False):
    fields = PARTNER_INVOICE_COLUMNS if partner else INVOICE_COLUMNS
    line_scope = bool(scope.product or scope.category)
    labels = {
        "branch": ("Verified branch", "الفرع المؤكّد"),
        "suggested_branch": ("Suggested branch", "الفرع المقترح"),
        "branch_source": ("Branch evidence", "دليل الفرع"),
        "representative": ("Verified representative", "مندوب البيع المؤكّد"),
        "recorded_representative": ("Recorded name", "الاسم المكتوب بالفاتورة"),
        "representative_source": ("Representative evidence", "دليل المندوب"),
        "net": ("Selected line sales" if line_scope else "Merchandise after discount",
                "قيمة البنود المختارة" if line_scope else "قيمة البضائع بعد الخصم"),
        "billed": ("Full invoice total", "إجمالي المستند بالكامل"),
        "paid": ("Document payment allocations", "دفعات المستند المرتبطة"),
        "balance": ("Document open balance", "رصيد المستند المفتوح"),
        "account_party": ("Account party", "طرف الحساب"),
        "date": ("Invoice date", "تاريخ الفاتورة"),
    }
    return [{"key": key, "label": labels[key][0], "label_ar": labels[key][1], "unit": COL_UNITS.get(key)}
            if key in labels else key for key in fields
            if not (line_scope and key in {"paid", "balance"})]


def sales_trend(sales, period="day"):
    groups = {}
    for row in sales:
        if row["net"] is None:
            continue
        date = day(row["date"])
        if period == "week":
            key = str(date - timedelta(days=date.weekday()))
        elif period == "month":
            key = str(date)[:7]
        else:
            key = str(date)
        item = groups.setdefault(key, {"id": key, "date": key, "sales": ZERO, "orders": 0, "days": set()})
        item["sales"] += row["net"]
        item["orders"] += 1
        item["days"].add(date)
    return [{**value, "days": len(value["days"])} for _, value in sorted(groups.items())]


def balances(rows):
    return observed(row["balance"] for row in rows)


def amounts_by(rows, kind, key="amount"):
    groups = defaultdict(lambda: ZERO)
    for row in rows:
        amount = row.get(key)
        if amount is not None:
            groups[str(row.get(kind) or "Unspecified")] += amount
    return [{"id": name, "label": name, "amount": amount} for name, amount in sorted(groups.items(), key=lambda item: -item[1])]


def visible_invoice_rows(rows):
    entries = strip_records(rows)
    for row in entries:
        row["suggested_branch"] = row.get("branch_display") if row.get("suggested_branch_id") else None
    return sorted(entries, key=lambda row: (str(row["date"]), str(row["number"])), reverse=True)


class Reports:
    def __init__(self, retail, scope, state, warehouse_audit, reviews):
        self.retail = retail
        self.scope = scope
        self.state = state
        self.warehouse_audit = warehouse_audit
        self.reviews = reviews
        self.reference = scope.end or retail.last
        self._memo = {}

    def memo(self, name, compute):
        if name not in self._memo:
            self._memo[name] = compute()
        return self._memo[name]

    @property
    def invoices(self):
        return self.memo("invoices", lambda: self.retail.invoice_records(self.scope))

    @property
    def sales(self):
        return self.memo("sales", lambda: self.retail.sales(self.invoices))

    @property
    def lines(self):
        return self.memo("lines", lambda: self.retail.sales_lines(self.sales))

    @property
    def purchases(self):
        return self.memo("purchases", lambda: self.retail.purchase_records(self.scope))

    @property
    def return_rows(self):
        return self.memo("returns", lambda: self.retail.return_events(self.scope))

    @property
    def clients(self):
        return self.memo("clients", lambda: customers(self.retail, self.sales, self.reference))

    @property
    def vendors(self):
        import os

        def compute():
            weights = (0.40, .35, .25)
            try:
                custom = tuple(float(value) for value in os.environ.get("ABO_SUPPLIER_WEIGHTS", "").split(","))
                if len(custom) == 3 and all(0 <= value <= 1 for value in custom) and abs(sum(custom) - 1) <= .00001:
                    weights = custom
            except ValueError:
                pass
            return vendor_metrics(self.retail, self.purchases, weights)

        return self.memo("vendors", compute)

    @property
    def stock_rows(self):
        return self.memo("stock", lambda: stock(self.retail, self.scope, self.sales))

    @property
    def all_alerts(self):
        def compute():
            results = alerts(self.retail, self.invoices, self.sales, self.clients, self.vendors, self.stock_rows, self.reference)
            for row in results:
                review = self.reviews.get(row["id"], {})
                row.update(review)
                row["category"] = row["entity"]
                row["suggested_role"] = {"invoices":"Finance / Sales", "customers":"Customer Success", "suppliers":"Procurement", "inventory":"Inventory Control"}.get(row["entity"], "Operations")
                row["snapshot_at"] = self.state.get("last_successful_refresh")
                row["snapshot_fingerprint"] = self.state.get("source_fingerprint")
            return results

        return self.memo("alerts", compute)

    def customer_revenue(self):
        return observed(row["net"] for row in self.sales)

    def operating_brief(self):
        """Separate sale, purchase and account-document scopes for the workspace."""
        line_scope = bool(self.scope.product or self.scope.category)
        purchases = [row for row in self.purchases if row["eligible"]]
        partners = [row for row in self.invoices if row["eligible"] and row["party_type"] in {"supplier", "importer"}]
        return {
            "start": self.scope.start or self.retail.first,
            "end": self.scope.end or self.retail.last,
            "line_scope": line_scope,
            "sales": {"documents": len(self.sales), "amount": self.customer_revenue(),
                      "priced_documents": sum(row["net"] is not None for row in self.sales),
                      "billed": observed(row["billed"] for row in self.sales) if not line_scope else None,
                      "paid": observed(row["paid"] for row in self.sales), "open": balances(self.sales)},
            "purchases": {"documents": len(purchases), "amount": observed(row["expenditure"] for row in purchases),
                          "paid": observed(row["paid"] for row in purchases),
                          "open": observed(row["unallocated"] for row in purchases)},
            "account_documents": {"documents": len(partners), "amount": observed(row["net"] for row in partners)},
            "branches": grouped_sales(self.sales, "branch_id", "branch"),
            "attention": {
                "missing_branch": sum(row["branch_id"] == UNKNOWN for row in self.sales),
                "missing_representative": sum(row["representative_id"] == UNKNOWN for row in self.sales),
                "item_reconciliation": sum(not row["itemized_reconciled"] and not row["amount_only"] for row in self.sales),
                "stock_risk": sum(row["review"] in {"Negative stock", "Zero recorded stock", "Potential stockout"}
                                  for row in self.stock_rows),
                "cost_coverage": self.costs()["coverage"],
            },
        }

    def return_adjusted(self):
        revenue = self.customer_revenue()
        if revenue is None:
            return None
        rows = [row for row in self.return_rows if row["party_type"] == "customer"]
        if any(row["net_adjustment"] is None for row in rows):
            return None
        return revenue - total(row["net_adjustment"] for row in rows)

    def comparable(self):
        previous = self.scope.earlier(self.retail.first, self.retail.last)
        if previous is None or self.retail.first is None or previous.end < self.retail.first:
            return None
        if previous.start < self.retail.first or (self.scope.end or self.retail.last) > self.retail.last:
            return None
        prior = self.retail.sales(self.retail.invoice_records(previous))
        previous_value = observed(row["net"] for row in prior)
        current = self.customer_revenue()
        return rate(current - previous_value, previous_value) if current is not None and previous_value is not None else None

    def costs(self):
        revenue = self.customer_revenue()
        keyed_lines = [row for row in self.lines if row["net"] is not None and row["recorded_cost"] is not None]
        costed_revenue = observed(row["net"] for row in keyed_lines)
        cogs = observed(row["recorded_cost"] for row in keyed_lines)
        coverage = rate(costed_revenue or ZERO, revenue)
        return {"cogs": cogs, "covered": costed_revenue, "coverage": coverage,
                "gross_profit": costed_revenue - cogs if costed_revenue is not None and cogs is not None else None,
                "margin": rate(costed_revenue - cogs, costed_revenue) if cogs is not None and costed_revenue is not None and coverage == 100 else None}

    def notes_sales(self):
        return [
            "Customer sales use eligible current invoices recorded to customer accounts. Supplier and importer invoices appear separately because party labels and ledger direction do not establish retail revenue.",
            "Merchandise revenue uses invoice subtotal less invoice discount, excluding shipping and tax. Net customer sales also deduct linked recorded customer return value less replacement value on return event date. Payments never feed revenue.",
            "Invoice dates define sales scope. Linked receipts reflect eligible invoice allocations through the selected end date when set. A product selection uses identifiable lines, prorates supported header discounts and leaves payments or balances unallocated.",
            "Manual item descriptions aggregate exact normalized wording. Identical labels do not establish a match to a product master record or inventory balance.",
            "A suggested branch is shown when the invoice branch is missing and the same party has one observed branch or an available customer profile branch. Branch totals and filters use verified invoice branches.",
    "The recorded representative label and suggested branch appear separately from verified attribution. Performance and filters use verified identities.",
    "Product and category amounts require reconciled invoice lines. Full document totals remain as evidence and document payments and balances are omitted from item-scoped tables.",
    "Product description categories can be assigned without creating a sale-to-stock link. Bundles spanning categories retain their whole line amount.",
    "Amounts are presented in EGP for this Egyptian retail backup. It has no populated currency field; explicitly tagged non-EGP rows are excluded with no FX translation.",
        ]

    def content(self, page):
        return getattr(self, page)()

    def executive(self):
        revenue = self.customer_revenue()
        growth = self.comparable()
        costs = self.costs()
        verified_purchases = [row for row in self.purchases if row["eligible"]]
        partner = [row for row in self.invoices if row["eligible"] and row["party_type"] in {"supplier", "importer"}]
        branches = grouped_sales(self.sales, "branch_id", "branch")
        reps = grouped_sales(self.sales, "representative_id", "representative")
        kpis = [
            metric("revenue", revenue, "EGP", "Subtotal less invoice discount on valid customer invoices. Product filters allocate discounts only on line-reconciled invoices.", "invoices", delta=growth),
            metric("orders", len(self.sales), "count", "Count of eligible current customer invoice headers in scope.", "invoices"),
            metric("receivables", balances(self.sales), "EGP", "Positive invoice total less linked invoice receipts. Statement settlements or return cash are not inferred.", "invoices"),
            metric("stock_exposure", observed(row["reference_exposure"] for row in self.stock_rows), "EGP", "Latest recorded quantities multiplied by positive product master cost. A reference estimate, separate from booked cost.", "stock"),
            metric("net_sales", self.return_adjusted(), "EGP", "Customer merchandise revenue less supportable customer return adjustment.", "returns"),
            metric("average_order", money(revenue / len(self.sales)) if revenue is not None and self.sales else None, "EGP", "Customer merchandise revenue divided by recorded eligible customer orders.", "invoices"),
            metric("units", observed(row["quantity"] for row in self.lines), "count", "Positive observed line quantities. Amount-only sales have no units.", "product_mix"),
            metric("margin", costs["margin"], "%", "Gross profit on merchandise revenue is displayed only with complete recorded transaction cost coverage.", "invoices"),
            metric("customers", len(self.clients), "count", "Customer IDs resolved to the customer master and present in scoped valid sales.", "customers"),
            metric("vendor_spend", observed(row["expenditure"] for row in verified_purchases), "EGP", "Eligible supplier purchase headers, or scoped purchase lines when product selected.", "purchases"),
            metric("returns", observed(row["returned_value"] for row in self.return_rows), "EGP", "Reported returned item value across linked account types, separate from cash refund.", "returns"),
            metric("partner_invoices", observed(row["net"] for row in partner), "EGP", "Eligible merchandise invoice activity on supplier or importer accounts, shown as a distinct account flow.", "partner_invoices"),
        ]
        return {
            "operating_brief": self.operating_brief(), "kpis": kpis, "charts": [
                chart("daily_sales", "Daily customer sales", sales_trend(self.sales), x="date", kind="line", subtitle="Observed invoice dates", evidence="invoices", title_ar="مبيعات العملاء اليومية"),
                chart("branch_sales", "Branch performance", branches, evidence="invoices", title_ar="أداء الفروع"),
                chart("weekly_sales", "Weekly customer sales", sales_trend(self.sales, "week"), x="date", kind="line", subtitle="Monday week start. Observed invoices only.", evidence="invoices", title_ar="مبيعات العملاء الأسبوعية"),
                chart("rep_sales", "Verified representative revenue and unassigned revenue", reps, evidence="invoices", title_ar="المبيعات حسب المندوب المؤكّد وغير المسندة"),
            ], "tables": [
                table("invoices", "Customer invoice evidence", visible_invoice_rows(self.sales), invoice_columns(self.scope), title_ar="فواتير بيع العملاء"),
                table("partner_invoices", "Supplier and importer account documents", visible_invoice_rows(partner), invoice_columns(self.scope, True), title_ar="مستندات حسابات الموردين والمستوردين"),
                table("product_mix", "Recorded product descriptions", products(self.lines), PRODUCT_MIX_COLUMNS),
                table("customers", "Customer contribution", self.clients, "customer segment monetary contribution frequency recency"),
                table("purchases", "Supplier purchase evidence", strip_records(verified_purchases), PAYOUT_COLUMNS),
                table("returns", "Return evidence", self.return_rows, RETURN_COLUMNS),
                table("stock", "Inventory reference exposures", self.stock_rows, "product quantity reference_unit_cost reference_exposure snapshot_date"),
            ], "notes": self.notes_sales() + [
                "Period change uses an equally long immediately preceding interval. It requires both intervals to be within observed backup bounds and returns unavailable when there is no comparable denominator.",
                "Date selects demand evidence for inventory and does not reconstruct historical stock. Customer and representative filters do not apply to stock or procurement. Branch restriction excludes unidentified event branches.",
            ],
        }

    def sales_page(self):
        result = self.executive()
        product_sales = products(self.lines)
        monthly = sales_trend(self.sales, "month")
        comparable_months = []
        for index, row in enumerate(monthly):
            prior = monthly[index - 1] if index else None
            month_start = day(f"{row['date']}-01")
            next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
            month_end = next_month - timedelta(days=1)
            bounded = self.retail.first and self.retail.last and (self.scope.start or self.retail.first) <= month_start and (self.scope.end or self.retail.last) >= month_end
            growth = None
            if bounded and prior and prior.get("bounded"):
                growth = rate(row["sales"] - prior["sales"], prior["sales"])
            row["bounded"] = bool(bounded)
            comparable_months.append({**row, "period_change": growth})
        receipts = [payment for row in self.sales for payment in row["payments"]]
        methods = amounts_by(receipts, "payment_method")
        revenue = self.customer_revenue()
        concentration = rate(total(row["sales"] for row in product_sales[:5]), revenue)
        result["kpis"] = [
            metric("gross", observed(row["subtotal"] for row in self.sales), "EGP", "Sum of scoped invoice merchandise subtotals before invoice-level discounts.", "invoices"),
            *result["kpis"][:3], metric("mix_concentration", concentration, "%", "Top five exact item descriptions as a share of customer merchandise revenue, including amount-only sales in the denominator.", "product_mix", "Top five description share"),
        ]
        result["charts"] = result["charts"][:2] + [
            chart("monthly_sales", "Monthly customer sales", monthly, x="date", evidence="monthly", subtitle="Partial periods remain visible"),
            chart("top_products", "Leading product descriptions", product_sales[:10], evidence="product_mix"),
            chart("low_products", "Low-selling recorded descriptions", products(self.lines, False)[:10], evidence="product_mix"),
            chart("method_mix", "Linked customer receipts by method", methods, y="amount", evidence="payments"),
        ]
        result["tables"] += [
            table("monthly", "Monthly and comparable-period evidence", comparable_months, "date sales orders days bounded period_change"),
            table("payments", "Invoice payment allocations", receipts, "date invoice_id payment_method amount source"),
        ]
        return result

    def finance(self):
        costs = self.costs()
        receipts = [payment for row in self.invoices if row["eligible"] for payment in row["payments"]]
        customer_receipts = [payment for payment in receipts if payment["party_type"] == "customer"]
        payment_receipts = {row["receipt_number"] for row in receipts if row.get("receipt_number")}
        vendor_receipts = {item["receipt_number"] for row in self.purchases for item in row["payments"] if item.get("receipt_number")}
        invoice_ids = {row["id"] for row in self.invoices if row["eligible"]}
        ledger = []
        expenses = []
        for row in self.retail.rows("ledger"):
            if not self.scope.contains(row.get("date")) or not uses_egp(row):
                continue
            if self.scope.branch and self.scope.branch != self.retail.branch(row):
                continue
            if self.scope.supplier and self.scope.supplier != self.retail.supplier_id(row):
                continue
            if any((self.scope.customer, self.scope.product, self.scope.category, self.scope.representative, self.scope.status)) and eid(row, "invoice_id") not in invoice_ids:
                continue
            ledger.append({
                "id": eid(row), "date": row.get("date"), "type": row.get("type"), "source": row.get("source"),
                "party_type": row.get("party_type"), "supplier": self.retail.display(self.retail.suppliers, self.retail.supplier_id(row)),
                "amount": money(row.get("amount")), "treasury_effect": money(row.get("treasury_effect")), "invoice_id": row.get("invoice_id"),
                "overlap": bool(row.get("receipt_number") in payment_receipts or row.get("receipt_number") in vendor_receipts or row.get("invoice_id") or row.get("purchase_id")),
            })
        for row in self.retail.rows("expenses"):
            if self.scope.contains(row.get("date")) and uses_egp(row) and (not self.scope.branch or self.scope.branch == self.retail.branch(row)):
                expenses.append({"id": eid(row), "date": row.get("date"), "type": row.get("type"), "amount": money(row.get("amount")), "payment_method": row.get("payment_method")})
        eligible_purchases = [row for row in self.purchases if row["eligible"]]
        ledger_cash = observed(row["treasury_effect"] for row in ledger)
        excluded = [row for row in self.invoices if row["status"] in {"cancelled", "canceled", "void", "voided"}]
        reconcile = [{
            "id": row["id"], "number": row["number"], "date": row["date"], "status": row["status"],
            "header_residual": row["header_residual"], "item_residual": row["item_residual"],
            "amount_only": row["amount_only"], "overpayment": row["overpayment"],
        } for row in self.invoices]
        return {
            "kpis": [
                metric("revenue", self.customer_revenue(), "EGP", "Eligible customer invoice subtotal less discount.", "invoices"),
                metric("net_sales", self.return_adjusted(), "EGP", "Eligible customer invoice merchandise less supportable linked customer return merchandise adjustment.", "returns"),
                metric("payments", observed(row["amount"] for row in customer_receipts), "EGP", "Eligible linked customer invoice receipt amounts. Cash movements and ledger settlements are separate.", "payments"),
                metric("receivables", balances(self.sales), "EGP", "Positive customer invoice bill less linked recorded receipts, before unreconciled ledger postings.", "invoices"),
                metric("cost_coverage", costs["coverage"], "%", "Customer merchandise with positive transaction-level recorded cost divided by customer merchandise revenue.", "invoices"),
                metric("customer_discounts", observed(row["discount"] for row in self.sales), "EGP", "Invoice-level discounts on eligible customer merchandise.", "invoices"),
                metric("costed_cogs", costs["cogs"], "EGP", "Recorded cost restricted to costed eligible customer lines. Full COGS remains unavailable when coverage is incomplete.", "invoices", "COGS on costed lines"),
                metric("costed_profit", costs["gross_profit"], "EGP", "Net revenue less recorded costs on costed customer lines. Profit for the remaining lines is unavailable.", "invoices", "Gross profit on costed lines"),
                metric("margin", costs["margin"], "%", "Available only with complete recorded sale cost coverage.", "invoices"),
                metric("document_purchase_gap", observed(row["unallocated"] for row in eligible_purchases), "EGP", "Open purchase document amount after linked payments. Supplier liabilities cannot be certified without reconciling ledger accounts.", "purchases", "Purchase document payment gap"),
                metric("operating_expenses", observed(row["amount"] for row in expenses), "EGP", "Recorded expense amounts filtered by date and verified expense branch where assigned.", "expenses"),
                metric("ledger_treasury", ledger_cash, "EGP", "Signed ledger treasury-effect field, shown on its own source basis.", "ledger", "Recorded ledger treasury effect"),
                metric("excluded_billings", observed(row["billed"] for row in excluded), "EGP", "Current cancelled and void invoice totals excluded from eligible activity.", "reconciliation", "Excluded cancelled billings"),
            ], "charts": [
                chart("finance_daily", "Customer merchandise sales", sales_trend(self.sales), x="date", kind="line", evidence="invoices"),
                chart("cash_by_method", "Linked customer receipts by method", amounts_by(customer_receipts, "payment_method"), y="amount", evidence="payments"),
            ], "tables": [
                table("invoices", "Customer invoices", visible_invoice_rows([row for row in self.invoices if row["party_type"] == "customer"]), invoice_columns(self.scope), title_ar="فواتير العملاء"),
                table("partner_invoices", "Supplier and importer account documents", visible_invoice_rows([row for row in self.invoices if row["party_type"] != "customer"]), invoice_columns(self.scope, True), title_ar="مستندات الحسابات الأخرى"),
                table("reconciliation", "Invoice reconciliation", reconcile, "number date status header_residual item_residual amount_only overpayment"),
                table("payments", "Linked customer receipts", customer_receipts, "date invoice_id party_type payment_method amount source", title_ar="دفعات مستندات العملاء"),
                table("partner_payments", "Linked partner document payments", [row for row in receipts if row["party_type"] != "customer"], "date invoice_id party_type payment_method amount source", title_ar="دفعات مستندات الموردين والمستوردين"),
                table("ledger", "Ledger postings and possible overlap", ledger, "date party_type supplier type source amount treasury_effect overlap invoice_id"),
                table("purchases", "Supplier purchase documents", strip_records(eligible_purchases), PAYOUT_COLUMNS),
                table("expenses", "Operating expenses", expenses, "date type payment_method amount"),
                table("returns", "Return and cash effects", self.return_rows, RETURN_COLUMNS),
            ], "notes": self.notes_sales() + [
                "Invoice arithmetic tests header total against subtotal minus discount plus shipping and tax. Amount-only documents are exempt from line coverage. Historical invoice versions never contribute to financial totals.",
                "Ledger overlaps are flagged by explicit invoice/purchase links or matching available receipt numbers. These checks are incomplete; ledger and invoice/purchase receipts are never summed into a consolidated cash figure.",
                "Purchase balance measures linked document allocations. Supplier/importer ledger balances, invoice activity and procurement obligations cannot be consolidated with the available semantics.",
                "Expense postings have independent date and branch context. Customer, representative, supplier and product filters do not apply to expenses.",
            ],
        }

    def customers(self):
        segments = Counter(row["segment"] for row in self.clients)
        identified = observed(row["monetary"] for row in self.clients)
        return {
            "kpis": [
                metric("customers", len(self.clients), "count", "Customer IDs matched to the master and recorded eligible purchases.", "customers"),
                metric("repeat", sum(bool(row["repeat"]) for row in self.clients), "count", "Customers with at least two eligible purchase invoices.", "customers", "Repeat customers"),
                metric("retention", sum(row["segment"] in {"At Risk", "Inactive Customers"} for row in self.clients), "count", "Customer cohorts with risk or inactivity signals.", "customers", "Retention candidates"),
                metric("customer_concentration", rate(total(row["monetary"] for row in self.clients[:5]), identified), "%", "Top five identified customer contributions divided by attributed revenue.", "customers", "Top five customer share"),
            ], "charts": [
                chart("segments", "RFM segmentation", [{"label": key, "count": count} for key, count in segments.most_common()], "count", unit="count", evidence="customers"),
                chart("customer_contribution", "Customer sales contribution", [{"id": row["id"], "label": row["customer"], "sales": row["monetary"]} for row in self.clients[:10]], evidence="customers"),
            ], "tables": [table("customers", "Customer retention profiles", self.clients,
                               "customer segment frequency recency monetary average_basket contribution last_purchase preference recommendation"),
                          table("invoices", "Customer history", visible_invoice_rows(self.sales), invoice_columns(self.scope))],
            "notes": [
                f"RFM reference date {self.reference or 'unavailable'}. Recency is days since latest purchase, frequency is invoice count and monetary value is recorded merchandise.",
                "Segments use cohort quantile thresholds, minimum 7 days for the recent band, 21 days for risk, 35 for inactivity, at least two purchases for frequency, and inclusive thresholds for ties.",
                "Monetary contribution is historical. Customer clustering is deferred because this dataset has a small number of identifiable purchasers and short observation coverage.",
            ],
        }

    def suppliers(self):
        purchases = [row for row in self.purchases if row["eligible"]]
        total_spend = observed(row["expenditure"] for row in purchases)
        return {
            "kpis": [
                metric("vendor_spend", total_spend, "EGP", "Eligible supplier expenditure from purchase documents.", "purchases"),
                metric("vendor_count", len(self.vendors), "count", "Suppliers and importers with a purchase in scope.", "suppliers", "Active vendors"),
                metric("supplier_concentration", rate(total(row["expenditure"] for row in self.vendors[:3]), total_spend), "%", "Top three purchase parties' share of eligible expenditure.", "suppliers", "Top three vendor share"),
                metric("vendor_payments", observed(row["paid"] for row in purchases), "EGP", "Payments allocated directly to current supplier purchase documents. Ledger settlements are excluded.", "purchases", "Linked purchase payments"),
            ], "charts": [
                chart("vendor_spending", "Purchasing exposure by vendor", [{"label": row["supplier"], "amount": row["expenditure"], "id": row["id"]} for row in self.vendors[:10]], "amount", evidence="suppliers"),
                chart("vendor_coverage", "Purchase payment linkage coverage", [{"id": row["id"], "label": row["supplier"], "coverage": row["linked_payment_coverage"]} for row in self.vendors[:10]], "coverage", unit="%", evidence="suppliers"),
            ], "tables": [
                table("suppliers", "Vendor scorecard and comparison", self.vendors, SUPPLIER_COLUMNS),
                table("purchases", "Supplier purchase documents", strip_records(purchases), PAYOUT_COLUMNS),
                table("purchase_lines", "Purchased product sourcing", [
                    {"id": eid(line), "date": row["date"], "supplier": row["supplier"], "product": line.get("name"),
                     "product_id": line.get("product_id"), "quantity": decimal(line.get("quantity")),
                     "unit_cost": money(line.get("unit_cost")), "line_total": money(line.get("total")), "purchase_id": row["id"]}
                    for row in purchases for line in row["lines"]
                ], "date supplier product quantity unit_cost line_total purchase_id"),
            ], "notes": [
                "Default score weights are 40% purchase frequency relative to the observed leader, 35% sourced SKU breadth relative to the observed leader and 25% inverse expenditure share. Deployments can override ABO_SUPPLIER_WEIGHTS with three weights totaling 1.",
                "Cost change is the median percentage difference between first and latest differently dated recorded unit costs for matching vendor and master SKU.",
                "Payment coverage refers to purchase documents with at least one linked payment. Ledger advances, offsets and settlements require business reconciliation before a certified liability can be displayed.",
                "Supplier delivery, receipt-based lead time, on-time performance, quality and sourcing geography are unavailable. Customer and representative filters do not apply to purchase records.",
            ],
        }

    def inventory(self):
        moves = []
        for row in self.retail.rows("movements"):
            if not self.scope.contains(row.get("date")) or (self.scope.branch and self.scope.branch != self.retail.branch(row)):
                continue
            key = eid(row, "product_id")
            if self.scope.product and self.scope.product != key:
                continue
            if self.scope.supplier and key not in {item["id"] for item in self.stock_rows}:
                continue
            moves.append({"id": eid(row), "date": row.get("date"), "product": self.retail.display(self.retail.products, key),
                          "quantity": decimal(row.get("quantity")), "type": row.get("type"), "location": row.get("location_id"),
                          "after_quantity": decimal(row.get("after_quantity"))})
        exposure = sorted(self.stock_rows, key=lambda row: -(row["reference_exposure"] or ZERO))
        return {
            "kpis": [
                metric("inventory_units", observed(row["quantity"] for row in self.stock_rows), "count", "Sum of latest reported units across identifiable product-location balances.", "stock", "Recorded stock units"),
                metric("stock_exposure", observed(row["reference_exposure"] for row in self.stock_rows), "EGP", "Yield from quantity × positive master reference unit cost. No transaction valuation method is implied.", "stock"),
                metric("stock_zero", sum(row["review"] == "Zero recorded stock" for row in self.stock_rows), "count", "Products with zero quantity in the available snapshot.", "stock", "Zero recorded stock"),
                metric("stock_velocity", sum(row["velocity"] is not None for row in self.stock_rows), "count", "Stock products with verified sales link and at least seven observed selected sales dates.", "stock", "Products with demand coverage"),
            ], "charts": [
                chart("exposure", "Largest stock reference exposures", [{"id": row["id"], "label": row["product"], "amount": row["reference_exposure"]} for row in exposure[:10]], "amount", evidence="stock"),
                chart("review_inventory", "Stock review categories", [{"label": key, "count": count} for key, count in Counter(row["review"] for row in self.stock_rows).most_common()], "count", unit="count", evidence="stock"),
            ], "tables": [
                table("stock", "Inventory and advisory planning", self.stock_rows, "product quantity reference_exposure snapshot_date velocity stock_days reorder_quantity last_movement last_sale review"),
                table("movements", "Stock movement evidence", moves, "date product type quantity after_quantity location"),
            ], "notes": [
                "Balance records describe a product-location snapshot. Unidentified branch links prevent branch-level stock claims. Date filters scope movements and matched sales; the latest balance snapshot remains as recorded.",
                f"Reorder calculations are advisory. The current scenario assumes {self.scope.lead_time} active sales observations to receive stock; transaction-linked demand must exist before any quantity is suggested.",
                "Stock velocity is verified units sold divided by observed customer sales days. Zero stock is distinct from forecast stockout. Slow movement requires identified sale evidence; dead stock cannot be inferred from absent product linkage.",
            ],
        }

    def forecast(self):
        history = sales_trend(self.sales)
        result = forecast(history, self.scope.horizon)
        return {
            "kpis": [
                metric("forecast_method", result["selected"], "text", "Selected by chronological holdout MAE against a naïve baseline.", "models", "Selected method"),
                metric("forecast_observations", len(history), "count", "Customer sales dates with observed merchandise values.", "history", "Observed sales dates"),
                metric("forecast_holdout", result["holdout"], "count", "Later held-out observations evaluated with rolling-origin evaluation.", "backtest", "Validation observations"),
                metric("forecast_first", result["predictions"][0]["forecast"] if result["predictions"] else None, "EGP", "Estimated next observed sales day merchandise, conditional on activity being observed.", "forecast", "Next observed-day estimate"),
            ], "charts": [
                chart("forecast_history", "Observed customer sales", history, x="date", kind="line", evidence="history"),
                chart("projected_sales", "Next observed-day estimates", result["predictions"], "forecast", "step", "line",
                      evidence="forecast", series=[{"key": "forecast", "label": "Estimate"}, {"key": "lower", "label": "Lower"}, {"key": "upper", "label": "Upper"}]),
                chart("backtest", "Chronological test results", result["backtest"], "actual", "date", "line", evidence="backtest",
                      series=[{"key": "actual", "label": "Actual"}, {"key": "forecast", "label": "Estimate"}]),
            ], "tables": [
                table("models", "Forecast model comparison", result["models"], "method mae rmse wape bias test_observations"),
                table("forecast", "Forecast horizon estimates", result["predictions"], "step forecast lower upper"),
                table("history", "Source history by observed day", history, "date sales orders"),
                table("backtest", "Held-out rolling validation", result["backtest"], "date actual forecast error"),
            ], "notes": [
                "Backup coverage does not establish whether unobserved dates had zero demand or missing records. Planning models therefore operate on observed customer sales days and horizon steps carry no specific calendar date.",
                "Weights and model choices compare rolling historical one-step predictions to later actual values using MAE, RMSE, WAPE where defined and signed mean forecast-minus-actual bias.",
                "Seasonal naïve requires at least 42 consecutive observed dates. Up to a 12-observation holdout is used and intervals require eight residuals. Displayed bands use the empirical 80th percentile absolute error widened by the square root of horizon step.",
                "Forecasts are advisory and assess merchandise sales value. SKU demand requires a verified product join to stock history.",
            ],
        }

    def actions(self):
        rows = self.all_alerts
        active = [row for row in rows if row["status"] != "resolved"]
        grouped = Counter(row["severity"] for row in active)
        return {
            "kpis": [
                metric("alert_open", len(active), "count", "Signals requiring review or follow-up.", "alerts", "Active review signals"),
                metric("alert_high", grouped["high"] + grouped["critical"], "count", "Active signals ranked high or critical.", "alerts", "High-priority signals"),
                metric("alert_resolved", sum(row["status"] == "resolved" for row in rows), "count", "Signals explicitly resolved by a reviewer.", "alerts", "Resolved signals"),
            ], "charts": [
                chart("alert_severity", "Active alerts by severity", [{"label": key, "count": grouped[key]} for key in ("critical", "high", "medium", "low") if grouped[key]], "count", unit="count", evidence="alerts"),
            ], "tables": [table("alerts", "Prioritized action queue", rows, "severity title status owner evidence method certainty action")],
            "notes": [
                "Rules, robust statistics and Isolation Forest when eligible surface review candidates. Statistical anomalies require independent evidence and must not be treated as confirmed fraud.",
                "Acknowledgements, assignments and resolutions are stored in a local review log with timestamps.",
            ],
        }

    def quality(self):
        audit = self.warehouse_audit()
        source = audit.get("source_inventory", [])
        if isinstance(source, dict):
            source = [{"store": key, **(item if isinstance(item, dict) else {"count": item})} for key, item in source.items()]
        counts = audit.get("by_severity", {})
        if isinstance(counts, dict):
            severity = [{"label": key, "count": value} for key, value in counts.items()]
        else:
            severity = [{"label": row.get("severity") or row.get("label"), "count": row.get("count")} for row in counts]
        entities = audit.get("by_entity", {})
        if isinstance(entities, dict):
            by_entity = [{"label": key, "count": value} for key, value in entities.items()]
        else:
            by_entity = [{"label": row.get("entity") or row.get("label"), "count": row.get("count")} for row in entities]
        issue_rows = [{**row, "id": row["issue_id"], "can_apply": row.get("rule_id") == "DQ07" and row.get("applied_correction") is not None}
                      for row in audit.get("issues", [])]
        score_names = {
            "completeness": "Populated required values divided by tested required values.",
            "validity": "Passed rule evaluations divided by applicable validity checks.",
            "uniqueness": "Unique identifier checks passed divided by identifier checks.",
            "referential_integrity": "Resolved relationship references divided by tested populated references.",
        }
        return {
            "kpis": [
                metric("records", audit.get("total_records"), "count", "Source records inspected across discovered stores.", "sources", "Records inspected"),
                *[metric(key, audit.get(key), "%", formula, "issues") for key, formula in score_names.items()],
                metric("manual_review", audit.get("manual_review_count"), "count", "Issues still requiring an explicit owner decision.", "issues", "Manual review items"),
            ],
            "charts": [chart("quality_severity", "Issue severity", severity, "count", unit="count", evidence="issues"),
                       chart("quality_entities", "Issues by source table", sorted(by_entity, key=lambda row: -(row["count"] or 0))[:12], "count", unit="count", evidence="issues")],
            "tables": [table("issues", "Data quality issue review", issue_rows, "entity record_id field rule_id severity classification original_value proposed_corrected_value applied_correction review_status explanation"),
                       table("sources", "Source inventory", source, "entity record_count documented_count count_matches_documented coverage schema_fields withheld_field_observations"),
                       table("quality_scores", "Quality rule denominators", [{"id": key, "metric": key, **row} for key, row in audit.get("quality_metrics", {}).items()], "metric passed checked percent"),
                       table("data_dictionary", "Discovered safe fields", [
                           {**item, "types": ", ".join(f"{key} ({count})" for key, count in item.get("types", {}).items())}
                           for item in audit.get("data_dictionary", [])
                       ], "entity path occurrences empty types"),
                       table("lineage", "Source-to-warehouse reconciliation", [
                           {"name": key, **item} for key, item in audit.get("reconciliation", {}).items()
                       ], "name source grain extracted loaded rejected nested")],
            "notes": ["Quality percentages reflect documented ETL checks. The issue log preserves source identifiers and sanitized evidence.",
                      "Source backup remains immutable. Approved safe normalization changes enter only the curated analytical layer."],
        }

    def etl(self):
        runs = self.state.get("runs", [])
        scheduler = self.state.get("scheduler") or {}
        durations = [{"label": str(row.get("started_at") or "")[:19], "duration": row.get("duration_ms")} for row in reversed(runs[:12])]
        return {
            "kpis": [
                metric("warehouse_loaded", self.state.get("records_loaded"), "count", "Warehouse records loaded on the last successful run.", "runs", "Records loaded"),
                metric("warehouse_rejected", self.state.get("records_rejected"), "count", "Rows rejected during the last successful warehouse run.", "runs", "Records rejected"),
                metric("elapsed", self.state.get("duration_ms"), "ms", "Measured duration of the last warehouse execution.", "runs", "Refresh duration"),
                metric("scheduler", "Active" if scheduler.get("active") else "Inactive", "text", "The scheduler is active only with a recent live heartbeat.", "runs", "Local scheduler"),
            ], "charts": [chart("submission_duration", "ETL execution history", durations, "duration", unit="ms", evidence="runs")],
            "tables": [
                table("runs", "Pipeline run log", [{"id": row["run_id"], **row} for row in runs], "run_id status started_at completed_at records_loaded records_rejected duration_ms source_fingerprint error"),
                table("pipeline", "ETL stage definitions", [
                    {"step": name, "role": role} for name, role in [
                        ("Raw", "Read and fingerprint authorized backup"), ("Staging", "Discover source and flatten allowlisted nested records"),
                        ("Validate", "Apply documented rules and quarantine invalid material"), ("Transform", "Normalize types and sanitize fields"),
                        ("Warehouse", "Refresh curated tables transactionally"), ("Analytics", "Read current sanitized analytical tables"),
                    ]], "step role"),
            ], "notes": ["The run log records actual attempts. A repeated fingerprint reuses the analytical state and preserves run history.",
                         f"Last successful refresh {self.state.get('last_successful_refresh') or 'unavailable'}."],
        }

    def warehouse(self):
        rows = [{"id": row.get("name"), **row} for row in self.state.get("tables", [])]
        return {
            "kpis": [
                metric("warehouse_tables", sum(str(row.get("kind")).lower() == "table" for row in rows), "count", "Inspectable curated tables.", "tables", "Warehouse tables"),
                metric("warehouse_views", sum(str(row.get("kind")).lower() == "view" for row in rows), "count", "Inspectable analytical SQL views.", "tables", "Analytical views"),
            ],
            "charts": [], "tables": [table("tables", "Warehouse tables and views", rows, "name kind count grain")],
            "notes": ["Warehouse previews use a curated table allowlist. Preview the table row to inspect its grain, relationships and sanitized records."],
        }

    def reports(self):
        sales = self.executive()
        return {
            "kpis": sales["kpis"][:4], "charts": [], "tables": [
                table("executive_summary", "Executive report measures", [
                    {"id": row["key"], "measure": row["label"], "value": row["value"], "unit": row["unit"], "definition": row["detail"]}
                    for row in sales["kpis"]
                ], "measure value unit definition"),
                *sales["tables"],
            ], "notes": self.notes_sales() + ["Page print generates a scoped executive report. CSV exports contain the same allowlisted records as their table."],
        }


def display_page(reports, page):
    result = reports.sales_page() if page == "sales" else reports.content(page)
    notes = OPERATING_NOTES_AR.get("executive" if page == "sales" else page, [])
    if page in {"executive", "sales", "finance", "reports"}:
        notes = SALES_NOTES_AR + notes
    if page == "customers" and reports.reference:
        notes = [f"التاريخ المرجعي للتقسيم هو {reports.reference}.", *notes]
    if page == "etl" and reports.state.get("last_successful_refresh"):
        notes = [*notes, f"آخر تحديث ناجح {reports.state['last_successful_refresh']}."]
    return {**result, "notes_ar": notes}
