"""Bilingual governance and operational reports over the committed warehouse."""

from collections import Counter

from . import operations
from .business import rate
from .invoice_review import queue_rows
from .intelligence import (FEATURES, category_contribution, customer_segments, reference_inventory,
                           supplier_segments)
from .taxonomy import TAXONOMY
from .views import chart, metric, table

PAGES = {"engineering", "profiling", "taxonomy", "representatives", "intelligence", "invoice_review"}
UNITS = {"impact": "EGP", "open_balance": "EGP", "target": "EGP", "reference_value": "EGP", "source_target": "EGP", "average_invoice": "EGP",
         "balance": "EGP", "monetary": "EGP", "net": "EGP", "paid": "EGP", "billed": "EGP", "linked_payments": "EGP",
         "share": "%", "receipt_coverage": "%", "achievement": "%", "repeat_rate": "%", "completion_pct": "%",
         "missing_pct": "%", "assignment_coverage": "%", "cumulative_share": "%", "before_pct": "%", "after_pct": "%", "duration_ms": "ms"}
AR = {
    "impact": "قيمة المعاملة المتأثرة", "affected": "عدد السجلات", "reference": "مرجع الفاتورة",
    "description": "الوصف أو الاسم المسجّل", "party": "الطرف", "decision": "القرار", "evidence": "الدليل",
    "reviewed_at": "وقت الاعتماد", "target_label": "الربط المعتمد", "queue_records": "سجلات تحتاج مراجعة",
    "branch_cases": "فروع تحتاج اعتماد", "product_cases": "بنود تحتاج ربط", "representative_cases": "أسماء تحتاج تحقق",
    "id": "المعرّف", "name": "الاسم", "entity": "الكيان", "collection": "المجموعة", "field": "الحقل",
    "stock_state": "حالة الرصيد", "reference_value": "القيمة المرجعية", "after": "بعد", "before": "قبل",
    "before_pct": "اكتمال المصدر", "after_pct": "اكتمال الطبقة المنقحة", "checked": "الحقول المؤهلة",
    "record_count": "السجلات", "records": "السجلات", "layer": "الطبقة", "coverage": "التغطية",
    "grain": "مستوى التفصيل", "source": "المصدر", "target": "الهدف", "extracted": "المستخرج",
    "loaded": "المحمّل", "rejected": "المرفوض", "applicable": "قابل للتطبيق", "populated": "معبأ",
    "matched": "متطابق", "violations": "المخالفات", "table": "الجدول", "status": "الحالة",
    "started_at": "وقت البدء", "completed_at": "وقت الإكمال", "duration_ms": "المدة", "error": "الخطأ",
    "severity": "الخطورة", "category": "الفئة", "method": "الطريقة", "impact": "الأثر", "action": "الإجراء",
    "record_id": "معرف السجل", "evidence": "الدليل", "review_status": "حالة المراجعة", "source_position": "موضع المصدر",
    "rule_id": "القاعدة", "confidence": "الثقة", "conflicts": "الاختلافات", "score": "درجة التشابه", "alias_id": "معرف الاسم البديل", "canonical_id": "معرف الكيان المرجعي", "candidate_id": "معرف المرشح",
    "left_name": "الاسم الأول", "right_name": "الاسم الثاني", "denominator": "المقام", "inferred_type": "النوع المستنتج",
    "absent": "غائب", "null": "فارغ", "blank": "نص فارغ", "missing_pct": "نسبة المفقود",
    "cardinality": "عدد القيم المميزة", "singletons": "قيم ظهرت مرة واحدة", "numeric_count": "القيم الرقمية",
    "invalid_dates": "التواريخ غير الصالحة", "empty_container": "البنى الفارغة", "min": "الأدنى", "max": "الأعلى",
    "mean": "المتوسط", "median": "الوسيط", "stddev": "الانحراف المعياري", "present": "الموجود",
    "exact_copies": "نسخ مطابقة", "conflicting_ids": "معرفات متعارضة", "privacy_restricted": "محتوى خاص",
    "category_label": "الفئة", "original_name": "الاسم الأصلي", "subcategory_label": "الفئة الفرعية", "sku": "رمز الصنف", "standardized_name": "الاسم الموحّد",
    "product_status": "حالة المنتج", "certainty": "أساس الثقة", "department": "القسم", "unit": "الوحدة",
    "description_only": "من الوصف فقط", "lines": "البنود", "net": "صافي البضائع", "share": "الحصة",
    "customer": "العميل", "supplier": "المورد", "branch": "الفرع", "branch_id": "معرف الفرع",
    "monetary": "قيمة المشتريات", "segment": "الشريحة", "recency": "أيام منذ الشراء", "frequency": "عدد الفواتير",
    "open_balance": "الرصيد المرصود", "receipt_coverage": "تغطية المقبوضات", "preferred_category": "الفئة المفضلة",
    "payment_followup": "متابعة السداد", "recommendation": "التوصية", "explanation": "التفسير",
    "expenditure": "الإنفاق", "linked_payments": "الدفعات المرتبطة", "transactions": "المستندات",
    "settlement_review": "مراجعة التسوية", "category_count": "الفئات المعروفة", "schema_shapes": "أشكال المخطط", "dominant_shape_records": "سجلات الشكل السائد", "product": "المنتج", "quantity": "الكمية",
    "movement_count": "الحركات", "negative_locations": "مواقع برصيد سالب", "zero_locations": "مواقع برصيد صفري", "movement_delta": "صافي الحركات", "movement_residuals": "فروق الرصيد المحتملة",
    "invoice_frequency": "الفواتير المرتبطة", "activity": "النشاط", "cumulative_share": "الحصة التراكمية",
    "representative": "المندوب", "origin": "المنشأ", "territory": "المنطقة", "active": "نشط", "source_target": "قيمة الهدف المصدرية",
    "invoices": "الفواتير", "billed": "المبالغ المفوترة", "paid": "المقبوضات", "balance": "الرصيد",
    "customers_served": "العملاء المخدومون", "repeat_rate": "نسبة العملاء المتكررين", "assigned": "العملاء المعينون",
    "due_tasks": "المهام المجدولة", "completed": "المهام المكتملة", "completion_pct": "نسبة الإنجاز",
    "assignment_coverage": "تغطية العملاء المعيّنين", "classification": "التصنيف", "month": "الشهر",
    "average_invoice": "متوسط الفاتورة", "achievement": "تحقيق الهدف", "workload": "عبء العمل",
    "reason": "السبب", "projected_load": "عبء العمل المتوقع", "priority": "الأولوية", "due": "الاستحقاق", "kind": "النوع", "title": "العنوان",
    "subject": "السجل", "occurred_at": "وقت الإجراء", "feature": "الميزة", "definition": "التعريف",
    "formula": "الصيغة", "type": "النوع", "missing_strategy": "معالجة المفقود", "limitations": "القيود",
    "leakage": "خطر تسرب البيانات", "difference_minor": "الفرق بالقروش", "source_minor": "المصدر بالقروش",
    "silver_minor": "الطبقة المنقحة بالقروش", "source_values": "قيم المصدر", "silver_values": "القيم المنقحة",
    "invalid": "غير صالح", "truly_missing": "مفقود", "unknown": "مجهول", "not_applicable": "لا ينطبق",
    "recovered_from_relationship": "مستعاد من علاقة", "unrecoverable_financial_value": "قيمة مالية غير قابلة للاستعادة",
    "confirmed_errors": "الأخطاء المؤكدة", "duplicate_candidates": "مرشحو التكرار", "anomaly_signals": "مؤشرات الشذوذ",
    "source_records": "سجلات المصدر", "curated_records": "السجلات المنقحة", "quarantine": "السجلات المعزولة",
    "completeness": "اكتمال الحقول المنقحة", "source_completeness": "اكتمال الحقول المصدرية", "classified": "منتجات مصنّفة",
    "unclassified": "منتجات غير مصنّفة", "attributed": "فواتير بمندوب موثق", "unassigned": "فواتير بلا مندوب",
    "active_representatives": "المندوبون النشطون", "assignment_queue": "بحاجة إلى تعيين",
    "repeat_purchase": "نسبة تكرار الشراء", "catalog_coverage": "تغطية التصنيف", "payment_followups": "عملاء بحاجة إلى متابعة السداد",
    "settlement_reviews": "موردون بحاجة إلى مراجعة التسوية", "zero_stock": "أصناف برصيد صفري",
    "metric": "المقياس", "passed": "الاختبارات الناجحة", "percent": "النسبة",
}

