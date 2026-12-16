# معمارية أبو ستة ٣٦٠

تعمل الواجهة والخدمة على عنوان حلقة محلية واحد. تحفظ طبقة المصدر النسخة الأصلية ببصمة، وتسوّي الطبقة المنقحة السجلات وتخزّن أدلة التحويل، وتستخدم طبقة التحليل عروضًا جداول أبعاد وحقائق ومقاييس مشتركة. تعمل قرارات التشغيل في قاعدة منفصلة وتستخدم بصمة المصدر ومراجعة متزامنة.

```mermaid
flowchart TD
    A["نسخة المصدر المعتمدة"] --> B["حفظ البايتات والبصمة"]
    B --> C["تحقق وتوحيد وحجر"]
    C --> D["مستودع السجلات المنقحة"]
    D --> E["الحقائق والأبعاد ومقاييس الأعمال"]
    E --> F["خدمة التقارير والأدلة"]
    F --> G["الرئيسية والمتجر والكتالوج والمساعد"]
    H["مراجعات بشرية وتاريخ القرارات"] --> F
```

```mermaid
erDiagram
    BRANCH ||--o{ INVOICE : verified_branch
    CUSTOMER ||--o{ INVOICE : customer_account
    INVOICE ||--o{ INVOICE_ITEM : parent
    INVOICE ||--o{ INVOICE_PAYMENT : allocation
    INVOICE ||--o{ RETURN : parent
    PRODUCT ||--o{ INVOICE_ITEM : verified_item
    PRODUCT ||--o{ INVENTORY_BALANCE : product
    SUPPLIER ||--o{ PURCHASE : supplier
    PURCHASE ||--o{ PURCHASE_ITEM : parent
    PURCHASE ||--o{ PURCHASE_PAYMENT : allocation
    CATEGORY ||--o{ PRODUCT : classification
```

تمثل العلاقات منطق التحليل. السجلات ناقصة العلاقة تظل قابلة للتتبع، وتُستبعد من إسناد مؤكد حيث يلزم. تدعم الخدمة إيصال بيانات مع نسخة وتاريخ ورقابة أهلية. تنفّذ المعالجة تحويل اللقطة كاملة للتحقق من العلاقات، وتحدّث صفوف التخزين التي تغيّرت فقط.
