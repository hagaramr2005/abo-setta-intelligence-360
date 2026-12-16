CREATE TABLE IF NOT EXISTS bronze_backups (fingerprint TEXT PRIMARY KEY, ingested_at TEXT NOT NULL, archive_fingerprint TEXT NOT NULL, source_name TEXT NOT NULL, byte_count BIGINT NOT NULL, raw_json BLOB NOT NULL);

CREATE TABLE IF NOT EXISTS governed_snapshots (snapshot_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, schema_version TEXT NOT NULL, profile TEXT NOT NULL, comparison TEXT NOT NULL, gold TEXT NOT NULL);

CREATE INDEX IF NOT EXISTS ix_governed_fingerprint ON governed_snapshots(fingerprint);

CREATE TABLE IF NOT EXISTS silver_transform_audit (snapshot_id TEXT NOT NULL, entity TEXT NOT NULL, source_position TEXT NOT NULL, field TEXT NOT NULL, method TEXT NOT NULL, PRIMARY KEY(snapshot_id, entity, source_position, field));

CREATE TABLE IF NOT EXISTS etl_runs (
        run_id TEXT PRIMARY KEY, status TEXT NOT NULL, started_at TEXT NOT NULL, completed_at TEXT,
        duration_ms BIGINT, source_fingerprint TEXT, source_name TEXT, records_loaded BIGINT, records_rejected BIGINT, error TEXT
    );

CREATE TABLE IF NOT EXISTS warehouse_state (state_key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS stage_records (row_key TEXT PRIMARY KEY, entity TEXT, source_position TEXT, fingerprint TEXT, payload TEXT);

CREATE TABLE IF NOT EXISTS dq_issues (issue_id TEXT PRIMARY KEY, payload TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS dq_issue_history (run_id TEXT NOT NULL, issue_id TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY (run_id, issue_id));

CREATE TABLE IF NOT EXISTS dq_actions (action_id TEXT PRIMARY KEY, issue_id TEXT, action TEXT, acted_at TEXT, detail TEXT);

CREATE TABLE IF NOT EXISTS dw_quarantine (quarantine_key TEXT PRIMARY KEY, payload TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS "customers" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "name" TEXT, "active" BOOLEAN, "created_date" TEXT, "branch_id" TEXT);

CREATE TABLE IF NOT EXISTS "products" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "name" TEXT, "active" BOOLEAN, "created_date" TEXT, "sku" TEXT, "category_id" TEXT, "supplier_id" TEXT, "category" TEXT, "unit_price" TEXT, "unit_cost" TEXT, "track_stock" BOOLEAN, "needs_setup" BOOLEAN, "low_stock" TEXT, "unit_price_minor" BIGINT, "unit_cost_minor" BIGINT, "category_key" TEXT);

CREATE TABLE IF NOT EXISTS "categories" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "name" TEXT, "active" BOOLEAN, "created_date" TEXT);

CREATE TABLE IF NOT EXISTS "sales" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "name" TEXT, "active" BOOLEAN, "created_date" TEXT, "branch_id" TEXT, "target" TEXT, "target_minor" BIGINT);

CREATE TABLE IF NOT EXISTS "suppliers" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "name" TEXT, "active" BOOLEAN, "created_date" TEXT, "type" TEXT);

CREATE TABLE IF NOT EXISTS "branches" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "name" TEXT, "active" BOOLEAN, "created_date" TEXT);

CREATE TABLE IF NOT EXISTS "invoices" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "date" TEXT, "branch_id" TEXT, "customer_id" TEXT, "supplier_id" TEXT, "total" TEXT, "paid" TEXT, "balance" TEXT, "status" TEXT, "archived" BOOLEAN, "is_draft" BOOLEAN, "currency" TEXT, "invoice_number" TEXT, "sales_rep_id" TEXT, "party_id" TEXT, "recorded_sales_name" TEXT, "party_type" TEXT, "subtotal" TEXT, "discount" TEXT, "shipping" TEXT, "tax" TEXT, "return_profit_adjustment" TEXT, "amount_only" BOOLEAN, "stock_applied" BOOLEAN, "shipping_required" BOOLEAN, "due_date" TEXT, "created_date" TEXT, "cancelled_date" TEXT, "total_minor" BIGINT, "paid_minor" BIGINT, "balance_minor" BIGINT, "subtotal_minor" BIGINT, "discount_minor" BIGINT, "shipping_minor" BIGINT, "tax_minor" BIGINT, "return_profit_adjustment_minor" BIGINT);