NOTES = {
    "invoice_review": (
        ["Cases are sorted by recorded amount within the selected review queue. Each decision requires a source reference."],
        ["الحالات مرتبة حسب قيمة السجلات المتأثرة. اكتب مرجع الفاتورة أو المستند اللي يثبت كل قرار.",
         "اعتماد الفرع أو مندوب البيع يؤثر في التقرير المخصص له. تحديد دور مسجّل الفاتورة يثبت الوصف فقط.",
         "ربط الاسم البديل بالكود يؤثر في تحليل قيمة الصنف. تدخل الكمية في تحليل المخزون بعد تأكيد تطابق الوحدة.",
         "تفصيل البند المجمّع يحتاج كميات وأسعارًا موثقة ومجموعًا مساويًا لقيمة البند المسجّلة."]),
    "engineering": (["Bronze preserves the exact JSON privately. Silver retains approved columns, source positions and transformation history. Gold contains business facts and analytical features.",
                    "Completeness compares the same retained rows and applicable mapped fields. New parent links are represented as recoveries. Accuracy and timeliness need independent evidence.",
                    "Source-to-Silver money checks compare populated fields on retained rows in hundredths. The financial workspace and December-backup verification independently reconcile business measures.",
                    "Anomaly rules and statistical tests create review signals. Only an explicit confirmed-error review records a confirmation."],
                   ["تحفظ الطبقة البرونزية ملف المصدر محليًا. وتربط الطبقة الفضية الحقول المعتمدة بمواضع المصدر وسجل التحويل. وتعرض الطبقة الذهبية الحقائق والميزات.",
                    "يقارن الاكتمال الصفوف ذاتها والحقول القابلة للتطبيق. وتحتاج الدقة وحداثة البيانات إلى أدلة مستقلة.",
                    "تقارن اختبارات الأموال قيم الحقول بالقرش. وتعرض التقارير المالية تحققًا مستقلًا من مقاييس الأعمال.",
                    "تحتاج كل إشارة شذوذ إلى مراجعة بشرية لتأكيد الخطأ."]),
    "profiling": (["Nested fields use their immediate object grain. Empty lists and objects contribute to missingness. Open a field for distribution statistics, frequency ranks and types.",
                   "Sensitive values are suppressed. Categorical labels are available only for recognized code fields. Numeric distributions exclude identifiers and restricted values."],
                  ["تستخدم الحقول المتداخلة مقام الكائن المباشر. تؤخذ الحاويات الفارغة في الاعتبار. افتح الحقل للاطلاع على التوزيع والتكرار والأنواع.",
                   "تحجب القيم الخاصة. تعرض أسماء الفئات لحقول الرموز المعروفة فقط."]),
    "taxonomy": (["Source category keys take precedence. Catalog terms create provisional labels, with ambiguous records reserved for review.",
                  "Manual invoice descriptions can contribute to rule-based category sales. This is separate from catalog SKU attribution. Amount-only invoices and lines without supported amounts are excluded.",
                  "Record-level approvals apply to this source fingerprint. Product family, brand, unit or variant stay blank when unsupported."],
                 ["تعطى الأولوية لمفاتيح الفئات المصدرية. تقترح الكلمات المفتاحية فئات مبدئية وتُحال الحالات الملتبسة للمراجعة.",
                  "قد تدخل أوصاف البنود اليدوية في مبيعات الفئات وفق قواعد التصنيف. لا تثبت هذه الأوصاف علاقة بالصنف.",
                  "ترتبط القرارات ببصمة المصدر الحالية. تُترك خصائص المنتج غير المدعومة فارغة."]),
    "representatives": (["Only historical invoice keys that match a source representative contribute to historical performance. Prospective assignments and edits are operational records.",
                        "Branch matches outrank workload in assignment suggestions. A manager approves each change, and activity tasks require a current customer assignment.",
                        "Performance requires attributed records. Target achievement uses a fully observed month and a prospectively entered monthly target. Source target values are shown without assumptions about their period."],
                       ["تستند نتائج الأداء التاريخية إلى الفواتير المرتبطة بمعرف مندوب في المصدر. تعود التعيينات والتعديلات الجديدة إلى السجلات التشغيلية.",
                        "يقدم الفرع المتطابق على عبء العمل. يعتمد المدير التعيين قبل جدولة المهمة.",
                        "يتطلب تحقيق الهدف شهرًا مرصودًا بالكامل وفواتير موثقة وهدفًا شهريًا مدخلًا. تعرض أهداف المصدر دون افتراض الفترة."]),
    "intelligence": (["Segments describe observed history as of the selected end date. Payment follow-up is a document flag. Category preferences use priced lines.",
                      "Supplier shares use eligible priced purchase expenditure. Recorded allocation coverage and settlement review are shown separately.",
                      "Inventory ABC uses positive stock reference value where supported. XYZ, sales velocity and replenishment require linked demand or better time-series coverage.",
                      "Customer clustering is deferred because short, sparse customer histories make stability and usefulness uncertain."],
                     ["تصف الشرائح التاريخ المرصود حتى تاريخ النهاية. تعتمد متابعة السداد على المستندات.",
                      "تعتمد حصة المورد على المشتريات المؤهلة ذات القيمة المسجلة. تعرض الدفعات ومراجعة التسويات بشكل مستقل.",
                      "يستخدم تصنيف المخزون القيمة المرجعية الموجبة عند توفرها. تتطلب المقاييس الأخرى ربط الطلب أو تغطية زمنية أفضل.",
                      "اقتصر تقسيم العملاء على القواعد بسبب قصر تاريخ الشراء وتباعد المشاهدات."]),
}


