import { arabicText } from './arabic.js?v=20261218-ids';

export const studioPages = [
  ['universe','globe','Business universe','عالم التجارة'],
  ['timeline','clock','Time machine','رحلة الزمن'],
  ['dna','basket','Product DNA','بصمة الصنف'],
  ['leakage','finance','Profit investigation','مسارات الربح'],
  ['radar','trend','Opportunity radar','رادار الفرص'],
  ['twin','filter','Digital twin','محاكي التجارة'],
  ['memory','reports','Decision memory','ذاكرة القرارات'],
  ['landscape','inventory','Inventory landscape','خريطة المخزون'],
  ['affinity','lines','Basket connections','علاقات السلة'],
  ['predict','forecast','Prediction studio','مختبر التنبؤ'],
  ['experiments','bolt','Experiments','معمل التجارب'],
].map(([key, icon, en, ar]) => ({ key, icon, name:[en, ar], group:'studio', description:['',''] }));

export const pages = [
  ...studioPages,
  { key: 'home', icon: 'dashboard', group: 'overview', name: ['Business briefing', 'الرئيسية'], description: ['', ''] },
  { key: 'store', icon: 'inventory', group: 'overview', name: ['Your store', 'خريطة المتجر'], description: ['Explore real departments and recorded inventory.', 'تصفّح الفئات الفعلية وحالة أرصدتها المسجّلة.'] },
  { key: 'catalog', icon: 'basket', group: 'overview', name: ['Product intelligence', 'كتالوج الأصناف'], description: ['Explore catalog items, recorded sales and stock.', 'تصفّح الأصناف ومبيعاتها المرتبطة وأرصدتها.'] },
  { key: 'decisions', icon: 'actions', group: 'planning', name: ['Decision center', 'مركز القرارات'], description: ['Review decisions with evidence and track their progress.', 'راجع القرارات المقترحة بالأدلة وتابع حالتها.'] },
  { key: 'assistant', icon: 'quality', group: 'planning', name: ['Business assistant', 'مساعد التجارة'], description: ['Ask about sales, purchasing and inventory in your own words.', 'اسأل بطريقتك عن المبيعات والشراء والمخزون.'] },
  { key: 'invoice_review', icon: 'quality', group: 'governance', name: ['Invoice linking review', 'مراجعة ربط الفواتير'], description: ['راجع الأدلة واعتمد الفروع والمندوبين والأصناف حسب قيمة الفواتير المتأثرة.', 'راجع الأدلة واعتمد الفروع والمندوبين والأصناف حسب قيمة الفواتير المتأثرة.'] },
  { key: 'executive', icon: 'dashboard', group: 'overview', name: ['Executive Command Center', 'مركز القيادة التنفيذي'], description: ['Review business performance and the underlying retail records.', 'راجع أداء الأعمال وسجلات التجزئة الداعمة.'] },
  { key: 'sales', icon: 'sales', group: 'overview', name: ['Sales Intelligence', 'ذكاء المبيعات'], description: ['Explore invoice revenue, sales trends and product performance.', 'استكشف إيرادات الفواتير واتجاهات المبيعات وأداء المنتجات.'] },
  { key: 'finance', icon: 'finance', group: 'overview', name: ['Financial Intelligence', 'الذكاء المالي'], description: ['Review recognized sales, cash receipts, balances and reconciliations.', 'راجع المبيعات المعترف بها والمقبوضات والأرصدة والتسويات.'] },
  { key: 'customers', icon: 'customers', group: 'overview', name: ['Customer Intelligence', 'ذكاء العملاء'], description: ['Understand customer activity, purchasing behavior and retention priorities.', 'افهم نشاط العملاء وسلوك الشراء وأولويات الاحتفاظ بهم.'] },
  { key: 'suppliers', icon: 'suppliers', group: 'overview', name: ['Supplier Intelligence', 'ذكاء الموردين'], description: ['Compare purchase activity and sourcing exposure by supplier.', 'قارن نشاط الشراء ومخاطر الاعتماد على الموردين.'] },
  { key: 'inventory', icon: 'inventory', group: 'overview', name: ['Inventory Intelligence', 'ذكاء المخزون'], description: ['Review stock levels, sales velocity and replenishment priorities.', 'راجع مستويات المخزون وسرعة البيع وأولويات إعادة الطلب.'] },
  { key: 'forecast', icon: 'forecast', group: 'planning', name: ['Forecasting & Demand', 'التنبؤ وتخطيط الطلب'], description: ['Use chronological backtests to assess demand estimates and planning assumptions.', 'قيّم تقديرات الطلب وافتراضات التخطيط باستخدام اختبارات تاريخية مرتبة زمنيًا.'] },
  { key: 'actions', icon: 'actions', group: 'planning', name: ['AI Action Center', 'مركز الإجراءات الذكي'], description: ['Review, assign and resolve evidence-based business recommendations.', 'راجع التوصيات المدعومة بالأدلة وعيّنها وعالجها.'] },
  { key: 'quality', icon: 'quality', group: 'governance', name: ['Data Quality Center', 'مركز جودة البيانات'], description: ['Inspect source coverage, validation rules and proposed corrections.', 'افحص تغطية المصدر وقواعد التحقق والتصحيحات المقترحة.'] },
  { key: 'etl', icon: 'etl', group: 'governance', name: ['ETL Control Center', 'مركز عمليات البيانات'], description: ['Monitor the extraction, validation and warehouse refresh pipeline.', 'راقب مسار استخراج البيانات والتحقق منها وتحديث المستودع.'] },
  { key: 'warehouse', icon: 'warehouse', group: 'governance', name: ['Warehouse Explorer', 'مستكشف المستودع'], description: ['Explore analytical tables, fact grains, data lineage and source relationships.', 'استكشف الجداول التحليلية ومستويات التفصيل ومصادر البيانات والعلاقات.'] },
  { key: 'intelligence', icon: 'dashboard', group: 'planning', name: ['Retail Segments & Stock', 'شرائح التجزئة والمخزون'], description: ['Review customer segments, supplier concentration and supported stock measures.', 'راجع شرائح العملاء وتركز الموردين ومقاييس المخزون المدعومة.'] },
  { key: 'representatives', icon: 'customers', group: 'planning', name: ['Sales Representatives', 'مندوبو المبيعات'], description: ['Manage customer assignments, targets, collection tasks and verified performance.', 'أدر تعيين العملاء والأهداف ومهام التحصيل والأداء الموثق.'] },
  { key: 'engineering', icon: 'etl', group: 'governance', name: ['Data Engineering Command Center', 'مركز قيادة هندسة البيانات'], description: ['Follow records through Bronze, Silver and Gold. Review anomalies, lineage and reconciliation.', 'تتبّع السجلات عبر طبقات المستودع وراجع الشذوذ والنسب والتسوية.'] },
  { key: 'profiling', icon: 'quality', group: 'governance', name: ['Source Profiling', 'تحليل المصدر'], description: ['Explore missing values, nested fields, distributions and schema consistency.', 'استكشف القيم المفقودة والحقول المتداخلة والتوزيعات واتساق المخطط.'] },
  { key: 'taxonomy', icon: 'lines', group: 'governance', name: ['Product Taxonomy', 'تصنيف المنتجات'], description: ['Approve or correct catalog categories and review the supporting evidence.', 'اعتمد فئات المنتجات أو صحّحها وراجع الأدلة الداعمة.'] },
  { key: 'reports', icon: 'reports', group: 'governance', name: ['Reports & Exports', 'التقارير والتصدير'], description: ['Export filtered analytics and print an executive report.', 'صدّر التحليلات المصفاة واطبع التقرير التنفيذي.'] },
];

