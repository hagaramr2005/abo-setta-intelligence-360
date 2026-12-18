// Arabic business vocabulary. These are translations of labels and source codes, not phonetic spellings.
const terminology = `
customer sales revenue|إيرادات مبيعات العملاء
open customer invoice balance|الرصيد المفتوح لفواتير العملاء
valid customer orders|طلبات العملاء الصالحة
stock reference value|القيمة المرجعية للمخزون
identified active customers|العملاء النشطون المحددون
eligible purchase expenditure|قيمة المشتريات المؤهلة
average customer order|متوسط قيمة طلب العميل
itemized units sold|الوحدات المباعة المفصلة
recorded return value|قيمة المرتجعات المسجلة
supplier and importer invoice activity|حركة مستندات الموردين والمستوردين
customer sales before invoice discounts|مبيعات العملاء قبل خصومات الفواتير
top five description share|حصة أعلى خمسة أوصاف للأصناف
linked customer payment allocations|دفعات العملاء المرتبطة
recorded sale cost coverage|تغطية تكلفة البيع المسجلة
customer discounts|خصومات العملاء
cogs on costed lines|تكلفة البضائع المباعة للبنود ذات التكلفة
gross profit on costed lines|الربح الإجمالي للبنود ذات التكلفة
purchase document payment gap|الرصيد المفتوح لمستندات الشراء
recorded ledger treasury effect|الأثر المسجل لدفتر الأستاذ على الخزينة
excluded cancelled billings|قيمة الفواتير الملغاة المستبعدة
repeat customers|العملاء المتكررون
retention candidates|عملاء بحاجة إلى متابعة
reactivation candidates|عملاء بحاجة إلى إعادة تنشيط
top five customer share|حصة أعلى خمسة عملاء من المبيعات
recorded stock units|وحدات المخزون المسجلة
products with demand coverage|الأصناف ذات بيانات الطلب الموثقة
selected method|الطريقة المختارة
observed sales dates|أيام البيع المرصودة
validation observations|مشاهدات التحقق
next observed-day estimate|تقدير يوم البيع المرصود التالي
active review signals|إشارات المراجعة النشطة
high-priority signals|إشارات مرتفعة الأولوية
resolved signals|الإشارات التي تمت معالجتها
queue records|حالات المراجعة
branch cases|حالات إسناد الفروع
representative cases|حالات إسناد المندوبين
product cases|حالات ربط الأصناف
manual review items|بنود تحتاج مراجعة يدوية
warehouse tables|جداول المستودع
analytical views|طرق العرض التحليلية
curated records|السجلات المنقحة
duplicate candidates|سجلات يحتمل تكرارها
anomaly signals|إشارات الشذوذ
confirmed errors|الأخطاء المؤكدة
classified|الأصناف المصنفة
catalog coverage|تغطية تصنيف الكتالوج
active representatives|المندوبون النشطون
attributed|مسندة بشكل موثّق
assignment queue|قائمة تعيين العملاء
repeat purchase|الشراء المتكرر
payment followups|متابعات السداد
settlement reviews|مراجعات التسويات
zero stock|المخزون الصفري
verified representative revenue and unassigned revenue|المبيعات حسب المندوب المؤكد وغير المسندة
warehouse layers|طبقات مستودع البيانات
comparable field completeness|اكتمال الحقول القابلة للمقارنة
observed category sales|مبيعات الفئات المرصودة
historical invoice attribution|الإسناد التاريخي للفواتير
customer segment distribution|توزيع شرائح العملاء
stock reference value pareto|تركيز القيمة المرجعية للمخزون
supplier and importer account documents|مستندات حسابات الموردين والمستوردين
customer invoice evidence|أدلة فواتير العملاء
departments|أقسام المتجر
product catalog|كتالوج الأصناف
linked customer receipts|مقبوضات العملاء المرتبطة
linked partner document payments|دفعات مستندات الموردين والمستوردين المرتبطة
items pending review|بنود بانتظار المراجعة
approved links|الروابط المعتمدة
discovered safe fields|الحقول الآمنة المكتشفة
source-to-warehouse reconciliation|مطابقة المصدر بالمستودع
completeness by business table|اكتمال البيانات حسب الجدول
validation scorecard|نتائج قواعد التحقق
source to silver row reconciliation|مطابقة صفوف المصدر بالطبقة المنقحة
relationship coverage|تغطية العلاقات
source monetary fields to silver|مطابقة مبالغ المصدر بالطبقة المنقحة
anomaly review|مراجعة الحالات الشاذة
possible duplicate entities|كيانات يحتمل تكرارها
approved entity aliases|روابط الكيانات المعتمدة
quarantine|حجر السجلات
feature definitions|تعريفات الخصائص التحليلية
source collections|مجموعات المصدر
source field profiles|ملفات حقول المصدر
comparable mapped fields and missing-value reasons|الحقول القابلة للمقارنة وأسباب القيم المفقودة
required field completeness by business entity|اكتمال الحقول المطلوبة حسب الكيان
sales by category and evidence|المبيعات حسب الفئة وأدلة التصنيف
product taxonomy review|مراجعة تصنيف الأصناف
customer assignment recommendations|توصيات إسناد العملاء
representative profiles|ملفات المندوبين
representative performance|أداء المندوبين
verified invoice branches|فروع الفواتير المؤكدة
monthly performance and targets|الأداء والأهداف الشهرية
approved customer assignments|تعيينات العملاء المعتمدة
follow-up and collection schedule|جدول المتابعة والتحصيل
operations history|سجل العمليات
customer intelligence|تحليل العملاء
supplier intelligence|تحليل الموردين
inventory and abc analysis|المخزون وتحليل فئات القيمة
merchandise after discount|قيمة البضائع بعد الخصم
full invoice total|إجمالي الفاتورة بالكامل
document payment allocations|دفعات المستند المرتبطة
document open balance|رصيد المستند المفتوح
name|الاسم
checked|تم فحصه
certainty|درجة اليقين
completed at|وقت الاكتمال
unit|الوحدة
before pct|النسبة قبل المعالجة
after pct|النسبة بعد المعالجة
category label|اسم الفئة
orders|الطلبات
reference|المرجع
coverage|التغطية
passed|اجتاز الاختبار
percent|النسبة المئوية
extracted|المستخرج
loaded|المحمّل
duration ms|المدة بالمللي ثانية
definition|التعريف
target|الهدف
collection|مجموعة البيانات
original name|الاسم الأصلي
standardized name|الاسم الموحّد
department|القسم
subcategory label|اسم الفئة الفرعية
origin|الأصل
receipt coverage|تغطية الدفعات
risk count|عدد حالات الخطر
slow count|عدد الأصناف بطيئة الحركة
margin|هامش الربح
risk|الخطر
bounded|ضمن حدود التغطية
period change|تغير الفترة
header residual|فرق تسوية إجمالي الفاتورة
item residual|فرق تسوية البنود
amount only|فاتورة بمبلغ فقط
overpayment|الدفعة الزائدة
treasury effect|الأثر على الخزينة
overlap|تداخل محتمل
unit cost|تكلفة الوحدة
line total|إجمالي البند
purchase id|معرّف مستند الشراء
after quantity|الكمية بعد الحركة
after qty|الكمية بعد الحركة
location|موقع المخزون
location id|معرّف موقع المخزون
mae|متوسط الخطأ المطلق
rmse|الجذر التربيعي لمتوسط مربع الخطأ
wape|نسبة الخطأ المطلق الموزون
bias|الانحياز
test observations|مشاهدات الاختبار
description|الوصف
party|الطرف
affected|السجلات المتأثرة
decision|القرار
proposed corrected value|القيمة المصححة المقترحة
documented count|العدد الموثّق
count matches documented|مطابقة العدد الموثّق
schema fields|حقول المخطط
withheld field observations|القيم المحجوبة
path|المسار
occurrences|مرات الظهور
empty|فارغ
types|أنواع البيانات
nested|متداخل
run id|معرّف التشغيل
source fingerprint|بصمة المصدر
role|الدور
measure|المقياس
layer|الطبقة
applicable|قابل للتطبيق
populated|معبأ
matched|مطابق
violations|المخالفات
source values|قيم المصدر
silver values|قيم الطبقة المنقحة
source minor|مبالغ المصدر بالقروش
silver minor|مبالغ الطبقة المنقحة بالقروش
difference minor|الفرق بالقروش
left name|اسم الطرف الأول
right name|اسم الطرف الثاني
conflicts|التعارضات
alias id|معرّف الاسم البديل
canonical id|المعرّف الأساسي
candidate id|معرّف المرشح
feature|الخاصية التحليلية
formula|المعادلة
missing strategy|معالجة القيم المفقودة
limitations|القيود
leakage|منع تسرب البيانات المستقبلية
schema shapes|أشكال مخطط البيانات
dominant shape records|سجلات الشكل الأكثر شيوعًا
exact copies|النسخ المتطابقة
conflicting ids|المعرّفات المتعارضة
inferred type|نوع البيانات المستنتج
denominator|المقام
present|موجود
absent|غائب
blank|فارغ
empty container|قائمة أو كائن فارغ
missing pct|نسبة البيانات المفقودة
cardinality|عدد القيم الفريدة
singletons|القيم التي ظهرت مرة واحدة
invalid dates|التواريخ غير الصالحة
numeric count|عدد القيم الرقمية
min|الحد الأدنى
max|الحد الأقصى
mean|المتوسط
median|الوسيط
stddev|الانحراف المعياري
truly missing|مفقود فعليًا
invalid|غير صالح
not applicable|غير منطبق
recovered from relationship|مستعاد من علاقة موثقة
unrecoverable financial value|قيمة مالية غير قابلة للاستعادة
id|المعرّف
description only|وصف فقط
reason|السبب
priority|الأولوية
workload|عبء العمل
projected load|عبء العمل المتوقع
branch id|معرّف الفرع
territory|المنطقة
source target|الهدف المسجل بالمصدر
customers served|العملاء الذين تمت خدمتهم
average invoice|متوسط الفاتورة
repeat rate|معدل تكرار الشراء
assigned|مسند
assignment coverage|تغطية الإسناد
due tasks|المهام المستحقة
completion pct|نسبة الإنجاز
month|الشهر
achievement|تحقيق الهدف
approved at|وقت الاعتماد
due|الاستحقاق
occurred at|وقت الحدث
subject|الموضوع
payment followup|متابعة السداد
preferred category|الفئة المفضلة
settlement review|مراجعة التسوية
category count|عدد الفئات
stock state|حالة المخزون
zero locations|مواقع برصيد صفري
negative locations|مواقع برصيد سالب
movement count|عدد الحركات
movement delta|صافي حركة المخزون
movement residuals|فروق تسوية الحركات
invoice frequency|تكرار الفواتير
activity|النشاط
cumulative share|الحصة التراكمية
monetary|القيمة المالية
supplier purchase|شراء من مورد
supplier purchases|مشتريات الموردين
delete party reversal|عكس حركة حذف طرف
edit purchase|تعديل مستند شراء
settlement|تسوية حساب
manual balance|رصيد يدوي
manual balance settlement|تسوية رصيد يدوي
return balance|تسوية رصيد مرتجع
refund|رد مبلغ
addition|إضافة
return|مرتجع
manual product|صنف مسجل يدويًا
account payment|دفعة حساب
cancelled invoice payment|دفعة فاتورة ملغاة
mobile wallet|محفظة إلكترونية
account offsets|مقاصات الحسابات
cycle counts|الجرد الدوري
partner transactions|معاملات الشركاء
partners|الشركاء
return items|بنود المرتجعات
scheduled reports|التقارير المجدولة
stock transfers|تحويلات المخزون
inventory balances|أرصدة المخزون
inventory movements|حركات المخزون
treasury additions|إضافات الخزينة
notifications|الإشعارات
audit|سجل التدقيق
settings|الإعدادات
users|المستخدمون
bronze|طبقة المصدر
silver|الطبقة المنقحة
gold|الطبقة التحليلية
bronze / المصدر|طبقة المصدر
silver / المنقحة|الطبقة المنقحة
attributed / موثقة|إسناد موثّق
dim customer|بُعد العملاء
dim product|بُعد الأصناف
dim supplier|بُعد الموردين
dim branch|بُعد الفروع
dim sales representative|بُعد المندوبين
dim date|بُعد التواريخ
dim payment method|بُعد وسائل الدفع
dim category|بُعد الفئات
fact invoice headers|جدول حقائق الفواتير
fact sales|جدول حقائق المبيعات
fact supplier purchases|جدول حقائق المشتريات
fact purchase lines|جدول حقائق بنود الشراء
fact inventory movements|جدول حقائق حركات المخزون
fact inventory snapshot|جدول حقائق أرصدة المخزون
fact returns|جدول حقائق المرتجعات
fact return lines|جدول حقائق بنود المرتجعات
fact expenses|جدول حقائق المصروفات
fact ledger|جدول حقائق دفتر الأستاذ
fact approvals|جدول حقائق الاعتمادات
fact treasury additions|جدول حقائق إضافات الخزينة
v invoice reconciliation|عرض تسوية الفواتير
embellishments|إكسسوارات الزينة
textiles|أقمشة وزينة
craft materials|خامات الأشغال اليدوية
tools|أدوات ومواد لاصقة
packaging|تغليف
fasteners|مستلزمات الإغلاق
needs description|وصف يحتاج توضيح
mixed merchandise|بند مختلط الفئات
non itemized description|بند إجمالي دون تفصيل
unusual amount|قيمة غير معتادة
high discount|خصم مرتفع
invoice value|قيمة الفاتورة
stock zero recorded stock|رصيد مخزون صفري
invoice outlier model|إشارة فاتورة غير معتادة
invoice overpayment|دفعة فاتورة زائدة
missing invoice cost|تكلفة بيع غير متاحة
sales shift|تغير حركة المبيعات
deterministic rule|قاعدة تحقق محددة
modified z / mad|المقياس المعياري المعدل بالانحراف المطلق عن الوسيط
median absolute deviation|الانحراف المطلق عن الوسيط
moving average (5 observations)|متوسط متحرك لخمس مشاهدات
observed-window comparison|مقارنة الفترات المرصودة
discount of at least 20%|خصم بنسبة عشرين بالمئة أو أكثر
rule matched|تحققت القاعدة
statistical signal|إشارة إحصائية
exploratory model signal|إشارة استكشافية من النموذج
monitoring signal|إشارة متابعة
finance / sales|المالية والمبيعات
inventory control|رقابة المخزون
money|مبلغ مالي
code|رمز
date|التاريخ
view|عرض تحليلي
bool|قيمة منطقية
table|جدول
str|نص
int|عدد صحيح
decimal|عدد عشري
list|قائمة
dict|كائن
nonetype|قيمة خالية
decimal egp|مبلغ عشري بالجنيه المصري
category id|معرّف الفئة
decimal quantity|كمية عشرية
requires human review|يتطلب مراجعة بشرية
informational|معلومة
automatically correctable|قابل للتصحيح الآلي
critical financial inconsistency|تعارض مالي حرج
auto applied|تم التطبيق آليًا
curated|منقح
metadata only|بيانات وصفية فقط
private exact json and file hashes|نسخة المصدر الخاصة وبصمات الملفات
governed business tables and field lineage|جداول الأعمال المنقحة وتتبع الحقول
persisted analytical rows plus warehouse facts and dimensions|الصفوف التحليلية وحقائق المستودع وأبعاده
completeness|الاكتمال
referential integrity|سلامة العلاقات
uniqueness|عدم التكرار
validity|الصلاحية
validate|التحقق
transform|التحويل
rule signal|إشارة قاعدة تحقق
recency|حداثة الشراء
frequency|تكرار الشراء
repeat|تكرار
average basket|متوسط السلة
average line count|متوسط عدد البنود
open balance|الرصيد المفتوح
supplier share|حصة المورد
purchase frequency|تكرار الشراء
movement delta|صافي حركة المخزون
rep workload|عبء عمل المندوب
observed daily sales|المبيعات اليومية المرصودة
unobserved|غير مرصود
recorded reference cost|التكلفة المرجعية المسجلة
ornaments|أشكال للزينة
decorative shapes|أشكال للزينة
ribbon|أشرطة
floral|زهور
decorative flowers|زهور للزينة
stones|فصوص
decorative stones|فصوص للزينة
beads|خرز
beads & pearls|خرز ولولي
chain|سلاسل
decorative chain|سلاسل للزينة
bags|أكياس
bags & wrapping|أكياس وتغليف
adhesive|مواد لاصقة
glue & applicators|مواد وأدوات اللصق
sheer|أقمشة شفافة
tulle & organza|تل وأورجانزا
snaps|كبس وأزرار
snaps & buttons|كبس وأزرار
cutting|أدوات قص
scissors|مقصات
wood|خشب
wood craft components|مكونات خشبية للأشغال
film|أغشية
decorative film|أغشية للزينة
boxes|علب
gift boxes|علب هدايا
lace|دانتيل
lace & braid|دانتيل وضفائر
resin|راتنج
resin & acrylic|راتنج وأكريليك
sewing tools|أدوات خياطة
needles & pliers|إبر وزراديات
findings|وصلات الإكسسوارات
rings & clips|حلقات ومشابك
thread|خيوط
fringe|شراشيب
fringe & tassels|شراشيب وشرابات
sequins|ترتر
sequins & glitter|ترتر ولمعان
woven|منسوجات
woven craft trims|أشرطة منسوجة للأشغال
wire|أسلاك
craft wire|أسلاك للأشغال
foam|فوم
foam sheets & shapes|ألواح وأشكال فوم
zips|سوست
zippers|سوست
fans|مراوح يدوية
hand fans|مراوح يدوية
measuring|أدوات قياس
measuring tools|أدوات قياس
elastic|أشرطة مطاطية
velvet|قطيفة
velvet & plush trims|قطيفة وكلف ناعمة
spacers|فواصل للزينة
craft spacers|فواصل للأشغال
printing supplies|مستلزمات الطباعة
craft frames & mirrors|إطارات ومرايا للأشغال
interfacing|بطانة تقوية
product id|معرّف الصنف
branch id|معرّف الفرع
invoice id|معرّف الفاتورة
supplier id|معرّف المورد
customer id|معرّف العميل
account party id|معرّف طرف الحساب
account party type|نوع طرف الحساب
party id|معرّف الطرف
party type|نوع الطرف
invoice number|رقم الفاتورة
unit price|سعر الوحدة
created date|تاريخ الإنشاء
created at|وقت الإنشاء
created by|منشئ السجل
created by id|معرّف منشئ السجل
updated at|وقت التحديث
updated by|محدّث السجل
recorded by|مسجل العملية
recorded by id|معرّف مسجل العملية
requested by|مقدم الطلب
currency|العملة
store|المجموعة
notes|ملاحظات
phone|رقم الهاتف
phones|أرقام الهواتف
address|العنوان
addresses|العناوين
detail|التفاصيل
archived|مؤرشف
track stock|تتبع المخزون
subtotal|المجموع الفرعي
total|الإجمالي
difference|الفرق
due date|تاريخ الاستحقاق
version|الإصدار
versions|الإصدارات السابقة
manual|يدوي
restock|إعادة للمخزون
receipt number|رقم الإيصال
sales rep id|معرّف مندوب البيع
sales id|معرّف المندوب
sales name|اسم المندوب المسجل
return id|معرّف المرتجع
shipping|الشحن
return profit adjustment|تسوية ربح المرتجع
original price|السعر الأصلي
snapshot|اللقطة
snapshot subtotal|المجموع الفرعي للقطة
snapshot discount|خصم اللقطة
snapshot total|إجمالي اللقطة
snapshot shipping|شحن اللقطة
returned cost|تكلفة المرتجع
replacement cost|تكلفة البديل
cash amount|المبلغ النقدي
email|البريد الإلكتروني
cancelled at|وقت الإلغاء
cancelled by|ملغي السجل
cancelled date|تاريخ الإلغاء
customer name|اسم العميل
supplier name|اسم المورد
items|البنود
qty|الكمية
by|بواسطة
at|الوقت
is draft|حالة المسودة
payload|محتوى السجل
cost price|سعر التكلفة
price override reason|سبب تعديل السعر
delta|الفرق
amount only|مبلغ فقط
customer phone|هاتف العميل
discount reason|سبب الخصم
is supplier importer|المورد من المستوردين
proofs|المستندات الداعمة
shipping address|عنوان الشحن
shipping cost|تكلفة الشحن
shipping required|الشحن مطلوب
shipping status|حالة الشحن
stock applied|تم تطبيق حركة المخزون
source name|اسم المصدر
operator|مسجل العملية
`;