def grid(key, en, ar, rows, fields, *, private=False, subtitle=None):
    columns = [{"key": name, "label": name.replace("_", " ").capitalize(), "label_ar": AR.get(name), "unit": UNITS.get(name)}
               for name in fields.split()]
    result = table(key, en, rows, columns, title_ar=ar, subtitle=subtitle)
    result["exportable"] = not private
    return result


def kpi(key, value, unit, description, evidence):
    result = metric(key, value, unit, description, evidence)
    result["label_ar"] = AR.get(key)
    return result


def safe_queue(gold, report):
    results = [dict(row) for row in gold.get("anomalies", [])]
    for alert in report.all_alerts:
        if alert["method"] not in {"Isolation Forest", "Median absolute deviation", "Deterministic rule"}:
            continue
        results.append({**alert, "category": alert["rule"], "disposition": "rule_signal" if alert["method"] == "Deterministic rule" else "statistical_signal",
                        "review_status": "open"})
    return results


def engineering(report, snapshot, state, queue):
    profile, comparison, gold = (snapshot[key] for key in ("profile", "comparison", "gold"))
    audit = report.warehouse_audit()
    totals = comparison["totals"]
    findings = operations.reviewed_rows(queue, "anomalies", state["decisions"])
    candidates = operations.reviewed_rows(gold["entity_candidates"], "entity_candidates", state["decisions"])
    reconciliation = [{"table": name, **row} for name, row in audit["reconciliation"].items()]
    coverage = [{"layer": "Bronze", "records": sum(row["records"] for row in profile.values()), "coverage": "Private exact JSON and file hashes"},
                {"layer": "Silver", "records": audit["curated_records"], "coverage": "Governed business tables and field lineage"},
                {"layer": "Gold", "records": sum(len(value) for value in gold.values() if isinstance(value, list)), "coverage": "Persisted analytical rows plus warehouse facts and dimensions"}]
    layers = [{"label": row["layer"], "records": row["records"]} for row in coverage]
    completeness = [{"label": "Bronze / المصدر", "percent": rate(totals["before"], totals["checked"])},
                    {"label": "Silver / المنقحة", "percent": rate(totals["after"], totals["checked"])}]
    quality = [{"metric": name, **counts} for name, counts in audit["quality_metrics"].items()]
    grouped = {}
    for field in comparison["fields"]:
        row = grouped.setdefault(field["table"], Counter())
        row.update({name: field[name] for name in ("before", "after", "checked")})
    table_scores = [{"table": key, **counts, "before_pct": rate(counts["before"], counts["checked"]),
                     "after_pct": rate(counts["after"], counts["checked"])} for key, counts in grouped.items()]
    severity = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    findings.sort(key=lambda row: (severity.get(row["severity"], 4), row["id"]))
    columns = "feature definition source formula type missing_strategy limitations leakage"
    features = [dict(zip(columns.split(), row)) for row in FEATURES]
    return {
        "kpis": [kpi("source_records", audit["total_records"], None, "Original top-level records", "layers"),
                 kpi("curated_records", audit["curated_records"], None, "Includes extracted child tables", "lineage"),
                 kpi("completeness", completeness[-1]["percent"], "%", "Matched field denominator", "table_quality"),
                 kpi("duplicate_candidates", len(candidates), None, "Names or business identifiers; a review signal", "entity_candidates"),
                 kpi("anomaly_signals", len(findings), None, "Multiple methods can flag the same source record", "anomalies"),
                 kpi("confirmed_errors", sum(row["review_status"] == "confirmed_error" for row in findings), None, "Human-confirmed reviews", "anomalies")],
        "charts": [chart("layer_counts", "Warehouse layers", layers, y="records", unit=None, evidence="layers", title_ar="طبقات المستودع"),
                   chart("completeness", "Comparable field completeness", completeness, y="percent", unit="%", evidence="table_quality", title_ar="اكتمال الحقول القابل للمقارنة")],
        "tables": [grid("layers", "Warehouse layers", "طبقات المستودع", coverage, "layer records coverage"),
                   grid("table_quality", "Completeness by business table", "الاكتمال حسب جدول الأعمال", table_scores, "table checked before_pct after_pct"),
                   grid("quality_checks", "Validation scorecard", "بطاقة التحقق", quality, "metric passed checked percent"),
                   grid("lineage", "Source to Silver row reconciliation", "تسوية الصفوف من المصدر إلى الطبقة المنقحة", reconciliation, "table source grain extracted loaded rejected"),
                   grid("relationships", "Relationship coverage", "تغطية العلاقات", comparison["relationships"], "table field target applicable populated matched violations"),
                   grid("financial_mapping", "Source monetary fields to Silver", "تسوية الحقول المالية", comparison.get("financial", []), "table field source_values silver_values source_minor silver_minor difference_minor"),
                   grid("anomalies", "Anomaly review", "مراجعة الحالات الشاذة", findings, "entity record_id category severity method evidence impact action review_status", private=True),
                   grid("entity_candidates", "Possible duplicate entities", "الكيانات المحتمل تكرارها", candidates, "entity left_name right_name score evidence conflicts confidence recommendation review_status", private=True),
                   grid("approved_aliases", "Approved entity aliases", "الأسماء البديلة المعتمدة", state["aliases"], "entity alias_id canonical_id candidate_id", private=True),
                   grid("quarantine", "Quarantine", "السجلات المعزولة", snapshot.get("quarantine", []), "entity source_position record_id rule_id", private=True),
                   grid("runs", "ETL execution history", "سجل تشغيل معالجة البيانات", report.state["runs"], "status started_at completed_at duration_ms error"),
                   grid("features", "Feature definitions", "تعريفات الميزات", features, columns)],
    }


