const equivalents = {
  'abo setta intelligence 360': 'أبو ستة لذكاء التجزئة ٣٦٠', 'abo setta': 'أبو ستة',
  'intelligence 360': 'ذكاء التجزئة ٣٦٠', hvia: 'إتش في آي إيه',
  'mohamed foush': 'محمد فوش', 'sprints': 'سبرنتس',
  sku: 'رمز الصنف', csv: 'ملف جدولي', etl: 'معالجة البيانات', 'demo mode': 'وضع العرض التجريبي',
  EGP: 'ج.م.', egp: 'ج.م.', sql: 'استعلامات المستودع', sqlite: 'قاعدة بيانات محلية', duckdb: 'قاعدة بيانات تحليلية',
  json: 'بيانات مهيكلة', api: 'خدمة البيانات', utf: 'ترميز موحّد', parquet: 'ملف بيانات عمودي',
  abc: 'فئات القيمة', xyz: 'فئات التذبذب', rfm: 'الحداثة والتكرار والقيمة', iqr: 'المدى الربيعي',
  mad: 'الانحراف المطلق عن الوسيط', lof: 'قياس العزل المحلي',
  'isolation forest': 'غابة العزل', 'z-score': 'الدرجة المعيارية',
  'main': 'الموقع الرئيسي', unassigned: 'غير مسند', unclassified: 'غير مصنّف',
  unknown: 'غير معروف', unspecified: 'غير محدد', new: 'جديدة', paid: 'مدفوعة', unpaid: 'غير مدفوعة',
  partial: 'مدفوعة جزئيًا', cancelled: 'ملغاة', canceled: 'ملغاة', closed: 'مغلقة', pending: 'قيد المراجعة',
  completed: 'مكتمل', open: 'مفتوح', confirmed: 'مؤكّد', rejected: 'مرفوض', skipped: 'تم التخطي',
  failed: 'فشل', 'skipped unchanged': 'تم التخطي لعدم تغيّر المصدر', healthy: 'جاهز',
  supplier: 'مورّد', importer: 'مستورد', customer: 'عميل', user: 'مستخدم', admin: 'إدارة', administrator: 'إدارة',
  sales: 'المبيعات', invoices: 'الفواتير', 'invoice items': 'بنود الفواتير',
  'invoice payments': 'دفعات الفواتير', 'purchase items': 'بنود المشتريات', 'purchase payments': 'دفعات المشتريات',
  'invoice versions': 'نسخ الفواتير', products: 'الأصناف', categories: 'الفئات', customers: 'العملاء',
  suppliers: 'الموردون', purchases: 'المشتريات', expenses: 'المصروفات', inventory: 'المخزون',
  movements: 'حركات المخزون', branches: 'الفروع', approvals: 'الاعتمادات', ledger: 'دفتر الأستاذ', returns: 'المرتجعات',
  'source position': 'موضع السجل في المصدر', 'source record id': 'معرّف السجل الأصلي',
  'recorded representative': 'الاسم المكتوب في الفاتورة', 'approved invoice branch': 'فرع مؤكّد بالمراجعة',
  'approved representative': 'مندوب بيع مؤكّد بالمراجعة', 'entry operator approved': 'مسجّل الفاتورة فقط',
  'approved product alias': 'وصف مربوط بصنف معتمد', 'approved split': 'تفصيل معتمد لبند مجمّع',
  'manual product description': 'وصف مكتوب في الفاتورة', 'bundle requires document': 'بند مجمّع يحتاج مستندًا',
  'link invoice': 'اعتماد ربط فاتورة', 'invoice review': 'مراجعة ربط الفواتير',
  'product alias': 'ربط وصف بصنف', 'split line': 'تفصيل بند مجمّع', 'entry operator': 'مسجّل الفاتورة فقط',
  'source description': 'وصف البند الأصلي', 'link source': 'مصدر الربط', 'stock quantity': 'الكمية المعتمدة للمخزون',
  'manual key': 'مفتاح الوصف', 'source key': 'مفتاح المصدر', 'suggested id': 'معرّف الاختيار المقترح',
  'sample invoices': 'أمثلة من الفواتير', 'source quantity': 'الكمية المسجّلة', 'source amount': 'قيمة البند الأصلية',
  revision: 'رقم المراجعة', 'target label': 'الربط المعتمد', 'basis': 'أساس الربط', 'reviewed at': 'توقيت الاعتماد',
  schema: 'هيكل البيانات', source: 'المصدر', product: 'الصنف', representative: 'المندوب', branch: 'الفرع',
  dimension: 'بُعد', fact: 'حركة', accounting: 'الحسابات', payment: 'الدفعة', cash: 'نقدي',
  instapay: 'إنستا باي', wallet: 'محفظة', net: 'الصافي', billed: 'المفوترة', balance: 'الرصيد',
  discount: 'الخصم', 'payment notes': 'ملاحظات الدفع', 'created at': 'وقت الإنشاء', 'started at': 'وقت البدء',
  status: 'الحالة', details: 'التفاصيل', evidence: 'الدليل', title: 'العنوان', active: 'نشط',
  inactive: 'غير نشط', severity: 'الخطورة', error: 'خطأ', warning: 'تنبيه', critical: 'حرج', high: 'مرتفعة',
  medium: 'متوسطة', low: 'منخفضة', info: 'معلومة', verified: 'موثّق', count: 'العدد',
  amount: 'قيمة', quantity: 'كمية', value: 'قيمة', record: 'سجل', records: 'سجلات',
  none: 'لا يوجد', false: 'لا', true: 'نعم', null: 'فارغ', string: 'نص', boolean: 'قيمة منطقية', number: 'رقم',
  integer: 'عدد صحيح', object: 'كائن', array: 'قائمة', float: 'عدد عشري',
  'source only': 'موجود في المصدر', 'warehouse ready': 'المستودع جاهز',
  'show evidence': 'عرض الدليل', 'view supporting records': 'عرض السجلات الداعمة',
  'store label': 'اسم المصدر', 'stock movement': 'حركة مخزون', 'sales forecast': 'تنبؤ المبيعات',
  'moving average': 'المتوسط المتحرك', 'exponential smoothing': 'التمهيد الأسي', naive: 'خط الأساس',
  'unmatched party': 'طرف غير مطابق',
  'no verified sales link': 'لا يوجد ربط موثّق بالمبيعات',
  'potential stockout': 'معرّض للنفاد', 'negative stock': 'رصيد سالب',
  'zero recorded stock': 'الرصيد المسجّل صفر', 'slow-movement candidate': 'صنف محتمل بطيء الحركة',
  'quantity unavailable': 'الكمية غير متاحة', 'monitor': 'للمتابعة',
  'stock redistribution': 'نقل مخزون بين الفروع', 'reference value': 'القيمة المرجعية',
  'coverage days': 'أيام التغطية', 'costed cogs': 'تكلفة البيع للبنود المغطاة',
  'stockout risk': 'خطر نفاد المخزون', 'recorded balances': 'الأرصدة المسجّلة',
  'no stock record in scope': 'لا يوجد رصيد مسجّل في النطاق',
  'recorded sales costs missing': 'تكاليف البيع غائبة من بعض البنود',
  'recorded receipts exceed billed amount': 'الدفعات المسجّلة تجاوزت قيمة الفاتورة',
  'invoice reconciliation difference': 'فرق في تسوية الفاتورة',
  'unusual customer invoice value': 'قيمة فاتورة عميل غير معتادة',
  'unusual invoice pattern': 'نمط فاتورة يستحق التحقق',
  'recorded purchase unit costs increased': 'زيادة في تكلفة الشراء المسجّلة',
  'similar customer invoices on the same date': 'فواتير متشابهة للعميل في نفس التاريخ',
  'invoice balance past recorded due date': 'رصيد فاتورة بعد تاريخ الاستحقاق',
  'customer sales shifted across observed days': 'تغيّر المبيعات بين أيام الرصد',
  'approved': 'معتمد', 'confirm': 'اعتماد', 'clear': 'إلغاء الاعتماد', 'recorded label': 'اسم مسجّل',
};