CREATE TABLE IF NOT EXISTS "invoice_items" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "name" TEXT, "product_id" TEXT, "location_id" TEXT, "quantity" TEXT, "unit_price" TEXT, "unit_cost" TEXT, "discount" TEXT, "total" TEXT, "manual" BOOLEAN, "track_stock" BOOLEAN, "restock" BOOLEAN, "invoice_id" TEXT, "original_price" TEXT, "unit_price_minor" BIGINT, "unit_cost_minor" BIGINT, "discount_minor" BIGINT, "total_minor" BIGINT, "original_price_minor" BIGINT, "date" TEXT);

CREATE TABLE IF NOT EXISTS "invoice_payments" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "date" TEXT, "currency" TEXT, "status" TEXT, "amount" TEXT, "payment_method" TEXT, "source" TEXT, "receipt_number" TEXT, "invoice_id" TEXT, "amount_minor" BIGINT, "date_inferred_from_parent" BOOLEAN);

CREATE TABLE IF NOT EXISTS "invoice_versions" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "version" TEXT, "date" TEXT, "invoice_id" TEXT, "snapshot_subtotal" TEXT, "snapshot_discount" TEXT, "snapshot_total" TEXT, "snapshot_shipping" TEXT, "snapshot_status" TEXT, "snapshot_item_count" TEXT, "snapshot_payment_count" TEXT, "snapshot_subtotal_minor" BIGINT, "snapshot_discount_minor" BIGINT, "snapshot_total_minor" BIGINT, "snapshot_shipping_minor" BIGINT);

CREATE TABLE IF NOT EXISTS "purchases" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "date" TEXT, "branch_id" TEXT, "customer_id" TEXT, "supplier_id" TEXT, "total" TEXT, "paid" TEXT, "balance" TEXT, "status" TEXT, "archived" BOOLEAN, "is_draft" BOOLEAN, "currency" TEXT, "purchase_number" TEXT, "due_date" TEXT, "created_date" TEXT, "cancelled_date" TEXT, "total_minor" BIGINT, "paid_minor" BIGINT, "balance_minor" BIGINT);

CREATE TABLE IF NOT EXISTS "purchase_items" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "name" TEXT, "product_id" TEXT, "location_id" TEXT, "quantity" TEXT, "unit_price" TEXT, "unit_cost" TEXT, "discount" TEXT, "total" TEXT, "manual" BOOLEAN, "track_stock" BOOLEAN, "restock" BOOLEAN, "purchase_id" TEXT, "unit_price_minor" BIGINT, "unit_cost_minor" BIGINT, "discount_minor" BIGINT, "total_minor" BIGINT, "date" TEXT);

CREATE TABLE IF NOT EXISTS "purchase_payments" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "date" TEXT, "currency" TEXT, "status" TEXT, "amount" TEXT, "payment_method" TEXT, "source" TEXT, "receipt_number" TEXT, "purchase_id" TEXT, "amount_minor" BIGINT, "date_inferred_from_parent" BOOLEAN);

CREATE TABLE IF NOT EXISTS "returns" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "date" TEXT, "branch_id" TEXT, "customer_id" TEXT, "supplier_id" TEXT, "status" TEXT, "currency" TEXT, "invoice_id" TEXT, "invoice_number" TEXT, "type" TEXT, "party_type" TEXT, "payment_method" TEXT, "total" TEXT, "amount" TEXT, "returned_value" TEXT, "replacement_value" TEXT, "returned_cost" TEXT, "replacement_cost" TEXT, "difference" TEXT, "cash_amount" TEXT, "cash_effect" TEXT, "profit_effect" TEXT, "total_minor" BIGINT, "amount_minor" BIGINT, "returned_value_minor" BIGINT, "replacement_value_minor" BIGINT, "returned_cost_minor" BIGINT, "replacement_cost_minor" BIGINT, "difference_minor" BIGINT, "cash_amount_minor" BIGINT, "cash_effect_minor" BIGINT, "profit_effect_minor" BIGINT);