def profiling(snapshot):
    entries = snapshot["profile"]
    collection_rows = [{"id": name, "collection": name, **{k: v for k, v in info.items() if k != "fields"}} for name, info in entries.items()]
    rows = [{"id": f"{name}:{field['field']}", "collection": name, **field, **(field["statistics"] or {})}
            for name, info in entries.items() for field in info["fields"]]
    heatmap = [{"collection": item["collection"], "field": item["field"], "percent": item["missing_pct"]} for item in rows]
    entities = [{**row, "before_pct": rate(row["before"], row["checked"]), "after_pct": rate(row["after"], row["checked"])}
                for row in snapshot["comparison"].get("entities", [])]
    fields = [{**row, **row["reasons"], "before_pct": rate(row["before"], row["checked"]), "after_pct": rate(row["after"], row["checked"])}
              for row in snapshot["comparison"]["fields"]]
    return {"kpis": [], "charts": [], "heatmap": heatmap,
            "tables": [grid("collections", "Source collections", "مجموعات المصدر", collection_rows, "collection records schema_shapes dominant_shape_records exact_copies conflicting_ids"),
                       grid("field_profiles", "Source field profiles", "ملفات تعريف حقول المصدر", rows,
                            "collection field inferred_type denominator present absent null blank empty_container missing_pct cardinality singletons invalid_dates numeric_count min max mean median stddev"),
                       grid("field_completeness", "Comparable mapped fields and missing-value reasons", "مقارنة الحقول وأسباب القيم المفقودة", fields,
                            "table field checked before_pct after_pct truly_missing invalid unknown not_applicable recovered_from_relationship unrecoverable_financial_value"),
                       grid("entity_completeness", "Required field completeness by business entity", "اكتمال الحقول المطلوبة حسب الكيان", entities,
                            "table id source_position checked before_pct after_pct", private=True)]}


