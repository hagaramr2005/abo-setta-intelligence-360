# Data dictionary

The Warehouse Explorer lists deployable tables, column names, storage types, grain, and row counts. The source inventory and audit report cover all 25 collections. This dictionary summarizes the analytical keys and business distinctions.

| Entity | Identifier and relationships | Core fields and concepts |
| --- | --- | --- |
| Invoice | Source invoice ID, account party ID and type, branch ID, representative ID | Invoice date, status, subtotal, header discount, shipping and recorded total. Invoice currency normalized to EGP for this backup where applicable. |
| Invoice lines | Invoice ID and array row identity, optional product ID | Manual line name, quantity, selling price, line total, recorded unit cost and match coverage. |
| Invoice payments | Embedded payment ID, invoice ID | Recorded date, method and amount. Payments inherit invoice status for the customer sales scope. |
| Invoice versions | Invoice ID and source version | Revision evidence. Historical values stay outside current-period facts. |
| Customer | Customer ID | Display name and branch link when available. |
| Product and category | Product ID, optional category ID | SKU, display name, recorded master cost, low-stock threshold, active state. Unmapped categories roll up to Unclassified. |
| Supplier or importer | Supplier ID and source party type | Display name and activity. Party type matters when separating purchases and ledger activity. |
| Supplier purchases | Purchase ID, supplier ID, branch ID | Purchase date, recorded total and source status. Child items and payments have separate analytical grains. |
| Inventory balances | Balance ID, product ID and location ID | Recorded quantity and snapshot time. Latest observed balance is distinct from movements. |
| Inventory movements | Movement ID, product ID, location or branch key | Date, signed movement quantity and resulting quantity where recorded. |
| Return | Return ID and related invoice ID | Type, party, returned or replacement value, difference, cash effect, reported date. |
| Expense and treasury | Source event ID, source date | Recorded value and payment method. Treasury movements have their own reporting scope. |
| Ledger and approvals | Source entry or decision ID | Party, reference where available, business date, signed activity or approval state. |

Dates are comparable within each source business-date field. Money is kept at source precision before analytical minor-unit normalization. Source credentials, free-text contact fields, and private event payloads are outside the analytics surface.

## Business workspace fields

| Field | Grain | Meaning |
| --- | --- | --- |
| data_version | refresh and reviewed attribution | Source fingerprint, completion timestamp and attribution revision |
| category_id | invoice item or product | Classification rule key or source category identifier |
| coverage_days | product and filtered branch | Snapshot units divided by verified observed-day sales velocity |
| decision_id + revision | one decision event | Stable recommendation identity within the active snapshot plus ordered review revision |
| observed through | snapshot | Most recent source observation used by the warehouse |