CREATE TABLE IF NOT EXISTS "return_items" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "name" TEXT, "product_id" TEXT, "location_id" TEXT, "quantity" TEXT, "unit_price" TEXT, "unit_cost" TEXT, "discount" TEXT, "total" TEXT, "manual" BOOLEAN, "track_stock" BOOLEAN, "restock" BOOLEAN, "return_id" TEXT, "line_key" TEXT, "kind" TEXT, "unit_price_minor" BIGINT, "unit_cost_minor" BIGINT, "discount_minor" BIGINT, "total_minor" BIGINT, "date" TEXT);

CREATE TABLE IF NOT EXISTS "expenses" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "date" TEXT, "branch_id" TEXT, "customer_id" TEXT, "supplier_id" TEXT, "currency" TEXT, "amount" TEXT, "type" TEXT, "payment_method" TEXT, "amount_minor" BIGINT);

CREATE TABLE IF NOT EXISTS "ledger" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "date" TEXT, "branch_id" TEXT, "customer_id" TEXT, "supplier_id" TEXT, "currency" TEXT, "invoice_id" TEXT, "purchase_id" TEXT, "party_id" TEXT, "source_id" TEXT, "receipt_number" TEXT, "type" TEXT, "party_type" TEXT, "source" TEXT, "payment_method" TEXT, "amount" TEXT, "debit" TEXT, "credit" TEXT, "balance" TEXT, "treasury_effect" TEXT, "due_date" TEXT, "recorded_date" TEXT, "amount_minor" BIGINT, "debit_minor" BIGINT, "credit_minor" BIGINT, "balance_minor" BIGINT, "treasury_effect_minor" BIGINT);

CREATE TABLE IF NOT EXISTS "inventory" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "date" TEXT, "product_id" TEXT, "branch_id" TEXT, "location_id" TEXT, "quantity" TEXT, "unit_cost" TEXT, "unit_cost_minor" BIGINT);

CREATE TABLE IF NOT EXISTS "movements" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "date" TEXT, "product_id" TEXT, "branch_id" TEXT, "location_id" TEXT, "reference" TEXT, "quantity" TEXT, "after_quantity" TEXT, "unit_cost" TEXT, "type" TEXT, "unit_cost_minor" BIGINT);

CREATE TABLE IF NOT EXISTS "approvals" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "date" TEXT, "status" TEXT, "invoice_id" TEXT, "type" TEXT);

CREATE TABLE IF NOT EXISTS "treasury_additions" ("_key" TEXT PRIMARY KEY, "source_entity" TEXT, "source_position" TEXT, "source_record_id" TEXT, "id" TEXT, "date" TEXT, "currency" TEXT, "branch_id" TEXT, "type" TEXT, "payment_method" TEXT, "amount" TEXT, "amount_minor" BIGINT);

CREATE INDEX IF NOT EXISTS "ix_customers_id" ON "customers" ("id");

CREATE INDEX IF NOT EXISTS "ix_customers_branch_id" ON "customers" ("branch_id");

CREATE INDEX IF NOT EXISTS "ix_products_id" ON "products" ("id");

CREATE INDEX IF NOT EXISTS "ix_products_category_id" ON "products" ("category_id");

CREATE INDEX IF NOT EXISTS "ix_products_supplier_id" ON "products" ("supplier_id");

CREATE INDEX IF NOT EXISTS "ix_categories_id" ON "categories" ("id");

CREATE INDEX IF NOT EXISTS "ix_sales_id" ON "sales" ("id");

CREATE INDEX IF NOT EXISTS "ix_sales_branch_id" ON "sales" ("branch_id");

CREATE INDEX IF NOT EXISTS "ix_suppliers_id" ON "suppliers" ("id");