def taxonomy(report, rows):
    category = category_contribution(report.sales, rows)
    for item in category:
        item["label"] = item["category_label"]
        item["label_ar"] = item["category_ar"]
    classified = sum(bool(row["category"]) for row in rows)
    selected = [row for row in rows if not report.scope.product or row["id"] == report.scope.product]
    taxonomy_rows = [{**row, "category_label": row.get("category_label") or row["source_category"],
                      "department": "Haberdashery & crafts" if row["category"] in TAXONOMY else None} for row in selected]
    codes = "original_name name standardized_name department category_label subcategory_label sku unit product_status method certainty evidence review_status"
    return {"kpis": [kpi("classified", classified, None, "Provisional and approved categories", "catalog_taxonomy"),
                     kpi("unclassified", len(rows) - classified, None, "Ambiguous or unsupported terms", "unclassified_products"),
                     kpi("catalog_coverage", rate(classified, len(rows)), "%", "Classified catalog products / all catalog products", "catalog_taxonomy")],
            "charts": [chart("category_sales", "Observed category sales", category, y="net", evidence="category_sales", title_ar="مبيعات الفئات المرصودة")],
            "taxonomy_options": [{"id": key, "name": en, "ar": ar, "children": [{"id": sub, "name": data[0], "ar": data[1]} for sub, data in children.items()]} for key, (en, ar, children) in TAXONOMY.items()],
            "tables": [grid("category_sales", "Sales by category and evidence", "المبيعات حسب الفئة ومصدر الدليل", category, "category_label lines description_only net share"),
                       grid("unclassified_products", "Unclassified products", "المنتجات غير المصنفة", [row for row in taxonomy_rows if not row["category"]], codes),
                       grid("catalog_taxonomy", "Product taxonomy review", "مراجعة تصنيف المنتجات", taxonomy_rows, codes)]}