const words = {
  invoice_branch: ['Recorded on invoice', 'مسجّل بالفاتورة'],
  other_invoices_branch: ['Suggested from the same party’s invoices', 'مرجّح من فواتير لنفس الطرف'],
  customer_default_branch: ['Suggested from customer profile', 'مقترح من ملف العميل'],
  conflicting_party_branches: ['Multiple branches in the party’s history', 'أكثر من فرع لنفس الطرف'],
  missing_branch: ['Branch absent from source', 'الفرع غائب من المصدر'],
  invoice_rep_id: ['Verified representative ID', 'معرّف موثّق'],
  exact_rep_name: ['Exact match to representative register', 'اسم مطابق لسجل المندوبين'],
  recorded_rep_label: ['Invoice label unmatched to register', 'اسم بالفاتورة غير مطابق للسجل'],
  missing_rep: ['Representative absent from source', 'المندوب غائب من المصدر'],
  leading_product_term: ['Leading product term', 'نوع الصنف قبل الخامة أو الزينة'],
  invoice_description: ['Invoice line description', 'من وصف البند'],
  mixed_description: ['Mixed-category description', 'بند مختلط'],
  total_only_description: ['Total without an item description', 'إجمالي بلا وصف صنفي'],
  overview: ['Business intelligence', 'ذكاء الأعمال'], planning: ['Planning & decisions', 'التخطيط والقرارات'], governance: ['Data & governance', 'البيانات والضبط'],
  work: ['Workspace', 'مساحة العمل'], trade: ['Trade operations', 'عمليات التجارة'],
  workspace: ['Retail intelligence workspace', 'مساحة عمل ذكاء التجزئة'], navigation: ['Main navigation', 'التنقل الرئيسي'], menu: ['Toggle navigation', 'فتح أو إغلاق التنقل'], skip: ['Skip to content', 'تخطي إلى المحتوى'],
  connected: ['Warehouse ready', 'المستودع جاهز'], unconnected: ['Source required', 'المصدر مطلوب'], connecting: ['Connecting', 'جارٍ الاتصال'], unavailable: ['Service unavailable', 'الخدمة غير متاحة'],
  subtitle: ['From Raw Data to Intelligent Retail Decisions', 'من البيانات الخام إلى قرارات تجزئة ذكية'], companyServices: ['Data and AI Solutions', 'حلول البيانات والذكاء الاصطناعي'],
  source: ['Source coverage', 'تغطية المصدر'], sourceLabel: ['Fictionalized backup', 'نسخة احتياطية بأسماء افتراضية'], sourceFoot: ['Supplied retail backup with realistic fictional names.', 'نسخة التجزئة المرفقة بأسماء افتراضية واقعية.'],
  refresh: ['Last successful refresh', 'آخر تحديث ناجح'], noRefresh: ['No completed refresh', 'لا يوجد تحديث مكتمل'], noDates: ['No observations available', 'لا توجد مشاهدات متاحة'],
  filters: ['Filters', 'عوامل التصفية'], more: ['More filters', 'مزيد من عوامل التصفية'], fewer: ['Fewer filters', 'عوامل تصفية أقل'], clear: ['Clear filters', 'مسح عوامل التصفية'], from: ['Start date', 'تاريخ البداية'], to: ['End date', 'تاريخ النهاية'],
  branch: ['Branch', 'الفرع'], allBranches: ['All branches', 'جميع الفروع'], customer: ['Customer', 'العميل'], product: ['Product', 'المنتج'], supplier: ['Supplier', 'المورد'], representative: ['Sales representative', 'مندوب المبيعات'], status: ['Invoice status', 'حالة الفاتورة'], all: ['All', 'الكل'],
  category: ['Category', 'الفئة'],
  scope: ['Analysis scope', 'نطاق التحليل'], rangeError: ['Choose an end date on or after the start date.', 'اختر تاريخ نهاية يوافق تاريخ البداية أو يليه.'],
  print: ['Print report', 'طباعة التقرير'], export: ['Export CSV', 'تصدير CSV'], openExecutive: ['Open executive report', 'فتح التقرير التنفيذي'], printReady: ['Executive report is ready to print.', 'التقرير التنفيذي جاهز للطباعة.'],
  loading: ['Loading analytics…', 'جارٍ تحميل التحليلات…'], noRows: ['No records match this selection.', 'لا توجد سجلات تطابق هذا الاختيار.'], noChart: ['No observations for this chart.', 'لا توجد مشاهدات لهذا المخطط.'], everyRecord: ['All records', 'جميع السجلات'],
  blocked: ['A source backup is needed', 'يلزم توفير نسخة احتياطية للمصدر'], blockedText: ['Place the authorized backup in the project data location, then run ETL from the control center.', 'ضع النسخة المصرح بها في موقع بيانات المشروع، ثم شغّل مسار البيانات من مركز التحكم.'],
  error: ['Analytics could not be loaded', 'تعذّر تحميل التحليلات'], errorText: ['Check the local service and try again.', 'تحقق من الخدمة المحلية وحاول مرة أخرى.'], retry: ['Try again', 'حاول مرة أخرى'],
  search: ['Search records', 'بحث في السجلات'], previous: ['Previous page', 'الصفحة السابقة'], next: ['Next page', 'الصفحة التالية'], records: ['records', 'سجل'], rowDetail: ['Record details', 'تفاصيل السجل'], inspect: ['Inspect record', 'فحص السجل'], noDetail: ['No additional evidence is available for this selection.', 'لا توجد أدلة إضافية لهذا الاختيار.'],
  close: ['Close', 'إغلاق'], evidence: ['Supporting evidence', 'الأدلة الداعمة'], fullTable: ['View supporting records', 'عرض السجلات الداعمة'], metric: ['Metric', 'المؤشر'], value: ['Value', 'القيمة'], definitions: ['Scope & definitions', 'النطاق والتعريفات'],
  etlRun: ['Run ETL', 'تشغيل مسار البيانات'], etlRunning: ['Running the pipeline…', 'جارٍ تشغيل مسار البيانات…'], etlSuccess: ['Pipeline execution finished. Review the run history.', 'انتهى تنفيذ المسار. راجع سجل التشغيل.'],
  raw: ['Raw source', 'المصدر الخام'], staging: ['Staging', 'التجهيز'], validation: ['Validation', 'التحقق'], model: ['Transformation', 'التحويل'], warehouse: ['Warehouse', 'المستودع'], analytics: ['Analytics', 'التحليلات'],
  pipeline: ['Data pipeline', 'مسار البيانات'], forecastHorizon: ['Forecast horizon', 'أفق التنبؤ'], supplierLead: ['Supplier lead-time assumption', 'افتراض مهلة المورد'], days: ['days', 'يومًا'],
  assign: ['Owner', 'المسؤول'], review: ['Review status', 'حالة المراجعة'], reviewNote: ['Review note', 'ملاحظة المراجعة'], saveReview: ['Save review', 'حفظ المراجعة'], reviewSaved: ['Review saved.', 'حُفظت المراجعة.'], open: ['Open', 'مفتوح'], acknowledged: ['Acknowledged', 'تم الإقرار'], resolved: ['Resolved', 'تم الحل'],
  apply: ['Apply safe correction', 'تطبيق التصحيح الآمن'], correctionSaved: ['Correction request completed.', 'اكتمل طلب التصحيح.'], correctionText: ['The original backup remains intact. The correction applies to curated data.', 'تبقى النسخة الأصلية سليمة. يطبّق التصحيح على البيانات المنقحة.'],
  errorAction: ['The operation could not be completed. Check the record and try again.', 'تعذّر إكمال العملية. تحقق من السجل وحاول مرة أخرى.'],
  high: ['High', 'مرتفع'], medium: ['Medium', 'متوسط'], low: ['Low', 'منخفض'], critical: ['Critical', 'حرج'], info: ['Informational', 'معلوماتي'], success: ['Succeeded', 'نجح'], failed: ['Failed', 'فشل'], pending: ['Pending', 'قيد الانتظار'],
  compare: ['Compare suppliers', 'مقارنة الموردين'], firstSupplier: ['First supplier', 'المورد الأول'], secondSupplier: ['Second supplier', 'المورد الثاني'],
  presentation: ['Presentation mode', 'وضع العرض'], exitPresentation: ['Exit presentation', 'إنهاء العرض'],
  operationsSaved: ['Change saved.', 'تم حفظ التغيير.'], severity: ['Severity', 'الخطورة'], queueStatus: ['Review status', 'حالة المراجعة'],
};