CREATE INDEX IF NOT EXISTS "ix_branches_id" ON "branches" ("id");

CREATE INDEX IF NOT EXISTS "ix_invoices_id" ON "invoices" ("id");

CREATE INDEX IF NOT EXISTS "ix_invoices_customer_id" ON "invoices" ("customer_id");

CREATE INDEX IF NOT EXISTS "ix_invoices_supplier_id" ON "invoices" ("supplier_id");

CREATE INDEX IF NOT EXISTS "ix_invoices_branch_id" ON "invoices" ("branch_id");

CREATE INDEX IF NOT EXISTS "ix_invoices_sales_rep_id" ON "invoices" ("sales_rep_id");

CREATE INDEX IF NOT EXISTS "ix_invoice_items_id" ON "invoice_items" ("id");

CREATE INDEX IF NOT EXISTS "ix_invoice_items_invoice_id" ON "invoice_items" ("invoice_id");

CREATE INDEX IF NOT EXISTS "ix_invoice_items_product_id" ON "invoice_items" ("product_id");

CREATE INDEX IF NOT EXISTS "ix_invoice_payments_id" ON "invoice_payments" ("id");

CREATE INDEX IF NOT EXISTS "ix_invoice_payments_invoice_id" ON "invoice_payments" ("invoice_id");

CREATE INDEX IF NOT EXISTS "ix_invoice_versions_id" ON "invoice_versions" ("id");

CREATE INDEX IF NOT EXISTS "ix_invoice_versions_invoice_id" ON "invoice_versions" ("invoice_id");

CREATE INDEX IF NOT EXISTS "ix_purchases_id" ON "purchases" ("id");

CREATE INDEX IF NOT EXISTS "ix_purchases_supplier_id" ON "purchases" ("supplier_id");

CREATE INDEX IF NOT EXISTS "ix_purchases_branch_id" ON "purchases" ("branch_id");

CREATE INDEX IF NOT EXISTS "ix_purchase_items_id" ON "purchase_items" ("id");

CREATE INDEX IF NOT EXISTS "ix_purchase_items_purchase_id" ON "purchase_items" ("purchase_id");

CREATE INDEX IF NOT EXISTS "ix_purchase_items_product_id" ON "purchase_items" ("product_id");

CREATE INDEX IF NOT EXISTS "ix_purchase_payments_id" ON "purchase_payments" ("id");

CREATE INDEX IF NOT EXISTS "ix_purchase_payments_purchase_id" ON "purchase_payments" ("purchase_id");

CREATE INDEX IF NOT EXISTS "ix_returns_id" ON "returns" ("id");

CREATE INDEX IF NOT EXISTS "ix_returns_invoice_id" ON "returns" ("invoice_id");

CREATE INDEX IF NOT EXISTS "ix_returns_customer_id" ON "returns" ("customer_id");

CREATE INDEX IF NOT EXISTS "ix_returns_branch_id" ON "returns" ("branch_id");

CREATE INDEX IF NOT EXISTS "ix_return_items_id" ON "return_items" ("id");

CREATE INDEX IF NOT EXISTS "ix_return_items_return_id" ON "return_items" ("return_id");

CREATE INDEX IF NOT EXISTS "ix_return_items_product_id" ON "return_items" ("product_id");

CREATE INDEX IF NOT EXISTS "ix_expenses_id" ON "expenses" ("id");

CREATE INDEX IF NOT EXISTS "ix_expenses_branch_id" ON "expenses" ("branch_id");

CREATE INDEX IF NOT EXISTS "ix_ledger_id" ON "ledger" ("id");

CREATE INDEX IF NOT EXISTS "ix_ledger_invoice_id" ON "ledger" ("invoice_id");

CREATE INDEX IF NOT EXISTS "ix_ledger_purchase_id" ON "ledger" ("purchase_id");

CREATE INDEX IF NOT EXISTS "ix_ledger_branch_id" ON "ledger" ("branch_id");

CREATE INDEX IF NOT EXISTS "ix_ledger_supplier_id" ON "ledger" ("supplier_id");