def representatives(report, state, segments):
    retail = report.retail
    reps, trend, branches = operations.representative_performance(retail, report.sales, state, report.scope)
    profiles = list(state["representatives"].values())
    suggestions = operations.assignment_suggestions(retail, state, segments)
    assignments = [{"id": key, "customer": retail.display(retail.customers, key, key), "representative_id": row["representative_id"],
                    "representative": state["representatives"].get(row["representative_id"], {}).get("name"), **row}
                   for key, row in state["assignments"].items()]
    tasks = [{**row, "customer": retail.display(retail.customers, row["customer_id"], row["customer_id"]),
              "representative": state["representatives"].get(row["representative_id"], {}).get("name"),
              "status": "completed" if row["completed_at"] else "open"}
             for row in state["tasks"] if report.scope.contains(row["due"])]
    attributions = sum(row["representative_id"] in retail.representatives for row in report.sales)
    return {"kpis": [kpi("active_representatives", sum(row["active"] for row in profiles), None, "Active operational profiles", "profiles"),
                     kpi("attributed", attributions, None, "Eligible invoices with verified source-key links", "rep_performance"),
                     kpi("unassigned", len(report.sales) - attributions, None, "Eligible historical invoices with unverified attribution", "rep_performance"),
                     kpi("assignment_queue", len(suggestions), None, "Current customer assignments requiring approval or reassignment", "assignment_queue")],
            "charts": [chart("rep_invoices", "Historical invoice attribution", [
                {"label": "Attributed / موثقة", "count": attributions}, {"label": "Unassigned / غير منسوبة", "count": len(report.sales) - attributions}],
                y="count", unit=None, evidence="rep_performance", title_ar="إسناد الفواتير التاريخية")],
            "choices": {"representatives": [{"id": row["id"], "name": row["name"], "active": row["active"]} for row in profiles],
                        "branches": [{"id": key, "name": row["name"]} for key, row in retail.branches.items()],
                        "assignments": [{"customer_id": row["customer_id"], "representative_id": row["representative_id"],
                                         "name": row["customer"]} for row in assignments if row["customer_id"] in retail.customers]},
            "tables": [grid("assignment_queue", "Customer assignment recommendations", "توصيات تعيين العملاء", suggestions,
                            "customer representative reason priority workload projected_load segment open_balance", private=True),
                       grid("profiles", "Representative profiles", "ملفات المندوبين", profiles, "name branch_id territory active origin source_target", private=True),
                       grid("rep_performance", "Representative performance", "أداء المندوبين", reps,
                            "representative origin classification invoices billed paid balance receipt_coverage customers_served average_invoice repeat_rate assigned assignment_coverage due_tasks completed completion_pct"),
                       grid("rep_branches", "Verified invoice branches", "فروع الفواتير الموثقة", branches, "representative branch invoices billed paid balance"),
                       grid("rep_trends", "Monthly performance and targets", "الأداء والأهداف الشهرية", trend,
                            "month representative invoices billed paid balance target achievement classification", private=True),
                       grid("assignments", "Approved customer assignments", "تعيينات العملاء المعتمدة", assignments, "customer representative approved_at", private=True),
                       grid("tasks", "Follow-up and collection schedule", "جدول المتابعة والتحصيل", tasks, "due representative customer kind title status completed_at", private=True),
                       grid("operations_log", "Operations history", "سجل العمليات", state["events"], "occurred_at action subject", private=True)]}