const definitions = `
Subtotal less invoice discount on valid customer invoices. Product filters allocate discounts only on line-reconciled invoices.|المجموع الفرعي ناقص خصم الفاتورة للعملاء. يوزع الخصم على الأصناف عند تسوية البنود مع الفاتورة.
Count of eligible current customer invoice headers in scope.|عدد فواتير العملاء الحالية المؤهلة في النطاق.
Positive invoice total less linked invoice receipts. Statement settlements or return cash are not inferred.|إجمالي الفاتورة ناقص المقبوضات المرتبطة، للأرصدة الموجبة. تحتاج تسويات الحسابات والمرتجعات النقدية إلى أدلة.
Latest recorded quantities multiplied by positive product master cost. A reference estimate, separate from booked cost.|آخر كمية مسجلة مضروبة في التكلفة المرجعية الموجبة للصنف. هذه قيمة مرجعية للمخزون.
Customer merchandise revenue less supportable customer return adjustment.|إيرادات بضائع العملاء ناقص تسويات المرتجعات المؤيدة.
Customer merchandise revenue divided by recorded eligible customer orders.|إيرادات بضائع العملاء مقسومة على عدد طلبات العملاء المؤهلة.
Positive observed line quantities. Amount-only sales have no units.|كميات البنود الموجبة المرصودة. الفواتير المسجلة بمبلغ فقط لا تتضمن وحدات.
Gross profit on merchandise revenue is displayed only with complete recorded transaction cost coverage.|تحتاج نسبة الربح الإجمالي إلى تغطية كاملة لتكلفة البيع المسجلة.
Customer IDs resolved to the customer master and present in scoped valid sales.|معرّفات العملاء المطابقة لسجل العملاء ولديها مبيعات صالحة في النطاق.
Eligible supplier purchase headers, or scoped purchase lines when product selected.|إجماليات مستندات شراء الموردين المؤهلة، أو قيمة البنود عند تصفية الأصناف.
Reported returned item value across linked account types, separate from cash refund.|قيمة البضاعة المرتجعة المسجلة حسب طرف الحساب، مع فصل الأثر النقدي.
Eligible merchandise invoice activity on supplier or importer accounts, shown as a distinct account flow.|قيمة مستندات البضائع المؤهلة المسجلة على حسابات الموردين والمستوردين، ضمن حركة حساب مستقلة.
Sum of scoped invoice merchandise subtotals before invoice-level discounts.|مجموع قيم البضائع في النطاق قبل خصومات الفواتير.
Top five exact item descriptions as a share of customer merchandise revenue, including amount-only sales in the denominator.|حصة أعلى خمسة أوصاف للأصناف من إيرادات بضائع العملاء، شاملة الفواتير ذات المبالغ فقط في المقام.
Eligible customer invoice subtotal less discount.|المجموع الفرعي لفواتير العملاء المؤهلة ناقص الخصم.
Eligible customer invoice merchandise less supportable linked customer return merchandise adjustment.|قيمة بضائع فواتير العملاء المؤهلة بعد تسوية المرتجعات المرتبطة والمؤيدة.
Eligible linked customer invoice receipt amounts. Cash movements and ledger settlements are separate.|المقبوضات المرتبطة بفواتير العملاء المؤهلة. حركات الخزينة وتسويات دفتر الأستاذ مستقلة.
Positive customer invoice bill less linked recorded receipts, before unreconciled ledger postings.|الرصيد الموجب لفاتورة العميل بعد خصم المقبوضات المرتبطة وقبل تسويات دفتر الأستاذ.
Customer merchandise with positive transaction-level recorded cost divided by customer merchandise revenue.|قيمة بضائع العملاء ذات تكلفة بيع مسجلة موجبة مقسومة على إجمالي إيرادات البضائع.
Invoice-level discounts on eligible customer merchandise.|خصومات الفواتير على بضائع العملاء المؤهلة.
Recorded cost restricted to costed eligible customer lines. Full COGS remains unavailable when coverage is incomplete.|تكلفة البيع المسجلة للبنود المؤهلة والمتاحة تكلفتها. يلزم اكتمال التغطية لحساب التكلفة الكلية.
Net revenue less recorded costs on costed customer lines. Profit for the remaining lines is unavailable.|صافي الإيراد ناقص التكلفة المسجلة للبنود المتاحة تكلفتها. ربح البنود الأخرى غير متاح.
Available only with complete recorded sale cost coverage.|يتاح عند اكتمال تغطية تكلفة البيع المسجلة.
Open purchase document amount after linked payments. Supplier liabilities cannot be certified without reconciling ledger accounts.|رصيد مستندات الشراء المفتوحة بعد الدفعات المرتبطة. تتطلب التزامات الموردين تسوية دفتر الأستاذ.
Recorded expense amounts filtered by date and verified expense branch where assigned.|المصروفات المسجلة حسب التاريخ والفرع المؤكد عند توفره.
Signed ledger treasury-effect field, shown on its own source basis.|الأثر المسجل على الخزينة في دفتر الأستاذ وفق إشارته وأساسه الأصلي.
Current cancelled and void invoice totals excluded from eligible activity.|إجماليات الفواتير الملغاة والباطلة المستبعدة من النشاط المؤهل.
Customer IDs matched to the master and recorded eligible purchases.|معرّفات العملاء المطابقة للسجل ولديها عمليات شراء مؤهلة مسجلة.
Customers with at least two eligible purchase invoices.|العملاء الذين لديهم فاتورتان مؤهلتان على الأقل.
Customer cohorts with risk or inactivity signals.|شرائح العملاء التي تظهر عليها مؤشرات ضعف النشاط أو التوقف.
Top five identified customer contributions divided by attributed revenue.|إيرادات أعلى خمسة عملاء محددين مقسومة على الإيراد المسند للعملاء.
Eligible supplier expenditure from purchase documents.|قيمة المشتريات المؤهلة من مستندات الشراء.
Suppliers and importers with a purchase in scope.|الموردون والمستوردون الذين لديهم مستند شراء داخل النطاق.
Top three purchase parties' share of eligible expenditure.|حصة أعلى ثلاثة أطراف شراء من قيمة المشتريات المؤهلة.
Payments allocated directly to current supplier purchase documents. Ledger settlements are excluded.|الدفعات المخصصة مباشرة لمستندات شراء الموردين الحالية، دون تسويات دفتر الأستاذ.
Sum of latest reported units across identifiable product-location balances.|مجموع أحدث الكميات المسجلة حسب الصنف وموقع المخزون.
Yield from quantity × positive master reference unit cost. No transaction valuation method is implied.|الكمية مضروبة في تكلفة الوحدة المرجعية الموجبة. لا تمثل تقييمًا محاسبيًا للحركات.
Products with zero quantity in the available snapshot.|الأصناف ذات الرصيد الصفري في اللقطة المتاحة.
Stock products with verified sales link and at least seven observed selected sales dates.|أصناف مخزون مرتبطة بمبيعات موثقة ويغطيها سبعة أيام بيع مرصودة على الأقل.
Selected by chronological holdout MAE against a naïve baseline.|اختيرت الطريقة بمقارنة متوسط الخطأ المطلق زمنيًا مع خط أساس بسيط.
Customer sales dates with observed merchandise values.|تواريخ مبيعات العملاء التي تتوفر لها قيم بضائع مرصودة.
Later held-out observations evaluated with rolling-origin evaluation.|المشاهدات اللاحقة التي استُخدمت في التحقق الزمني المتدرج.
Estimated next observed sales day merchandise, conditional on activity being observed.|تقدير قيمة البضائع ليوم البيع المرصود التالي، بشرط وجود نشاط مرصود.
Signals requiring review or follow-up.|الإشارات التي تحتاج إلى مراجعة أو متابعة.
Active signals ranked high or critical.|الإشارات النشطة ذات الخطورة المرتفعة أو الحرجة.
Signals explicitly resolved by a reviewer.|الإشارات التي أكد المراجع معالجتها.
Source records inspected across discovered stores.|سجلات المصدر المفحوصة في جميع المجموعات المكتشفة.
Populated required values divided by tested required values.|القيم المطلوبة المعبأة مقسومة على القيم المطلوبة المفحوصة.
Passed rule evaluations divided by applicable validity checks.|اختبارات الصلاحية الناجحة مقسومة على الاختبارات المنطبقة.
Unique identifier checks passed divided by identifier checks.|اختبارات عدم تكرار المعرّفات الناجحة مقسومة على جميع اختباراتها.
Resolved relationship references divided by tested populated references.|مراجع العلاقات المطابقة مقسومة على المراجع المعبأة المفحوصة.
Issues still requiring an explicit owner decision.|المشكلات التي تحتاج إلى قرار صريح من المسؤول.
Warehouse records loaded on the last successful run.|سجلات المستودع المحمّلة في آخر تشغيل ناجح.
Rows rejected during the last successful warehouse run.|الصفوف المرفوضة خلال آخر تشغيل ناجح للمستودع.
Measured duration of the last warehouse execution.|المدة المقاسة لآخر تشغيل للمستودع.
The scheduler is active only with a recent live heartbeat.|يُعد المجدول نشطًا عند ظهور إشارة تشغيل حديثة.
Inspectable curated tables.|الجداول المنقحة المتاحة للفحص.
Inspectable analytical SQL views.|طرق العرض التحليلية المتاحة للفحص.
Original top-level records|سجلات المصدر الرئيسية
Includes extracted child tables|تشمل الجداول الفرعية المستخرجة
Matched field denominator|مقام الحقول المطابقة
Names or business identifiers; a review signal|أسماء أو معرّفات الأعمال تشير إلى حالة تحتاج مراجعة
Multiple methods can flag the same source record|قد تشير عدة طرق إلى السجل نفسه
Human-confirmed reviews|مراجعات مؤكدة بشريًا
Provisional and approved categories|الفئات المبدئية والمعتمدة
Ambiguous or unsupported terms|أوصاف ملتبسة أو غير مدعومة
Classified catalog products / all catalog products|نسبة الأصناف المصنفة من إجمالي الكتالوج
Active operational profiles|ملفات التشغيل النشطة
Eligible invoices with verified source-key links|الفواتير المؤهلة ذات الإسناد الموثق
Eligible historical invoices with unverified attribution|فواتير تاريخية مؤهلة تحتاج توثيق الإسناد
Current customer assignments requiring approval or reassignment|تعيينات العملاء الحالية التي تحتاج اعتمادًا أو تعديلًا
Customers with at least two eligible invoices / supported customers|نسبة العملاء ذوي فاتورتين مؤهلتين على الأقل
Overdue recorded document evidence|مستندات مسجلة تجاوزت تاريخ الاستحقاق
Coverage gaps in supplier settlements|فجوات أدلة تسويات الموردين
Zero observed stock in scope|أرصدة صفرية مسجلة في النطاق
Verify purchase linkage before classifying.|تحقق من ارتباط المشتريات قبل التصنيف.
Review recorded product preferences before planning a follow-up offer.|راجع تفضيلات الأصناف المسجلة قبل اقتراح عرض متابعة.
Maintain service priority and monitor concentration.|حافظ على أولوية الخدمة وراقب تركز المبيعات.
Schedule a first post-purchase service follow-up through an approved channel.|حدد متابعة أولى لخدمة ما بعد الشراء عبر قناة معتمدة.
Offer relevant replenishment or service reminders based on recorded purchases.|اقترح تذكيرات مناسبة بالتوريد أو الخدمة حسب المشتريات المسجلة.
Review documents and external settlement allocation.|راجع المستندات وتخصيص التسويات الخارجية.
Prioritize account stewardship.|أعطِ أولوية لمتابعة حساب العميل.
Verify customer and invoice linkage.|تحقق من ربط العميل بالفاتورة.
Review the next observed purchasing period.|راجع فترة الشراء المرصودة التالية.
Review the recorded discount authorization.|راجع اعتماد الخصم المسجل.
Verify source context and posting terms.|تحقق من سياق المصدر وشروط تسجيل القيد.
Review comparable cost records before renegotiation.|راجع سجلات التكلفة القابلة للمقارنة قبل إعادة التفاوض.
Compare with original invoice and commercial terms.|قارن بالفاتورة الأصلية والشروط التجارية.
Inspect invoice context and underlying documents.|افحص سياق الفاتورة والمستندات المؤيدة.
Verify stock on hand before making a replenishment or liquidation decision.|تحقق من المخزون الفعلي قبل قرار التوريد أو التصفية.
Reconcile the payment records and check whether an adjustment exists.|طابق سجلات السداد وتحقق من وجود تسوية.
Capture historically valid line costs and verify SKU attribution before calculating margin.|وثّق تكلفة البنود التاريخية وتحقق من ربط الأصناف قبل حساب الهامش.
Review invoice volume, product mix and activity coverage before attributing the change.|راجع حجم الفواتير وتشكيلة المنتجات وتغطية النشاط قبل تحديد سبب التغير.
A manual line does not have a governed product master link. Retained at line-description grain.|البند اليدوي دون رابط مؤكد بسجل الأصناف. احتُفظ به حسب وصف البند.
Recorded cost is missing or zero and is unavailable for profit calculations.|التكلفة المسجلة مفقودة أو صفرية، ولذلك لا تدخل في حساب الربح.
Branch attribution is missing. The row is retained in the unassigned group.|إسناد الفرع مفقود، والسجل ضمن المجموعة غير المسندة.
Harmless Unicode, whitespace or formatting normalization was applied to the curated layer.|تم توحيد الترميز والمسافات أو التنسيق في الطبقة المنقحة.
The source snapshot has an amount-only invoice. There are no product lines to reconcile.|تحتوي اللقطة على فاتورة بمبلغ فقط، دون بنود أصناف قابلة للتسوية.
Source store is empty.|مجموعة المصدر فارغة.
An invoice has the same party, date, amount, and line signature as another invoice. Both are retained for review.|فاتورة تتطابق مع فاتورة أخرى في الطرف والتاريخ والمبلغ وتكوين البنود. احتُفظ بالاثنتين للمراجعة.
Unusual value in the observed cohort.|قيمة غير معتادة في المجموعة المرصودة.
`;

