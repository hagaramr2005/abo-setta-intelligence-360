# Warehouse schema

~~~mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_INVOICES : customer_scope
    DIM_BRANCH ||--o{ FACT_INVOICES : attributed_branch
    DIM_DATE ||--o{ FACT_INVOICES : invoice_date
    FACT_INVOICES ||--o{ FACT_SALES : header_to_lines
    FACT_INVOICES ||--o{ FACT_INVOICE_PAYMENTS : header_to_payments
    FACT_INVOICES ||--o{ FACT_RETURNS : recorded_invoice
    DIM_PRODUCT ||--o{ FACT_SALES : when_product_matches
    DIM_PRODUCT ||--o{ FACT_INVENTORY_SNAPSHOT : stock_product
    DIM_PRODUCT ||--o{ FACT_INVENTORY_MOVEMENTS : moved_product
    DIM_SUPPLIER ||--o{ FACT_SUPPLIER_PURCHASES : recorded_vendor
~~~

The invoice header is one source invoice. Sales facts are one line per invoice array element. Payment facts contain one embedded payment. Supplier purchase facts contain one purchase header, with child lines and payments kept at their own grains. Returns, expenses and ledger facts contain one source event. Approvals contain one source decision. Balances are one recorded product/location snapshot row and movements are one signed source transaction. Surrogate archive positions are only identity aids when the input omits a child identifier.

Aggregate each fact source at its native grain before combining sources. Sum invoice totals on headers. Use reported line values for item analysis and payment amounts for payment reporting. Aggregate those facts before joining them. Unknown classifications and missing linkage remain visible coverage fields.

The executable schema, analytics views and lineage routines travel in the repository. The local database rebuilds from the authorized backup. Use the Warehouse Explorer to confirm the exact physical column names and current row counts.
