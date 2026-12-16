"""Offline evidence assistant: closed intent set, no arbitrary SQL or LLM."""
from .views import display_page

INTENTS = {
    'performance': ('executive', 'Review these scoped executive indicators.', 'راجع مؤشرات الأداء ضمن النطاق المحدد.'),
    'sales': ('sales', 'Compare observed sales and invoice volumes; trends alone do not establish causes.', 'قارن المبيعات المرصودة وأعداد الفواتير؛ الاتجاهات وحدها لا تثبت الأسباب.'),
    'customers': ('customers', 'Review historical customer segments before planning retention outreach.', 'راجع شرائح العملاء التاريخية قبل التخطيط للاحتفاظ بالعملاء.'),
    'suppliers': ('suppliers', 'Review purchase concentration and documented settlement coverage.', 'راجع تركز المشتريات وتغطية التسويات الموثقة.'),
    'inventory': ('inventory', 'Verify recorded stock risks with physical counts before replenishment.', 'تحقق من مخاطر المخزون المسجلة بالجرد الفعلي قبل إعادة التوريد.'),
    'priorities': ('actions', 'Review high-severity alerts first; a human must approve any correction.', 'راجع التنبيهات عالية الخطورة أولا؛ يجب اعتماد أي تصحيح بشريا.'),
    'quality': ('quality', 'Review data quality denominators and unresolved issues across the full snapshot.', 'راجع مقامات مؤشرات الجودة والمشكلات غير المحلولة على مستوى اللقطة الكاملة.'),
    'categories': ('taxonomy', 'Compare priced category sales and review description-only evidence.', 'قارن مبيعات الفئات وتحقق من البنود المصنفة من الوصف فقط.'),
    'unclassified': ('taxonomy', 'Review the unclassified product queue before approving categories.', 'راجع قائمة المنتجات غير المصنفة قبل اعتماد الفئات.'),
    'rep_attention': ('representatives', 'Review attribution gaps and scheduled work before rating representatives.', 'راجع فجوات الإسناد والمهام قبل تقييم المندوبين.'),
    'assignments': ('representatives', 'Review the branch and workload rationale before approving a customer assignment.', 'راجع الفرع وعبء العمل قبل اعتماد التعيين.'),
    'receivables': ('finance', 'Review outstanding customer documents and confirm recorded allocations before collection.', 'راجع المستندات المفتوحة وتحقق من توزيع المقبوضات قبل التحصيل.'),
    'preprocessing': ('engineering', 'Compare source and Silver completeness for the same applicable fields.', 'قارن اكتمال المصدر والطبقة المنقحة للحقول القابلة للتطبيق ذاتها.'),
    'anomalies': ('engineering', 'Review the severity and evidence for anomaly signals. Confirmation requires review.', 'راجع درجة الخطورة والأدلة لكل إشارة شذوذ قبل التأكيد.'),
    'lineage': ('engineering', 'Use the warehouse row and source position to inspect its transformation audit.', 'استخدم صف المستودع وموضع المصدر لفحص سجل التحويل.'),
    'forecast': ('forecast', 'Review observed-date backtests; forecasts are estimates, not guaranteed sales.', 'راجع الاختبارات الزمنية للتواريخ المرصودة؛ التوقعات تقديرات وليست مبيعات مضمونة.'),
}

def answer(report, intent, language, advanced_content=None):
    page, en, ar = INTENTS[intent]
    index = language == 'ar'
    state = report.state
    available = bool(state.get('source_loaded'))
    if not available:
        content = {}
    elif page in {"engineering", "taxonomy", "representatives"}:
        content = advanced_content(page) if advanced_content else {}
    else:
        content = display_page(report, page)
    focus = {"categories": "category_sales", "unclassified": "unclassified_products", "assignments": "assignment_queue",
             "rep_attention": "rep_performance", "receivables": "invoices", "preprocessing": "table_quality",
             "anomalies": "anomalies", "lineage": "lineage"}.get(intent)
    evidence = next((item for item in content.get("tables", []) if item["key"] == focus), None)
    row_keys = {"categories": ("category_label", "net", "description_only"), "unclassified": ("name", "method"),
                "assignments": ("customer", "representative", "reason"), "rep_attention": ("representative", "invoices", "classification"),
                "receivables": ("number", "billed", "balance"), "preprocessing": ("table", "before_pct", "after_pct"),
                "anomalies": ("category", "severity", "method"), "lineage": ("table", "source", "loaded")}
    data = evidence["rows"] if evidence else []
    if intent == "categories":
        data = [item for item in data if item.get("category") != "unclassified"]
    if intent == "receivables":
        data = [item for item in data if item.get("party_type") == "customer" and item.get("balance") and item["balance"] > 0]
    if intent == "rep_attention":
        data = sorted(data, key=lambda row: (row["representative"] != "Unassigned", -row["due_tasks"]))
    sample = [{key: row.get(key) for key in row_keys.get(intent, ())} for row in data[:5]]
    evidence_columns = [column for column in evidence["columns"] if column["key"] in row_keys.get(intent, ())] if evidence else []
    notes = content.get('notes_ar' if index else 'notes', [])
    return {'method':'offline_deterministic', 'demo_mode': bool(state.get('demo_mode')), 'source_loaded':available,
            'page':page, 'answer': (ar if index else en) if available else ('لا توجد بيانات متاحة.' if index else 'No source data is available.'),
            'scope': {'start':str(report.scope.start or report.retail.first or '') or None,'end':str(report.scope.end or report.retail.last or '') or None,
                      'branch':report.scope.branch, 'customer':report.scope.customer, 'supplier':report.scope.supplier,
                      'product':report.scope.product, 'representative':report.scope.representative,'status':report.scope.status},
            'metrics':[{'label':(item.get('label_ar') or item['label']) if index else item['label'], 'value':item['value'], 'unit':item['unit'], 'evidence':item.get('table')} for item in content.get('kpis',[])[:6]],
            'limitations':notes[:3], 'snapshot':state.get('source_fingerprint'), 'evidence_table':focus,
            'evidence_count':len(data) if evidence else None, 'evidence_rows':sample, 'evidence_columns':evidence_columns}
