# KPI definitions and reconciliation

Reporting currency is EGP. Customer sales eligibility starts with a non-draft, non-cancelled invoice classified as a customer account transaction. Account parties classified as suppliers or importers use separate reporting. Source date follows the business event and matching filters. Source record IDs remain available in the corresponding drill-down.

| KPI | Source and formula | Coverage and interpretation |
| --- | --- | --- |
| Gross customer sales | Eligible invoice subtotal, summed at header grain | Uses source amounts, including amount-only invoices with a recorded subtotal. |
| Customer invoice discounts | Eligible invoice header discount | Independent of unit prices and line-level display values. |
| Customer invoiced revenue | Eligible recorded invoice total | Compare against subtotal less discount plus shipping. The full-snapshot customer header sum is EGP 266,482.00. |
| Net sales | Eligible invoiced amount after analytically attributable sales adjustments, where supported | Eligible customer returns require customer scope and source linkage. The source refund belongs to an importer. |
| Valid orders and average order value | Eligible header count and invoiced revenue divided by that count | Averages use the same numerator and denominator scope. Amount-only records may lack line quantities. |
| Units and item mix | Line quantities and recorded amounts within eligible invoice scope | Quantity coverage depends on recorded lines. Item labels come from manual entries. |
| Recorded receipts | Embedded payments on the eligible invoice cohort | Payment cash dates can differ from invoice dates. Ledger settlements are separate evidence to avoid overlap. |
| Invoice receivable | Positive remaining amount per eligible invoice, based on applied payments | Separate from global customer credit or counterparty ledger balances. Check exceptions and credits separately. |
| COGS and gross margin | Booked, attributable transaction costs against eligible sales | Missing booked costs render full-cohort profit and margin unavailable. |
| Expenses | Recorded expense amounts in independently eligible event scope | Full source sum is EGP 90,445.00. This is a separate measure from gross margin and net profit. |
| Supplier spend and purchase balance | Eligible purchase headers and their own applied payments | Distinct from importer and supplier invoice category activity. Old undefined purchase statuses are active when no cancellation indicator is present. |
| Inventory exposure | Recorded quantity and available inventory valuation basis | A snapshot measure. Any master-cost valuation is indicative and distinct from booked cost of sold goods. |
| Period comparison | Equal, comparable time windows drawn from the selected eligible population | Display unavailable if a valid nonzero baseline cannot be established. |

The archive contains 139 embedded payment events totaling EGP 177,249.77 on the 171 customer invoices. Recorded open customer invoice balances sum to EGP 89,232.23. The ledger contains 106 manual balances, 195 settlements and one return balance entry, including entries with sparse invoice or purchase references. Comparing those streams may help review settlement coverage. Adding them would overstate reliably attributable cash.

All 404 invoice headers reconcile to subtotal, discount, and shipping. All 380 itemized header subtotals reconcile with their recorded line totals. The 24 amount-only documents are outside the line-total check. One partner invoice exceeds its header value by EGP 18,395.00 in recorded payments. The discrepancy is explicitly marked for manual review.
