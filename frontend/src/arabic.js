import { normalizeTerm, translatedTerms } from './arabic_terms.js';

const equivalents = {
  'abo setta intelligence 360': 'أبو ستة لذكاء التجزئة ٣٦٠', 'abo setta': 'أبو ستة',
  'intelligence 360': 'ذكاء التجزئة ٣٦٠',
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
  ...translatedTerms,
};

// Literal product and record codes use the Arabic names of the individual letters.
const codeLetters = {
  a:'إيه', b:'بي', c:'سي', d:'دي', e:'إي', f:'إف', g:'جي', h:'إتش', i:'آي', j:'جاي', k:'كي', l:'إل', m:'إم',
  n:'إن', o:'أو', p:'بي', q:'كيو', r:'آر', s:'إس', t:'تي', u:'يو', v:'في', w:'دبليو', x:'إكس', y:'واي', z:'زد',
};
const digits = value => String(value).replace(/[0-9]/g, digit => '٠١٢٣٤٥٦٧٨٩'[Number(digit)]);
export const westernDigits = value => String(value ?? '').replace(/[٠-٩۰-۹]/g, digit => String(digit.charCodeAt(0) % 16)).replaceAll('٫', '.');

const key = normalizeTerm;
const terms = Object.keys(equivalents).filter(value => (value.includes(' ') || value.includes('-')) && value.length < 90)
  .sort((a,b)=>b.length-a.length).map(value=>value.replace(/[.*+?^${}()|[\]\\]/g,'\\$&').replaceAll(' ','[ _]+'));
const phrase = new RegExp('(?<![A-Za-z])(?:' + terms.join('|') + ')(?![A-Za-z])','gi');
const unavailableTranslation = 'وصف يحتاج ترجمة';

function codeLabel(code) {
  return digits(code.replace(/[A-Za-z]+/g, part => [...part].map(letter => codeLetters[letter.toLowerCase()]).join(' ')));
}

function sourceField(text) {
  if (!/^[A-Za-z_][A-Za-z0-9_]*(?:\[\])?(?:\.[A-Za-z_][A-Za-z0-9_]*(?:\[\])?)+$/.test(text)) return null;
  const segments = text.split('.').map(segment => equivalents[key(segment.replace(/\[\]$/, ''))]);
  return segments.every(Boolean) ? segments.join(' / ') : null;
}

function explanation(text) {
  const rules = [
    [/^(\d+) days since last purchase, (\d+) eligible invoices, ([\d,.]+) EGP recorded merchandise\.$/i,
      (_, days, count, amount) => `مرّ ${days} يومًا منذ آخر شراء، وعدد الفواتير المؤهلة ${count} بقيمة بضائع مسجلة ${amount} جنيه`],
    [/^([\d,]+) priced purchase documents, ([\d.]+)% of scoped expenditure, (\d+)\/(\d+) documents with linked payment events\.$/i,
      (_, count, share, paid, total) => `${count} مستند شراء بقيمة معلومة، بنسبة ${share}٪ من قيمة النطاق، و${paid} من ${total} مستندًا لها دفعات مرتبطة`],
    [/^Invoice-level discount ([\d,.]+) EGP on ([\d,.]+) EGP subtotal\.$/i,
      (_, discount, subtotal) => `خصم فاتورة بقيمة ${discount} جنيه من مجموع فرعي ${subtotal} جنيه`],
    [/^Linked receipt allocations exceed the bill by ([\d,.]+) EGP\.$/i,
      (_, amount) => `الدفعات المرتبطة تتجاوز إجمالي الفاتورة بمبلغ ${amount} جنيه`],
    [/^(\d+) selected customer invoices contain at least one uncosted line\.$/i,
      (_, count) => `${count} فاتورة عملاء ضمن النطاق تتضمن بندًا واحدًا على الأقل دون تكلفة`],
    [/^Invoice merchandise ([\d,.]+) EGP compared with cohort median ([\d,.]+) EGP\.$/i,
      (_, total, median) => `قيمة بضائع الفاتورة ${total} جنيه مقارنة بوسيط المجموعة ${median} جنيه`],
    [/^([\d,.]+) EGP, (\d+) lines and ([\d.]+)% discount share\.$/i,
      (_, total, lines, discount) => `${total} جنيه، ${lines} بندًا ونسبة خصم ${discount}٪`],
    [/^(.+) shows ([\d,.-]+) recorded stock units at the available snapshot\.$/i,
      (_, product, quantity) => `${arabicText(product)} رصيده المسجل ${quantity} وحدة في أحدث لقطة متاحة`],
    [/^Mean observed-day sales changed by ([+-]?[\d.]+)% across two four-day windows\.$/i,
      (_, change) => `تغير متوسط المبيعات اليومية المرصودة بنسبة ${change}٪ بين فترتين من أربعة أيام`],
    [/^Reorder calculations are advisory\. The current scenario assumes (\d+) active sales observations to receive stock; transaction-linked demand must exist before any quantity is suggested\.$/i,
      (_, days) => `اقتراح إعادة الطلب استرشادي ويفترض ${days} يوم بيع مرصودًا لوصول المخزون. يلزم وجود طلب مرتبط بحركات موثقة لاقتراح الكمية.`],
    [/^RFM reference date (\d{4}-\d{2}-\d{2})\. Recency is days since latest purchase, frequency is invoice count and monetary value is recorded merchandise\.$/i,
      (_, date) => `تاريخ تحليل العملاء ${date}. الحداثة هي الأيام منذ آخر شراء، والتكرار عدد الفواتير، والقيمة هي قيمة البضائع المسجلة.`],
  ];
  for (const [pattern, formatter] of rules) {
    const match = text.match(pattern);
    if (match) return formatter(...match);
  }
  return null;
}

