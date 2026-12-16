# Analytical warehouse

The application rebuilds its warehouse directly from the authorized Abo Setta backup. Raw JSON stays in the source directory. The source may be the original ZIP or the JSON inside it. The loader reads one JSON member without extracting archive paths and fingerprints the uncompressed JSON bytes.

```powershell
python -m backend.warehouse run --source .\data\source\abosetta-backup.zip
python -m backend.warehouse status
python -m backend.warehouse schema --out .\warehouse\schema.sql
python -m backend.warehouse parquet --out .\data\runtime\parquet
```

The verified local database is SQLite. Exact monetary calculations use Decimal during transformation and integer minor units in reconciliation SQL. Sources with undeclared currency use the EGP reporting context. Explicit values in another currency trigger review. A `.duckdb` path selects the optional DuckDB engine when installed. The DuckDB path has no verification result from the Windows environment used for delivery.

## Refresh stages

| Stage | Evidence |
| --- | --- |
| Inventory | Actual record counts and field types across all stores. Records from authentication, notifications, settings and raw audit stores contribute aggregate coverage only. |
| Validation | Required mapped fields, typed attributes, source identifiers, populated reference resolution, money and line checks. |
| Staging | Restricted safe field projection, original source array position, source identity and content fingerprint. |
| Quarantine | Invalid record shapes, invalid required dates or identities, and repeated or conflicting source identities. Potentially repeated business transactions with different identifiers remain distinct. |
| Transactional load | An entire curated generation, issue log, run receipt and source fingerprint commit together. A failed refresh leaves the previous generation available. |
| Serving | Allowlisted dimensions and facts, indexed relationship fields, a reconciliation view, and optional Parquet exports. |

Nested records retain source identifiers when supplied. Source line positions provide identifiable analytical keys where no direct line identifier exists. A payment identifier repeated in the same child array is checked for an exact or conflicting copy. Separate invoice and supplier payment tables prevent a header from multiplying through a line/payment join. Invoice versions are summarized at historical revision grain.

## Entity relationships

```mermaid
erDiagram
    DIM_CUSTOMER o|--o{ FACT_INVOICE_HEADERS : customer_scope
    DIM_SUPPLIER o|--o{ FACT_INVOICE_HEADERS : supplier_or_importer_scope
    DIM_BRANCH o|--o{ FACT_INVOICE_HEADERS : recorded_branch
    DIM_SALES_REPRESENTATIVE o|--o{ FACT_INVOICE_HEADERS : sales_representative
    FACT_INVOICE_HEADERS ||--o{ FACT_SALES : current_lines
    FACT_INVOICE_HEADERS ||--o{ FACT_INVOICE_PAYMENTS : current_payments
    FACT_INVOICE_HEADERS ||--o{ FACT_INVOICE_VERSIONS : revisions
    FACT_INVOICE_HEADERS o|--o{ FACT_RETURNS : source_invoice
    FACT_RETURNS ||--o{ FACT_RETURN_LINES : return_or_replacement
    DIM_PRODUCT o|--o{ FACT_SALES : verified_product_when_present
    DIM_PRODUCT o|--o{ FACT_INVENTORY_SNAPSHOT : product
    DIM_PRODUCT o|--o{ FACT_INVENTORY_MOVEMENTS : product
    DIM_SUPPLIER o|--o{ FACT_SUPPLIER_PURCHASES : supplier
    FACT_SUPPLIER_PURCHASES ||--o{ FACT_PURCHASE_LINES : purchase_lines
    FACT_SUPPLIER_PURCHASES ||--o{ FACT_PURCHASE_PAYMENTS : purchase_payments
    DIM_CATEGORY ||--o{ DIM_PRODUCT : categories_with_unclassified_fallback
```

`v_invoice_reconciliation` joins one aggregate of current line totals and one aggregate of current nested payments to each current posted or non-posted header. It reports source totals and differences in minor units. An amount-only invoice has a null line difference. Cancelled rows are retained in the explorer and are filtered out of eligible sales by the analytics layer. Ledger, payments and returns each have their own source grain. A related ledger posting cannot be added to an invoice payment without independent overlap checks.

The warehouse explorer reports record counts, grain, columns and relationship metadata. Field types, documented store counts, observed type coverage, issue evidence and source-to-target counts are available through the audit module. Parquet exports are restricted to a fixed set of tables and views and should remain in authorized local storage.

## Quality denominators

| Score | Checks included |
| --- | --- |
| Completeness | Source primary key presence and configured required mapped-field presence. |
| Validity | Nonempty mapped values against expected type, applicable range and currency checks, recognized invoice state, and arithmetic consistency checks. |
| Uniqueness | Top-level populated primary identifiers, including exact and conflicting collisions. Nested identifiers are checked separately within their source array. |
| Referential integrity | Populated, applicable, resolvable mapped foreign keys. Manual rows with no product key are separately flagged as coverage findings. |

The supplied backup produced 5,097 top-level records and 6,016 curated records, with no quarantines. All 25 store counts match the documented inventory. Completeness passed 14,955 of 14,955 checks. Validity passed 57,339 of 57,340 checks. Uniqueness passed 5,097 of 5,097 checks. Referential integrity passed 6,232 of 6,232 populated checks. Optional attribution and cost coverage remain visible through findings. The reconciliation view reproduced 404 header totals and 380 itemized subtotals, with 24 amount-only invoices omitted from the latter check. One current invoice recorded EGP 50,000 in payments against an EGP 31,605 header. The EGP 18,395 difference remains open for review.