CREATE INDEX IF NOT EXISTS "ix_ledger_customer_id" ON "ledger" ("customer_id");

CREATE INDEX IF NOT EXISTS "ix_inventory_id" ON "inventory" ("id");

CREATE INDEX IF NOT EXISTS "ix_inventory_product_id" ON "inventory" ("product_id");

CREATE INDEX IF NOT EXISTS "ix_inventory_branch_id" ON "inventory" ("branch_id");

CREATE INDEX IF NOT EXISTS "ix_movements_id" ON "movements" ("id");

CREATE INDEX IF NOT EXISTS "ix_movements_product_id" ON "movements" ("product_id");

CREATE INDEX IF NOT EXISTS "ix_movements_branch_id" ON "movements" ("branch_id");

CREATE INDEX IF NOT EXISTS "ix_approvals_id" ON "approvals" ("id");

CREATE INDEX IF NOT EXISTS "ix_approvals_invoice_id" ON "approvals" ("invoice_id");

CREATE INDEX IF NOT EXISTS "ix_treasury_additions_id" ON "treasury_additions" ("id");

CREATE INDEX IF NOT EXISTS "ix_treasury_additions_branch_id" ON "treasury_additions" ("branch_id");

CREATE VIEW IF NOT EXISTS "dim_customer" AS SELECT * FROM "customers";

CREATE VIEW IF NOT EXISTS "dim_product" AS SELECT * FROM "products";

CREATE VIEW IF NOT EXISTS "dim_supplier" AS SELECT * FROM "suppliers";

CREATE VIEW IF NOT EXISTS "dim_branch" AS SELECT * FROM "branches";

CREATE VIEW IF NOT EXISTS "dim_sales_representative" AS SELECT * FROM "sales";

CREATE VIEW IF NOT EXISTS "fact_invoice_headers" AS SELECT * FROM "invoices";

CREATE VIEW IF NOT EXISTS "fact_sales" AS SELECT * FROM "invoice_items";

CREATE VIEW IF NOT EXISTS "fact_invoice_payments" AS SELECT * FROM "invoice_payments";

CREATE VIEW IF NOT EXISTS "fact_invoice_versions" AS SELECT * FROM "invoice_versions";

CREATE VIEW IF NOT EXISTS "fact_supplier_purchases" AS SELECT * FROM "purchases";

CREATE VIEW IF NOT EXISTS "fact_purchase_lines" AS SELECT * FROM "purchase_items";

CREATE VIEW IF NOT EXISTS "fact_purchase_payments" AS SELECT * FROM "purchase_payments";

CREATE VIEW IF NOT EXISTS "fact_inventory_movements" AS SELECT * FROM "movements";

CREATE VIEW IF NOT EXISTS "fact_inventory_snapshot" AS SELECT * FROM "inventory";

CREATE VIEW IF NOT EXISTS "fact_returns" AS SELECT * FROM "returns";

CREATE VIEW IF NOT EXISTS "fact_return_lines" AS SELECT * FROM "return_items";

CREATE VIEW IF NOT EXISTS "fact_expenses" AS SELECT * FROM "expenses";

CREATE VIEW IF NOT EXISTS "fact_ledger" AS SELECT * FROM "ledger";

CREATE VIEW IF NOT EXISTS "fact_approvals" AS SELECT * FROM "approvals";

CREATE VIEW IF NOT EXISTS "fact_treasury_additions" AS SELECT * FROM "treasury_additions";

CREATE VIEW IF NOT EXISTS dim_date AS SELECT date AS id, date AS date FROM "invoices" WHERE date IS NOT NULL UNION SELECT date AS id, date AS date FROM "purchases" WHERE date IS NOT NULL UNION SELECT date AS id, date AS date FROM "returns" WHERE date IS NOT NULL UNION SELECT date AS id, date AS date FROM "expenses" WHERE date IS NOT NULL UNION SELECT date AS id, date AS date FROM "ledger" WHERE date IS NOT NULL UNION SELECT date AS id, date AS date FROM "movements" WHERE date IS NOT NULL UNION SELECT date AS id, date AS date FROM "invoice_payments" WHERE date IS NOT NULL UNION SELECT date AS id, date AS date FROM "purchase_payments" WHERE date IS NOT NULL;