export function arabicText(raw) {
  if (raw === null || raw === undefined) return '';
  const text = String(raw);
  if (/[\u0600-\u06ff]/.test(text) && /\b[A-Z]{2,10}-\d[\w-]*/.test(text)) {
    return text.split(/(\b[A-Z]{2,10}-\d[\w-]*)/g).map((piece,i)=>i%2?piece:arabicText(piece)).join('');
  }
  const direct = equivalents[key(text)] ?? equivalents[text];
  if (typeof direct === 'string') return direct;
  if (!/[A-Za-z0-9]/.test(text)) return text;
  const field = sourceField(text);
  if (field) return field;
  const described = explanation(text);
  if (described) return digits(described);
  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(text)) return digits(text.replace('T', ' ').replace(/Z$/, ''));
  if (/^v\d+_[a-z_]+$/i.test(text)) {
    const [version, ...words] = text.split('_');
    const label = equivalents[key(words.join(' '))];
    if (label) return digits(`${label} (إصدار ${version.slice(1)})`);
  }
  if (/^[a-f0-9]{12,}$/i.test(text) && /[0-9]/.test(text)) return text;
  if (/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(text)) return text;
  if (/^[A-Z]{2,10}-(?=[A-Za-z0-9-]*\d)[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$/.test(text)) return text;
  if (/^(?:NoneType|str|int|float|bool|dict|list) \(\d+\)(?:, (?:NoneType|str|int|float|bool|dict|list) \(\d+\))*$/.test(text)) {
    const types = {NoneType:'قيمة مفقودة', str:'نص', int:'عدد صحيح', float:'عدد عشري', bool:'قيمة منطقية', dict:'كائن', list:'قائمة'};
    return digits(text.replace(/[A-Za-z]+/g, type => types[type]));
  }
  if (/^[A-Za-z0-9]+$/.test(text) && /[A-Za-z]/.test(text) &&
      (/\d/.test(text) || (text === text.toUpperCase() && text.length <= 8))) return codeLabel(text);
  let missing = false;
  const localized = text.replace(/(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2}(?:\.\d+)?)(?:Z|\+00:00)?/g, '$1 $2')
    .replace(/(?<![A-Za-z])INV-(?=[0-9])/gi, 'فاتورة ')
    .replace(/(?<![A-Za-z])PUR-(?=[0-9])/gi, 'مشتريات ')
    .replace(/(?<![A-Za-z])RFQ-(?=[0-9])/gi, 'طلب عرض ')
    .replace(/\b[A-Za-z]{1,4}\d+[A-Za-z0-9]*\b|\b\d+[A-Za-z]{1,4}\b/g, match => codeLabel(match))
    .replace(phrase, match => equivalents[key(match).replace(/\s+/g, ' ')] ?? match)
    .replace(/[A-Za-z]+(?:_[A-Za-z]+)*/g, match => {
      const replacement = equivalents[key(match)] ?? equivalents[match];
      if (replacement) return replacement;
      if (match.length === 1 || (match === match.toUpperCase() && match.length <= 8)) return codeLabel(match);
      missing = true;
      return unavailableTranslation;
    });
  if (missing && !/[\u0600-\u06ff]/.test(text)) return unavailableTranslation;
  return digits(localized.replace(/(?:وصف يحتاج ترجمة\s*){2,}/g, unavailableTranslation));
}

const readableAttributes = ['aria-label', 'aria-description', 'aria-valuetext', 'title', 'placeholder', 'alt'];
const skip = 'script, style, template, textarea, [data-record-code]';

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