const labels = {
  'Monetary': 'قيمة الشراء', 'Unallocated': 'الرصيد غير المسوّى', 'Type': 'النوع',
  'Returned value': 'قيمة المرتجع', 'Replacement value': 'قيمة البديل', 'Net adjustment': 'صافي التسوية',
  'Cash effect': 'الأثر النقدي', 'Profit effect': 'الأثر على الربح', 'Reference unit cost': 'تكلفة الوحدة المرجعية',
  'Reference exposure': 'القيمة المرجعية للمخزون', 'Verified branch': 'الفرع المؤكّد', 'Suggested branch': 'الفرع المقترح',
  'Recorded name': 'الاسم المكتوب بالفاتورة', 'Verified representative': 'المندوب المؤكّد', 'Invoice date': 'تاريخ الفاتورة',
  'Daily customer sales': 'مبيعات العملاء اليومية', 'Weekly customer sales': 'مبيعات العملاء الأسبوعية',
  'Current invoice evidence': 'مستندات الفواتير الحالية',
  'Related party branches': 'فروع ظهرت في فواتير نفس الطرف', 'Branch display': 'الفرع المعروض',
  'Recorded representative': 'اسم المندوب بالفاتورة', 'Representative display': 'المندوب المعروض',
  'Account party': 'اسم الطرف', 'Branch source': 'دليل الفرع', 'Representative source': 'دليل المندوب',
  'Category basis': 'أساس التصنيف', 'Category evidence': 'دليل التصنيف', Category: 'الفئة', Lines: 'عدد البنود', Label: 'وصف المنتج',
  'Branch not recorded': 'فرع غير مسجّل', 'Representative not recorded': 'مندوب غير مسجّل', 'Party not recorded': 'طرف غير مسجّل',
  'Textiles & trims': 'أقمشة وزينة', Embellishments: 'إكسسوارات الزينة', Fasteners: 'مستلزمات الإغلاق',
  'Tools & adhesives': 'أدوات ومواد لاصقة', Packaging: 'تغليف', 'Craft materials': 'خامات الأشغال اليدوية',
  'Mixed-category bundle': 'بند مجمّع من فئات مختلفة', 'Total-only description': 'بند إجمالي دون تفصيل',
  'Description needs review': 'وصف يحتاج توضيح',
  invoice_branch: 'مسجّل بالفاتورة', other_invoices_branch: 'مرجّح من فواتير لنفس الطرف',
  customer_default_branch: 'مقترح من ملف العميل', conflicting_party_branches: 'أكثر من فرع لنفس الطرف',
  missing_branch: 'الفرع غائب من المصدر', invoice_rep_id: 'معرّف موثّق', exact_rep_name: 'اسم مطابق لسجل المندوبين',
  recorded_rep_label: 'اسم بالفاتورة غير مطابق للسجل', missing_rep: 'المندوب غائب من المصدر',
  leading_product_term: 'نوع الصنف قبل الخامة أو الزينة', invoice_description: 'من وصف البند', mixed_description: 'بند مختلط', total_only_description: 'إجمالي بلا وصف صنفي',
  importer: 'مستورد', supplier: 'مورّد', new: 'جديدة', Unassigned: 'غير مسند',
  'Representative labels recorded on customer invoices': 'أسماء المندوبين المسجلة في فواتير العملاء',
  'VIP Customers': 'عملاء كبار', 'High-Value At-Risk Customers': 'عملاء مرتفعو القيمة بحاجة إلى متابعة',
  'Occasional Customers': 'عملاء عرضيون', 'Insufficient Data': 'بيانات غير كافية',
  'Strategic suppliers': 'موردون استراتيجيون', 'High-concentration suppliers': 'موردون ذوو تركز مرتفع',
  'High-volume suppliers': 'موردون ذوو حجم مرتفع', 'Frequent suppliers': 'موردون متكررون', 'Occasional suppliers': 'موردون عرضيون',
  'Top Performer': 'أفضل أداء', 'High Performer': 'أداء مرتفع', 'On Target': 'حقق الهدف', 'Needs Improvement': 'بحاجة إلى تحسين',
  source: 'المصدر', source_override: 'تعديل تشغيلي لسجل مصدر', operational: 'سجل تشغيلي',
  catalog_keyword: 'كلمات مفتاحية من الكتالوج', verified_source_key: 'مفتاح مصدري موثق',
  no_supported_term: 'لا توجد كلمة مفتاحية مدعومة', ambiguous_terms: 'كلمات مفتاحية ملتبسة', human_review: 'مراجعة بشرية',
  rule_supported: 'مدعوم بقاعدة', verified: 'موثق', accepted_source: 'معتمد من المصدر', unclassified: 'غير مصنف',
  approved: 'معتمد', dismissed: 'مستبعد', confirmed_error: 'خطأ مؤكد', needs_resolution: 'يتطلب معالجة',
  matched_branch_lowest_workload: 'فرع مطابق وأقل عدد من التعيينات', lowest_workload_branch_unverified: 'أقل عدد من التعيينات مع فرع غير موثّق',
  no_active_representative: 'لا يوجد مندوب نشط', collection: 'تحصيل', followup: 'متابعة', retention: 'احتفاظ', reactivation: 'إعادة تنشيط',
  insufficient_history: 'سجل غير كافٍ', observed_sales: 'مبيعات مرصودة', insufficient: 'بيانات غير كافية', positive: 'موجب', negative: 'سالب', zero: 'صفر',
  normalized_exact: 'تطابق بعد التوحيد', fuzzy_name: 'تشابه في الاسم', review_required: 'بحاجة إلى مراجعة', strong_signal: 'إشارة قوية',
  verify_identifiers_and_variants: 'تحقق من المعرفات والأنواع', 'Haberdashery & crafts': 'مستلزمات الخياطة والأعمال اليدوية',
  'Net sales': 'صافي المبيعات', 'Gross sales': 'إجمالي المبيعات', Revenue: 'الإيرادات', 'Booked revenue': 'الإيرادات المسجلة', 'Invoice revenue': 'إيرادات الفواتير', 'Valid orders': 'الطلبات الصالحة', 'Order count': 'عدد الطلبات',
  'Average order value': 'متوسط قيمة الطلب', 'Units sold': 'الوحدات المباعة', 'Gross margin': 'هامش الربح الإجمالي', 'Gross profit': 'إجمالي الربح', 'Outstanding receivables': 'الذمم المدينة المستحقة',
  'Inventory exposure': 'قيمة المخزون المعرضة', 'Active customers': 'العملاء النشطون', 'Supplier exposure': 'الاعتماد على الموردين', Returns: 'المرتجعات', Expenses: 'المصروفات', Discount: 'الخصم', 'Invoice discounts': 'خصومات الفواتير',
  'Payments received': 'المبالغ المحصلة', 'Supplier purchases': 'مشتريات الموردين', 'Supplier liabilities': 'التزامات الموردين', 'Cost coverage': 'تغطية التكلفة', 'Branch performance': 'أداء الفروع',
  'Daily sales': 'المبيعات اليومية', 'Weekly sales': 'المبيعات الأسبوعية', 'Monthly sales': 'المبيعات الشهرية', 'Sales trend': 'اتجاه المبيعات', 'Payment methods': 'طرق الدفع', 'Payment mix': 'توزيع طرق الدفع',
  'Top products': 'المنتجات الأعلى أداءً', 'Sales representatives': 'مندوبي المبيعات', 'Invoices': 'الفواتير', 'Invoice lines': 'بنود الفواتير', 'Product': 'المنتج', 'Product ID': 'معرّف المنتج',
  'ID': 'المعرّف', 'Record ID': 'معرّف السجل', 'Invoice ID': 'معرّف الفاتورة', 'Date': 'التاريخ', 'Invoice date': 'تاريخ الفاتورة', 'Customer': 'العميل', 'Branch': 'الفرع', 'Status': 'الحالة',
  'Amount': 'المبلغ', 'Quantity': 'الكمية', 'Units': 'الوحدات', 'Count': 'العدد', 'Rows': 'الصفوف', 'Value': 'القيمة', 'Supplier': 'المورد', 'Supplier ID': 'معرّف المورد', 'Method': 'الطريقة',
  'Severity': 'الخطورة', 'Impact': 'الأثر', 'Owner': 'المسؤول', 'Recommended action': 'الإجراء المقترح', 'Explanation': 'التفسير', 'Status': 'الحالة', 'Review status': 'حالة المراجعة', 'Confidence': 'الثقة',
  'Original value': 'القيمة الأصلية', 'Proposed value': 'القيمة المقترحة', 'Applied correction': 'التصحيح المطبق', 'Rule': 'القاعدة', 'Source': 'المصدر', 'Store': 'المخزن', 'Table': 'الجدول', 'Entity': 'الكيان',
  'Records inspected': 'السجلات المفحوصة', 'Records loaded': 'السجلات المحملة', 'Records rejected': 'السجلات المرفوضة', 'Completeness': 'الاكتمال', 'Validity': 'الصلاحية', 'Uniqueness': 'التفرّد', 'Referential integrity': 'التكامل المرجعي',
  'Segment': 'الشريحة', 'Champions': 'أبرز العملاء', 'Loyal Customers': 'العملاء الأوفياء', 'Potential Loyalists': 'عملاء واعدون', 'New Customers': 'العملاء الجدد', 'At Risk': 'معرضون للفقد', 'Inactive Customers': 'العملاء غير النشطين',
  'Recency': 'حداثة الشراء', 'Frequency': 'تكرار الشراء', 'Monetary value': 'القيمة المالية', 'Last purchase': 'آخر شراء', 'Avg basket': 'متوسط السلة', 'Stock': 'المخزون',
  'Run history': 'سجل التشغيل', 'Run ID': 'معرّف التشغيل', 'Duration': 'المدة', 'Forecast': 'التنبؤ', 'Actual': 'الفعلي', 'Model': 'النموذج', 'Baseline': 'خط الأساس',
  'Observed invoice dates': 'تواريخ الفواتير المرصودة', 'Monday week start. Observed invoices only.': 'يبدأ الأسبوع يوم الاثنين. يشمل الفواتير المرصودة فقط.',
  'Monthly customer sales': 'مبيعات العملاء الشهرية', 'Partial periods remain visible': 'تظهر الفترات الجزئية', 'Leading product descriptions': 'أوصاف المنتجات الأعلى مبيعًا',
  'Low-selling recorded descriptions': 'أوصاف المنتجات الأقل مبيعًا', 'Linked customer receipts by method': 'مقبوضات العملاء المرتبطة حسب الطريقة', 'Supplier and importer invoices': 'فواتير الموردين والمستوردين',
  'Recorded product descriptions': 'أوصاف المنتجات المسجلة', 'Customer contribution': 'مساهمة العملاء', 'Supplier purchase evidence': 'أدلة مشتريات الموردين', 'Return evidence': 'أدلة المرتجعات',
  'Inventory reference exposures': 'القيم المرجعية للمخزون', 'Monthly and comparable-period evidence': 'أدلة الفترات الشهرية والمقارنة', 'Invoice payment allocations': 'تخصيص دفعات الفواتير',
  'Current invoice evidence': 'أدلة الفواتير الحالية', 'Invoice reconciliation': 'تسوية الفواتير', 'Linked invoice payment allocations': 'تخصيص دفعات الفواتير المرتبطة',
  'Customer merchandise sales': 'مبيعات البضائع للعملاء', 'Ledger postings and possible overlap': 'قيود دفتر الأستاذ والتداخل المحتمل', 'Supplier purchase documents': 'مستندات مشتريات الموردين',
  'Operating expenses': 'مصروفات التشغيل', 'Return and cash effects': 'المرتجعات وآثارها النقدية', 'RFM segmentation': 'تقسيم العملاء وفق الحداثة والتكرار والقيمة',
  'Customer sales contribution': 'مساهمة العملاء في المبيعات', 'Customer retention profiles': 'ملفات الاحتفاظ بالعملاء', 'Customer history': 'سجل العملاء', 'Purchasing exposure by vendor': 'الاعتماد الشرائي حسب المورد',
  'Purchase payment linkage coverage': 'تغطية ربط دفعات المشتريات', 'Vendor scorecard and comparison': 'تقييم الموردين ومقارنتهم', 'Purchased product sourcing': 'مصادر المنتجات المشتراة',
  'Largest stock reference exposures': 'أعلى القيم المرجعية للمخزون', 'Stock review categories': 'فئات مراجعة المخزون', 'Inventory and advisory planning': 'المخزون والتخطيط الاسترشادي',
  'Stock movement evidence': 'أدلة حركة المخزون', 'Observed customer sales': 'مبيعات العملاء المرصودة', 'Next observed-day estimates': 'تقديرات أيام البيع المرصودة التالية',
  'Chronological test results': 'نتائج الاختبار الزمني', 'Forecast model comparison': 'مقارنة نماذج التنبؤ', 'Forecast horizon estimates': 'تقديرات أفق التنبؤ', 'Source history by observed day': 'السجل حسب يوم البيع المرصود',
  'Held-out rolling validation': 'التحقق المتدرج على بيانات الاختبار', 'Active alerts by severity': 'التنبيهات النشطة حسب الخطورة', 'Prioritized action queue': 'الإجراءات مرتبة حسب الأولوية',
  'Issue severity': 'خطورة المشكلات', 'Issues by source table': 'المشكلات حسب جدول المصدر', 'Data quality issue review': 'مراجعة مشكلات جودة البيانات', 'Source inventory': 'جرد المصادر', 'Quality rule denominators': 'مقامات قواعد الجودة',
  'ETL execution history': 'سجل تنفيذ مسار البيانات', 'Pipeline run log': 'سجل تشغيل المسار', 'ETL stage definitions': 'تعريفات مراحل المسار', 'Warehouse tables and views': 'جداول المستودع وطرق العرض', 'Executive report measures': 'مقاييس التقرير التنفيذي',
  'Recognized': 'معترف به', 'Unknown': 'غير معروف', 'Unassigned branch': 'فرع غير معيّن', 'Unassigned representative': 'مندوب غير معيّن', 'Paid': 'مدفوعة', 'Unpaid': 'غير مدفوعة', 'Cancelled': 'ملغاة',
  'Expenditure': 'الإنفاق', 'Share': 'الحصة', 'Transactions': 'المعاملات', 'Average purchase': 'متوسط الشراء', 'Linked payments': 'الدفعات المرتبطة', 'Linked payment coverage': 'تغطية الدفعات المرتبطة', 'Document gap': 'الفجوة في المستندات',
  'Products': 'المنتجات', 'Cost change': 'تغير التكلفة', 'Score': 'الدرجة', 'Action': 'الإجراء', 'Number': 'الرقم', 'Party type': 'نوع الطرف', 'Representative': 'المندوب', 'Net': 'الصافي', 'Billed': 'المفوتر',
  'Balance': 'الرصيد', 'Payment method': 'طريقة الدفع', 'Contribution': 'المساهمة', 'Recommendation': 'التوصية', 'Average basket': 'متوسط السلة', 'Preference': 'التفضيل', 'Classification': 'التصنيف',
  'Original': 'الأصل', 'Proposed': 'المقترح', 'Entity': 'الكيان', 'Field': 'الحقل', 'Rule id': 'معرّف القاعدة', 'Record id': 'معرّف السجل', 'Invoice id': 'معرّف الفاتورة',
  'Velocity': 'سرعة البيع', 'Stock days': 'أيام المخزون', 'Reorder quantity': 'كمية إعادة الطلب', 'Last movement': 'آخر حركة', 'Last sale': 'آخر بيع', 'Snapshot date': 'تاريخ اللقطة',
  'Estimate': 'التقدير', 'Lower': 'الحد الأدنى', 'Upper': 'الحد الأعلى', 'Sales': 'المبيعات', 'Step': 'الخطوة', 'Error': 'الخطأ', 'Kind': 'النوع', 'Grain': 'مستوى التفصيل',
  'Active vendors': 'الموردون النشطون', 'Top three vendor share': 'حصة أكبر ثلاثة موردين', 'Linked purchase payments': 'دفعات المشتريات المرتبطة', 'Local scheduler': 'المجدول المحلي', 'Refresh duration': 'مدة التحديث',
};