const alpha = {
  a:'أ', b:'ب', c:'ك', d:'د', e:'إ', f:'ف', g:'ج', h:'هـ', i:'ي', j:'ج', k:'ك', l:'ل', m:'م',
  n:'ن', o:'و', p:'ب', q:'ق', r:'ر', s:'س', t:'ت', u:'و', v:'ف', w:'و', x:'كس', y:'ي', z:'ز',
};
const digraph = {sh:'ش', ch:'تش', th:'ث', kh:'خ', gh:'غ', ph:'ف', oo:'و', ee:'ي', ou:'و', ai:'اي', ck:'ك'};

export const westernDigits = value => String(value ?? '').replace(/[٠-٩۰-۹]/g, digit => String(digit.charCodeAt(0) % 16)).replaceAll('٫', '.');

const key = value => value.toLowerCase().replaceAll('_', ' ').trim();
const terms = Object.keys(equivalents).filter(value => value.includes(' ') || value.includes('-'))
  .sort((a,b)=>b.length-a.length).map(value=>value.replace(/[.*+?^$|{}()[\]\\]/g,'\\$&').replaceAll(' ','[ _]+'));
const phrase = new RegExp('(?<![A-Za-z])(?:' + terms.join('|') + ')(?![A-Za-z])','gi');

export function arabicText(raw) {
  if (raw === null || raw === undefined) return '';
  const text = String(raw);
  const direct = equivalents[key(text)] ?? equivalents[text];
  if (direct) return direct;
  if (!/[A-Za-z0-9]/.test(text)) return text;
  return text.replace(/(?<![A-Za-z])INV-(?=[0-9])/gi, 'فاتورة ')
    .replace(/(?<![A-Za-z])PUR-(?=[0-9])/gi, 'مشتريات ')
    .replace(/(?<![A-Za-z])RFQ-(?=[0-9])/gi, 'طلب عرض ')
    .replace(phrase, match => equivalents[key(match).replace(/\s+/g, ' ')] ?? match)
    .replace(/[A-Za-z]+(?:_[A-Za-z]+)*/g, match => {
      const replacement = equivalents[key(match)] ?? equivalents[match];
      if (replacement) return replacement;
      return match.toLowerCase().replace(/sh|ch|th|kh|gh|ph|oo|ee|ou|ai|ck|[a-z]|_/g, token => digraph[token] ?? alpha[token] ?? ' ');
    })
    .replace(/[0-9]/g, digit => '٠١٢٣٤٥٦٧٨٩'[Number(digit)]);
}

const readableAttributes = ['aria-label', 'aria-description', 'aria-valuetext', 'title', 'placeholder', 'alt'];
const skip = 'script, style, template, textarea, [data-company-name]';

function localize(node) {
  if (node.nodeType === Node.TEXT_NODE) {
    if (!node.parentElement?.closest(skip)) {
      const translated = arabicText(node.data);
      if (translated !== node.data) node.data = translated;
    }
    return;
  }
  if (node.nodeType !== Node.ELEMENT_NODE || node.matches(skip)) return;
  for (const name of readableAttributes) {
    const value = node.getAttribute(name);
    if (value !== null) {
      const translated = arabicText(value);
      if (translated !== value) node.setAttribute(name, translated);
    }
  }
  for (const child of node.childNodes) localize(child);
}

export function keepArabic(...roots) {
  const observer = new MutationObserver(records => {
    if (document.documentElement.lang !== "ar") return;
    for (const record of records) {
      if (record.type === 'childList') {
        for (const node of record.addedNodes) localize(node);
      } else {
        localize(record.target);
      }
    }
  });
  for (const root of roots.filter(Boolean)) {
    localize(root);
    observer.observe(root, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: readableAttributes });
  }
}