const technicalTerms = `
ms|مللي ثانية
text|نص
finance|المالية
actual|القيمة الفعلية
duration|المدة
share|الحصة
label|الوصف
step|الخطوة
monthly|شهريًا
category sales|مبيعات الفئات
customer visits|زيارات العملاء
none type|قيمة مفقودة
nonetype|قيمة مفقودة
str|نص
stock|المخزون
product mix|تشكيلة المنتجات
partner invoices|فواتير الموردين والمستوردين
payments|الدفعات
reconciliation|التسوية والمطابقة
models|النماذج
history|السجل التاريخي
backtest|الاختبار التاريخي
forecast|التنبؤ
alerts|التنبيهات
invoice review queue|قائمة مراجعة الفواتير
sources|المصادر
issues|المشكلات
runs|عمليات التشغيل
tables|الجداول
layers|طبقات البيانات
lineage|مسار البيانات
table quality|جودة الجداول
entity candidates|الكيانات المرشحة للمطابقة
anomalies|القيم غير المعتادة
catalog taxonomy|تصنيف دليل الأصناف
unclassified products|الأصناف غير المصنفة
profiles|ملفات البيانات
rep performance|أداء المندوبين
gold customers|بيانات العملاء التحليلية
gold suppliers|بيانات الموردين التحليلية
gold inventory|بيانات المخزون التحليلية
line|خطي
bar|شريطي
advance|سلفة
operational assignments|الإسنادات التشغيلية
insta pay|إنستاباي
ccb|سي سي بي
returned value|قيمة المرتجع
replacement value|قيمة الاستبدال
cash effect|الأثر النقدي
profit effect|الأثر على الربح
kind|الفئة
type|النوع
action|الإجراء
entity|الكيان
segment|الشريحة
payment method|طريقة الدفع
invoice date|تاريخ الفاتورة
method|الطريقة
party name|اسم الطرف
recorded at|وقت التسجيل
source id|معرّف المصدر
is read|تمت القراءة
tone|طابع التنبيه
low stock|مخزون منخفض
needs setup|يحتاج إلى إعداد
sale price|سعر البيع
replacement items|بنود الاستبدال
returned items|بنود المرتجع
restock|إعادة للمخزون
targets|الأهداف
disabled in|موضع التعطيل
done|تم
enabled|مفعّل
footer|التذييل
key|المفتاح
creator|منشئ السجل
by|بواسطة
created by id|معرّف منشئ السجل
age|العمر
full name|الاسم الكامل
gmail|البريد الإلكتروني
password hash|بصمة كلمة المرور
recorded sales name|اسم موظف البيع المسجل
tax|الضريبة
snapshot status|حالة اللقطة
snapshot item count|عدد بنود اللقطة
snapshot payment count|عدد دفعات اللقطة
purchase number|رقم مستند الشراء
line key|مفتاح البند
debit|مدين
credit|دائن
recorded date|تاريخ التسجيل
recorded by|سجّله
recorded by id|معرّف مسجل السجل
variant numbers|أرقام المتغيرات
sku, variant numbers|رمز الصنف وأرقام المتغيرات
<value withheld>|القيمة محجوبة
abosetta_project.zip|ملف النسخة الاحتياطية
check stock and replenishment|راجع المخزون واحتياجات التوريد
investigate the recorded invoice signal|تحقق من المؤشر المسجل في الفاتورة
Verify physical count. Estimated quantities use verified demand and assumed lead time.|تحقق من الجرد الفعلي. تستند الكميات المقدرة إلى الطلب الموثق والمدة المفترضة للتوريد.
Confirm against the source documents before authorizing action.|طابق مع المستندات الأصلية قبل اعتماد الإجراء.
Invoice payments exceed the invoice header total. Timing, reversal and posting scope require review.|دفعات الفاتورة تتجاوز إجماليها. يلزم مراجعة التوقيت والقيود العكسية ونطاق التسجيل.
No eligible priced invoices in scope.|لا توجد فواتير مؤهلة بقيم معلومة ضمن النطاق.
Days since the latest eligible customer purchase|عدد الأيام منذ آخر شراء مؤهل للعميل
Eligible customer invoice count with known net merchandise|عدد فواتير العميل المؤهلة بقيمة بضائع صافية معلومة
Observed net merchandise before return adjustments|صافي قيمة البضائع المسجلة قبل تسويات المرتجعات
At least two supported customer invoices|فاتورتان موثقتان للعميل على الأقل
Mean observed customer invoice merchandise|متوسط قيمة بضائع فاتورة العميل المرصودة
Mean priced-cohort itemized lines per invoice|متوسط عدد البنود المفصلة في الفاتورة ذات القيمة المعلومة
Reported document residual on invoices with recorded receipts|الرصيد المسجل للفواتير ذات التحصيلات الموثقة
Category with largest observed positive allocated line total|الفئة الأعلى في قيمة البنود الموجبة المخصصة لها
Observed share of eligible purchase expenditure|حصة قيمة المشتريات المؤهلة
Count of eligible priced purchase documents|عدد مستندات الشراء المؤهلة بقيمة معلومة
Positive quantity valued at recorded snapshot or catalog unit cost|الكمية الموجبة مقيمة بتكلفة الوحدة المسجلة في اللقطة أو الدليل
Sum of recorded stock movements by product|مجموع حركات المخزون المسجلة لكل صنف
Current active customer assignments per profile|إسنادات العملاء النشطة الحالية لكل ملف
Observed customer merchandise sales by sale date|مبيعات بضائع العملاء المرصودة حسب تاريخ البيع
as of − max(invoice date)|تاريخ التحليل − أحدث تاريخ فاتورة
count(invoice IDs)|عدد معرّفات الفواتير
sum(subtotal − discount)|مجموع (الإجمالي الفرعي − الخصم)
itemized line count / itemized invoice count|عدد البنود المفصلة ÷ عدد الفواتير المفصلة
sum(max(0, billed − receipts))|مجموع الأرصدة الموجبة (المفوتر − المحصل)
argmax(category net)|الفئة صاحبة أعلى صافي قيمة
supplier total / scoped observed total|إجمالي المورد ÷ الإجمالي المرصود ضمن النطاق
count(purchase IDs)|عدد معرّفات مستندات الشراء
sum(quantity × positive unit cost)|مجموع (الكمية × تكلفة الوحدة الموجبة)
sum(recorded signed deltas)|مجموع التغيرات المسجلة بإشارتها
sum(subtotal − discount) by date|مجموع (الإجمالي الفرعي − الخصم) حسب التاريخ
null without history|غير متاح عند غياب السجل التاريخي
zero observed invoices for known master|صفر فواتير مرصودة للكيان المعروف
null without priced documents|غير متاح دون مستندات ذات قيمة معلومة
null without eligible history|غير متاح عند غياب سجل مؤهل
null when frequency is zero|غير متاح إذا كان التكرار صفرًا
null without itemized invoices|غير متاح دون فواتير مفصلة
null without recorded receipt evidence|غير متاح دون دليل تحصيل مسجل
null when unclassified|غير متاح عند غياب التصنيف
null when denominator is zero|غير متاح إذا كان المقام صفرًا
zero observed for a known master|صفر مشاهدات للكيان المعروف
null without complete positive-cost coverage per product|غير متاح دون تغطية كاملة لتكلفة الصنف الموجبة
null without known movement amounts|غير متاح دون كميات حركة معلومة
zero observed assignments|صفر إسنادات مرصودة
omit unobserved days|تجاوز الأيام غير المرصودة
Backup end date in historical view|تاريخ نهاية النسخة الاحتياطية في العرض التاريخي
Source coverage only|في حدود تغطية المصدر
Separate from billed and paid|مستقل عن المبالغ المفوترة والمسجلة كمدفوعة
Observed repeat behavior|سلوك الشراء المتكرر المرصود
Invoice grain|على مستوى الفاتورة
Amount-only invoices excluded|تُستبعد الفواتير التي تحتوي على مبلغ فقط
Outside settlements may exist|قد توجد تسويات خارج المستند
Identifies descriptions independently of SKU joins|يحدد الأوصاف بصورة مستقلة عن روابط أكواد الأصناف
Captured purchases only|المشتريات المسجلة فقط
Reference value, accounting valuation unverified|قيمة مرجعية، والتقييم المحاسبي غير مؤكد
No opening balance or missing events inferred|لا يُستنتج الرصيد الافتتاحي أو الحركات المفقودة
Operational coverage only|التغطية التشغيلية فقط
Unobserved days are missing|الأيام غير المرصودة مفقودة
Fit and query through the prediction cutoff|التدريب والاستعلام حتى تاريخ حد التنبؤ
Use only available invoices as of cutoff|استخدام الفواتير المتاحة حتى التاريخ المحدد
Use data available at cutoff|استخدام البيانات المتاحة حتى التاريخ المحدد
Future invoices excluded|تُستبعد الفواتير المستقبلية
Use version known at cutoff|استخدام الإصدار المعروف حتى التاريخ المحدد
Payment date must be at or before cutoff|تاريخ الدفع يجب أن يسبق التاريخ المحدد أو يوافقه
Freeze classification policy at prediction cutoff|تثبيت سياسة التصنيف عند حد التنبؤ
Freeze cohort through cutoff|تثبيت المجموعة حتى التاريخ المحدد
Use the time-aligned snapshot only|استخدام اللقطة المطابقة زمنيًا فقط
Freeze events through cutoff|تثبيت الأحداث حتى التاريخ المحدد
Historical analysis needs event-time assignments|التحليل التاريخي يتطلب إسنادات وقت الحدث
Chronological evaluation uses prior observed days|يعتمد التقييم الزمني على الأيام المرصودة السابقة
One approval record without requester, title or payload|سجل اعتماد دون طالب أو عنوان أو محتوى
One source branch|فرع واحد من المصدر
One source product category|فئة أصناف واحدة من المصدر
One source customer|عميل واحد من المصدر
One expense posting|قيد مصروف واحد
One product-location balance snapshot|لقطة رصيد صنف في موقع واحد
One current invoice line at the source array position|بند فاتورة حالي حسب ترتيبه في المصدر
One payment in the current invoice payment array|دفعة واحدة ضمن دفعات الفاتورة الحالية
One historical invoice version, with summary fields only|إصدار فاتورة تاريخي يحتوي على حقول الملخص فقط
One current invoice header, including cancelled records|سجل فاتورة حالي يشمل الفواتير الملغاة
One ledger posting, separate from invoice payments|قيد دفتر واحد مستقل عن دفعات الفواتير
One recorded movement at a product/location|حركة مسجلة لصنف في موقع محدد
One source product|صنف واحد من المصدر
One purchase line at the source array position|بند شراء واحد حسب ترتيبه في المصدر
One payment in the current purchase payment array|دفعة واحدة ضمن دفعات الشراء الحالية
One current supplier purchase header, including cancelled records|سجل شراء مورد حالي يشمل المستندات الملغاة
One returned or replacement line at the source array position|بند مرتجع أو استبدال حسب ترتيبه في المصدر
One return or exchange record|سجل مرتجع أو استبدال واحد
One source sales representative|مندوب مبيعات واحد من المصدر
One source supplier or importer|مورد أو مستورد واحد من المصدر
One documented treasury addition|إضافة خزينة موثقة واحدة
One date observed in an allowlisted event table|تاريخ واحد مرصود في جدول أحداث معتمد
One observed payment method across invoices, purchases, expenses and ledger|طريقة دفع مرصودة عبر الفواتير والمشتريات والمصروفات والدفتر
One recorded category plus a synthetic Unclassified member|فئة مسجلة مع فئة إضافية للمواد غير المصنفة
One current invoice header with independent line and payment aggregates|فاتورة حالية مع تجميع مستقل للبنود والدفعات
Read and fingerprint authorized backup|قراءة النسخة الاحتياطية المعتمدة وحساب بصمتها
Discover source and flatten allowlisted nested records|اكتشاف المصدر وتسطيح السجلات المتداخلة المعتمدة
Apply documented rules and quarantine invalid material|تطبيق القواعد الموثقة وعزل البيانات غير الصالحة
Normalize types and sanitize fields|توحيد الأنواع وتنقية الحقول
Refresh curated tables transactionally|تحديث الجداول المنقحة ضمن معاملة متكاملة
Read current sanitized analytical tables|قراءة الجداول التحليلية الحالية المنقحة
`;

const normalize = value => String(value).replace(/([a-z\d])([A-Z])/g, '$1 $2').replaceAll('_', ' ').replace(/\s+/g, ' ').trim().toLowerCase();

export function normalizeTerm(value) {
  return normalize(value);
}

export const translatedTerms = Object.fromEntries(
  (terminology + definitions + technicalTerms).trim().split('\n').filter(Boolean).map(line => {
    const divider = line.indexOf('|');
    return [normalize(line.slice(0, divider)), line.slice(divider + 1)];
  })
);