CREATE VIEW IF NOT EXISTS dim_payment_method AS SELECT payment_method AS id, payment_method AS name FROM "invoice_payments" WHERE payment_method IS NOT NULL UNION SELECT payment_method AS id, payment_method AS name FROM "purchase_payments" WHERE payment_method IS NOT NULL UNION SELECT payment_method AS id, payment_method AS name FROM "expenses" WHERE payment_method IS NOT NULL UNION SELECT payment_method AS id, payment_method AS name FROM "ledger" WHERE payment_method IS NOT NULL;

CREATE VIEW IF NOT EXISTS dim_category AS SELECT id, name, 0 AS synthetic FROM categories UNION ALL SELECT 'taxonomy:textiles' AS id, 'Textiles & trims' AS name, 1 AS synthetic WHERE EXISTS (SELECT 1 FROM products WHERE category_key = 'taxonomy:textiles') UNION ALL SELECT 'taxonomy:embellishments' AS id, 'Embellishments' AS name, 1 AS synthetic WHERE EXISTS (SELECT 1 FROM products WHERE category_key = 'taxonomy:embellishments') UNION ALL SELECT 'taxonomy:fasteners' AS id, 'Fasteners' AS name, 1 AS synthetic WHERE EXISTS (SELECT 1 FROM products WHERE category_key = 'taxonomy:fasteners') UNION ALL SELECT 'taxonomy:tools' AS id, 'Tools & adhesives' AS name, 1 AS synthetic WHERE EXISTS (SELECT 1 FROM products WHERE category_key = 'taxonomy:tools') UNION ALL SELECT 'taxonomy:packaging' AS id, 'Packaging' AS name, 1 AS synthetic WHERE EXISTS (SELECT 1 FROM products WHERE category_key = 'taxonomy:packaging') UNION ALL SELECT 'taxonomy:craft_materials' AS id, 'Craft materials' AS name, 1 AS synthetic WHERE EXISTS (SELECT 1 FROM products WHERE category_key = 'taxonomy:craft_materials') UNION ALL SELECT '__UNCLASSIFIED__' AS id, 'Unclassified' AS name, 1 AS synthetic;

CREATE VIEW IF NOT EXISTS v_invoice_reconciliation AS
WITH lines AS (
    SELECT invoice_id, COUNT(*) AS line_count, COUNT(total_minor) AS priced_lines, SUM(total_minor) AS line_minor
    FROM invoice_items GROUP BY invoice_id
), payments AS (
    SELECT invoice_id, COUNT(*) AS payment_count, SUM(amount_minor) AS payment_minor
    FROM invoice_payments GROUP BY invoice_id
)
SELECT i.id, i.invoice_number, i.date, i.status, i.amount_only,
       i.subtotal_minor, i.discount_minor, i.shipping_minor, i.tax_minor, i.total_minor,
       COALESCE(l.line_count,0) AS line_count, COALESCE(l.priced_lines,0) AS priced_lines, l.line_minor,
       COALESCE(p.payment_count,0) AS payment_count, COALESCE(p.payment_minor,0) AS payment_minor,
       CASE WHEN i.subtotal_minor IS NULL OR i.total_minor IS NULL THEN NULL
            ELSE i.total_minor - (i.subtotal_minor - COALESCE(i.discount_minor,0) + COALESCE(i.shipping_minor,0) + COALESCE(i.tax_minor,0))
       END AS header_difference_minor,
       CASE WHEN i.amount_only OR i.subtotal_minor IS NULL OR COALESCE(l.line_count,0) <> COALESCE(l.priced_lines,0)
            THEN NULL ELSE i.subtotal_minor - COALESCE(l.line_minor,0)
       END AS line_difference_minor
FROM invoices AS i
LEFT JOIN lines AS l ON l.invoice_id=i.id
LEFT JOIN payments AS p ON p.invoice_id=i.id;