export const escapeHtml = (value) => String(value ?? '').replace(/[&<>"']/g, (symbol) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[symbol]);

export function locale(language = "ar") {
  const index = Number(language !== "en");
  const translate = (name) => index ? arabicText(words[name]?.[1] ?? labels[name] ?? name) : words[name]?.[0] ?? name;
  const label = (value) => index ? arabicText(words[String(value).toLowerCase()]?.[1] ?? labels[value] ?? value) : words[String(value).toLowerCase()]?.[0] ?? value;
  const format = (value, unit = '', compact = false) => {
    if (value === null || value === undefined || value === '') return '—';
    if (typeof value === 'boolean') return index ? (value ? 'نعم' : 'لا') : (value ? 'Yes' : 'No');
    if (typeof value !== 'number') return words[String(value).toLowerCase()] ? translate(String(value).toLowerCase()) : label(value);
    const type = String(unit || '').toLowerCase();
    const options = compact ? { notation: 'compact', maximumFractionDigits: 1 } : { maximumFractionDigits: 2 };
    const number = new Intl.NumberFormat(index ? 'ar-EG' : 'en-EG', options).format(value);
    if (['egp', 'currency', 'money'].includes(type)) return `${number}\u00a0${index ? 'جنيه' : 'EGP'}`;
    if (['%', 'percent', 'percentage', 'pct'].includes(type)) {
      const fractional = Math.abs(value) >= 99.99 && Math.abs(value) < 100 ? 4 : 2;
      return `${new Intl.NumberFormat(index ? 'ar-EG' : 'en-EG', {maximumFractionDigits: fractional}).format(value)}${index ? '٪' : '%'}`;
    }
    if (type === 'ratio') return `${new Intl.NumberFormat(index ? 'ar-EG' : 'en-EG', {maximumFractionDigits: 1}).format(value * 100)}${index ? '٪' : '%'}`;
    if (type === 'days') return `${number} ${translate('days')}`;
    if (type === 'seconds') return `${number} ${index ? 'ث' : 's'}`;
    if (type === 'ms') return `${number} ${index ? 'مللي ثانية' : 'ms'}`;
    return number;
  };
  const date = (value, style = 'medium') => {
    if (!value) return '—';
    const parsed = new Date(value);
    if (Number.isNaN(parsed.valueOf())) return label(value);
    return new Intl.DateTimeFormat(index ? 'ar-EG' : 'en-GB', { dateStyle: style, timeZone: 'UTC' }).format(parsed);
  };
  return { index, translate, label, format, date };
}
