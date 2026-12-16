# Data quality rules

> Release note: inherited Month 1 documentation for the same December 10 backup. The current original-source verification confirms the fingerprint, source inventory, selected aggregate KPIs, report APIs and warehouse counts; other historical claims are not independently re-audited. See ORIGINAL_SOURCE_VERIFICATION.md.

The Audit Center shows available dimensions of quality and their checked populations. Scores come from comparisons over applicable checks. Empty sources, restricted stores, and unavailable fields have different implications and should be evaluated independently.

| Check family | Intended disposition | Example |
| --- | --- | --- |
| Identifier, schema and record structure | Reject or flag critical invalid records | Reserve facts for records with valid required keys and expected structure. |
| Exact duplicated identifier and payload | Quarantine confirmed exact duplicates | Keep a source-to-target trail. Review conflicting data using the same identifier. |
| Text and name normalization | Offer a safe curated correction or normalize recognized text safely | Whitespace and Unicode normalization preserve the original name and identifier. Similar names require a steward decision. |
| Date and numeric format | Normalize supported representations or flag invalid source value | Invalid date and invalid quantity should remain distinguishable from missing values. |
| Foreign-key relationships | Flag unresolved links | Keep a stock item unmatched when invoice product identifiers do not resolve. |
| Financial rules | Open a reconciliation exception | Compare subtotal, discount, shipping and total subject to source evidence. Incomplete sale-line cost remains unknown. |
| Missing value and empty source | Explain coverage or require review | Lack of valid customer attribution excludes the transaction from RFM. |

Review the rule identifier, severity, original and proposed values and review state before confirming an offered correction. Deterministic normalization happens during refresh. The confirmation adds review history for that curated change. The original authorized backup remains the source of record.