def intelligence(report, classifications):
    retail, scope = report.retail, report.scope
    clients = customer_segments(retail, report.sales, classifications, report.reference)
    clients = [row for row in clients if (not scope.customer or row["id"] == scope.customer) and
               (not scope.branch or row["branch_id"] == scope.branch or row["frequency"]) and
               (not scope.representative or row["frequency"])]
    vendors = supplier_segments(retail, report.purchases, classifications)
    vendors = [row for row in vendors if not scope.supplier or row["id"] == scope.supplier]
    stock = reference_inventory(retail, report.sales, scope)
    denominator = sum(row["frequency"] > 0 for row in clients)
    repeat = rate(sum(row.get("repeat", False) for row in clients), denominator)
    groups = [{"label": segment, "count": count} for segment, count in Counter(row["segment"] for row in clients).most_common()]
    return {"kpis": [kpi("repeat_purchase", repeat, "%", "Customers with at least two eligible invoices / supported customers", "gold_customers"),
                     kpi("payment_followups", sum(row["payment_followup"] for row in clients), None, "Overdue recorded document evidence", "gold_customers"),
                     kpi("settlement_reviews", sum(row["settlement_review"] for row in vendors), None, "Coverage gaps in supplier settlements", "gold_suppliers"),
                     kpi("zero_stock", sum(row["stock_state"] == "zero" for row in stock), None, "Zero observed stock in scope", "gold_inventory")],
            "charts": [chart("rfm", "Customer segment distribution", groups, x="label", y="count", unit=None, evidence="gold_customers", title_ar="توزيع شرائح العملاء"),
                       chart("pareto", "Stock reference value Pareto", [{"label": row["product"], "share": row["cumulative_share"]} for row in stock if row["abc"]][:15],
                             y="share", kind="line", unit="%", evidence="gold_inventory", title_ar="باريتو للقيمة المرجعية للمخزون")],
            "tables": [grid("gold_customers", "Customer intelligence", "ذكاء العملاء", clients,
                            "customer segment recency frequency monetary receipt_coverage open_balance payment_followup preferred_category explanation recommendation"),
                       grid("gold_suppliers", "Supplier intelligence", "ذكاء الموردين", vendors,
                            "supplier segment transactions expenditure share linked_payments open_balance settlement_review category_count explanation recommendation"),
                       grid("gold_inventory", "Inventory and ABC analysis", "المخزون وتحليل ABC", stock,
                            "product stock_state quantity zero_locations negative_locations movement_count movement_delta movement_residuals invoice_frequency activity reference_value abc xyz cumulative_share")]}


def invoice_reconciliation(report, state):
    retail = report.retail
    links = state["invoice_links"]
    pending = queue_rows(retail)
    events = []
    dimensions = {"branch": retail.branches, "representative": retail.representatives, "product_alias": retail.products}
    for (kind, subject), link in links.items():
        if link["decision"] == "clear":
            continue
        target = link.get("target_id")
        target_label = (retail.display(dimensions[kind], target) if target else
                        "مسجّل الفاتورة" if link["decision"] == "entry_operator" else "تفصيل معتمد")
        invoice = retail.invoices.get(subject, {})
        events.append({"id": subject, "kind": kind, "reference": invoice.get("invoice_number") or subject,
                       "target_label": target_label, "decision": link["decision"], "reviewed_at": link["reviewed_at"],
                       "revision": link["revision"], "evidence": link["evidence"]})
    cases = []
    for (kind, subject), row in pending.items():
        if (kind, subject) not in links or links[(kind, subject)]["decision"] == "clear":
            cases.append({**row, "revision": links.get((kind, subject), {}).get("revision")})
    cases.sort(key=lambda row: (-row["impact"], row["kind"], row["reference"]))
    events.sort(key=lambda row: row["reviewed_at"], reverse=True)
    choices = {
        "branches": [{"id": key, "name": retail.display(retail.branches, key)} for key in sorted(retail.branches)],
        "representatives": [{"id": key, "name": retail.display(retail.representatives, key)} for key in sorted(retail.representatives)],
        "products": [{"id": key, "name": retail.display(retail.products, key), "code": row.get("sku")}
                     for key, row in sorted(retail.products.items(), key=lambda pair: pair[1].get("name") or "")],
    }
    counts = Counter(row["kind"] for row in cases)
    return {"kpis": [
                kpi("queue_records", len(cases), "count", None, "invoice_review_queue"),
                kpi("branch_cases", counts["branch"], "count", None, "invoice_review_queue"),
                kpi("representative_cases", counts["representative"], "count", None, "invoice_review_queue"),
                kpi("product_cases", counts["product_alias"] + counts["split_line"], "count", None, "invoice_review_queue")],
            "charts": [], "review_choices": choices,
            "tables": [grid("invoice_review_queue", "Items pending review", "سجلات تنتظر المراجعة", cases,
                            "kind reference description party impact affected source"),
                       grid("invoice_review_approved", "Approved links", "الربط المعتمد", events,
                            "kind reference decision target_label evidence reviewed_at", private=True)]}


def page_data(page, report, snapshot, state, queue=None):
    if not snapshot:
        return {"kpis": [], "charts": [], "tables": [], "notes": ["Run ETL from the original source to activate governed workspaces."],
                "notes_ar": ["شغّل معالجة البيانات من المصدر الأصلي لتفعيل مساحات العمل."]}
    if page == "invoice_review":
        result = invoice_reconciliation(report, state)
    elif page == "engineering":
        result = engineering(report, snapshot, state, queue if queue is not None else safe_queue(snapshot["gold"], report))
    elif page == "profiling":
        result = profiling(snapshot)
    else:
        gold = snapshot["gold"]
        classified = operations.reviewed_rows(gold["taxonomy"], "taxonomy", state["decisions"])
        if page == "taxonomy":
            result = taxonomy(report, classified)
        elif page == "representatives":
            result = representatives(report, state, gold["customer_segments"])
        else:
            result = intelligence(report, classified)
    en, ar = NOTES[page]
    return {**result, "notes": en, "notes_ar": ar, "snapshot": report.state["source_fingerprint"]}
