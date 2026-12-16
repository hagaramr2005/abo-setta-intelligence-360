"""Governed Gold analytical features. All aggregates follow the existing invoice and purchase policy."""

from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from hashlib import sha256
from statistics import mean, median, pstdev, quantiles

from . import planning
from .business import Scope, UNKNOWN, ZERO, day, decimal, eid, money, observed, rate, total, uses_egp
from .taxonomy import (MIXED_CATEGORY, NON_ITEMIZED_CATEGORY, REVIEW_CATEGORY, catalog, classify_description,
                       entity_candidates, taxonomy_labels)

FEATURES = (
    ("recency", "Days since the latest eligible customer purchase", "invoices.date, customer_id", "as_of − max(invoice date)", "integer", "null without history", "Backup end date in historical view", "Fit and query through the prediction cutoff"),
    ("frequency", "Eligible customer invoice count with known net merchandise", "invoices.id, subtotal, discount", "count(invoice IDs)", "integer", "zero observed invoices for known master", "Source coverage only", "Use only available invoices as of cutoff"),
    ("monetary", "Observed net merchandise before return adjustments", "invoices.subtotal, discount", "sum(subtotal − discount)", "decimal EGP", "null without priced documents", "Separate from billed and paid", "Use data available at cutoff"),
    ("repeat", "At least two supported customer invoices", "invoices.id", "frequency >= 2", "boolean", "null without eligible history", "Observed repeat behavior", "Future invoices excluded"),
    ("average_basket", "Mean observed customer invoice merchandise", "invoices.subtotal, discount", "monetary / frequency", "decimal EGP", "null when frequency is zero", "Invoice grain", "Future invoices excluded"),
    ("average_line_count", "Mean priced-cohort itemized lines per invoice", "invoice_items.invoice_id", "itemized line count / itemized invoice count", "number", "null without itemized invoices", "Amount-only invoices excluded", "Use version known at cutoff"),
    ("open_balance", "Reported document residual on invoices with recorded receipts", "invoices.total, invoice_payments.amount", "sum(max(0, billed − receipts))", "decimal EGP", "null without recorded receipt evidence", "Outside settlements may exist", "Payment date must be at or before cutoff"),
    ("preferred_category", "Category with largest observed positive allocated line total", "invoice_items.name, product_id, total", "argmax(category net)", "category ID", "null when unclassified", "Identifies descriptions independently of SKU joins", "Freeze classification policy at prediction cutoff"),
    ("supplier_share", "Observed share of eligible purchase expenditure", "purchases.total, supplier_id", "supplier total / scoped observed total", "percent", "null when denominator is zero", "Captured purchases only", "Freeze cohort through cutoff"),
    ("purchase_frequency", "Count of eligible priced purchase documents", "purchases.id, total", "count(purchase IDs)", "integer", "zero observed for a known master", "Captured purchases only", "Freeze cohort through cutoff"),
    ("stock_reference_value", "Positive quantity valued at recorded snapshot or catalog unit cost", "inventory.quantity, inventory.unit_cost, products.unit_cost", "sum(quantity × positive unit cost)", "decimal EGP", "null without complete positive-cost coverage per product", "Reference value, accounting valuation unverified", "Use the time-aligned snapshot only"),
    ("movement_delta", "Sum of recorded stock movements by product", "movements.quantity, product_id, date", "sum(recorded signed deltas)", "decimal quantity", "null without known movement amounts", "No opening balance or missing events inferred", "Freeze events through cutoff"),
    ("rep_workload", "Current active customer assignments per profile", "operational assignments", "count(active assigned customers)", "integer", "zero observed assignments", "Operational coverage only", "Historical analysis needs event-time assignments"),
    ("observed_daily_sales", "Observed customer merchandise sales by sale date", "invoices.date, subtotal, discount", "sum(subtotal − discount) by date", "decimal EGP", "omit unobserved days", "Unobserved days are missing", "Chronological evaluation uses prior observed days"),
)


def line_category(line, lookup):
    verified = lookup.get(line["product_key"])
    if verified and verified.get("category"):
        source = verified.get("source_category_id")
        category = f"source:{source}" if verified["category"] == "source" and source else verified["category"]
        return category, "catalog_key"
    if verified and verified.get("method") == "human_review":
        return REVIEW_CATEGORY, "catalog_key"
    category, _, _, _ = classify_description(line["product"])
    return category, "description_only"


def category_contribution(sales, classifications):
    lookup = {row["id"]: row for row in classifications}
    grouped = defaultdict(lambda: {"net": ZERO, "lines": 0, "description_only": 0})
    for invoice in sales:
        for line in invoice["lines"]:
            if line["net"] is None:
                continue
            category, method = line_category(line, lookup)
            item = grouped[category or "unclassified"]
            item["net"] += line["net"]
            item["lines"] += 1
            item["description_only"] += int(method == "description_only")
    denominator = total(row["net"] for row in grouped.values())
    names = {value: taxonomy_labels(value, None) for value in grouped}
    names.update({f"source:{row['source_category_id']}": {"category_label": row["source_category"]}
                  for row in classifications if row.get("source_category_id")})
    return [{"id": category, "category": category, "category_label": names[category].get("category_label", category),
             "category_ar": names[category].get("category_ar"), **values, "share": rate(values["net"], denominator)}
            for category, values in sorted(grouped.items(), key=lambda item: -item[1]["net"])]


def receipt_evidence(retail, invoice):
    raw = retail.invoices[invoice["id"]]
    return bool(invoice["payments"]) or (not retail.invoice_payments.get(invoice["id"]) and money(raw.get("paid")) is not None)


def customer_segments(retail, sales, classifications, reference):
    scoped = defaultdict(list)
    for invoice in sales:
        if invoice["customer_id"] in retail.customers:
            scoped[invoice["customer_id"]].append(invoice)
    initial = {row["id"]: row for row in planning.customers(retail, sales, reference)}
    monetary_values = sorted(row["monetary"] for row in initial.values())
    top_band = monetary_values[(len(monetary_values) - 1) * 9 // 10] if monetary_values else None
    result = []
    for key, customer in retail.customers.items():
        profile = initial.get(key)
        base = profile or {"id": key, "customer": retail.display(retail.customers, key), "frequency": 0,
                           "explanation": "No eligible priced invoices in scope.", "recommendation": "Verify customer and invoice linkage."}
        rows = scoped[key]
        linked_receipts = [row for row in rows if receipt_evidence(retail, row)]
        open_balance = observed(row["balance"] for row in linked_receipts)
        overdue = [row for row in rows if row["balance"] and reference and (due := day(row["due_date"])) and due < reference]
        category = next((row["category"] for row in category_contribution(rows, classifications) if row["category"] not in {"unclassified", REVIEW_CATEGORY, NON_ITEMIZED_CATEGORY, MIXED_CATEGORY}), None)
        active_baskets = [row for row in rows if row["lines"]]
        segment = base.get("segment", "Insufficient Data")
        if profile and profile["recency"] >= 21 and profile["monetary"] >= top_band:
            segment = "High-Value At-Risk Customers"
        elif profile and segment == "Champions" and profile["monetary"] >= top_band:
            segment = "VIP Customers"
        elif profile and segment == "Potential Loyalists" and profile["frequency"] == 1:
            segment = "Occasional Customers"
        recommendation = {"VIP Customers": "Prioritize account stewardship.",
                          "High-Value At-Risk Customers": "Verify historical inactivity and prioritize a retention check.",
                          "Occasional Customers": "Offer a relevant follow-up based on documented purchases."}.get(segment, base["recommendation"])
        result.append({**base, "segment": segment, "recommendation": recommendation, "preferred_category": category,
                       "open_balance": open_balance, "receipt_coverage": rate(len(linked_receipts), len(rows)),
                       "overdue_documents": len(overdue), "payment_followup": bool(overdue),
                       "average_line_count": round(sum(len(row["lines"]) for row in active_baskets) / len(active_baskets), 2) if active_baskets else None,
                       "branch_id": customer.get("branch_id"), "reference": str(reference) if reference else None})
    return sorted(result, key=lambda row: -(row.get("monetary") or ZERO))


def supplier_segments(retail, purchases, classifications):
    backed = [row for row in purchases if row["eligible"] and row["expenditure"] is not None]
    base = {row["id"]: row for row in planning.vendor_metrics(retail, backed)}
    by_supplier = defaultdict(list)
    lookup = {row["id"]: row["category"] for row in classifications}
    for row in backed:
        by_supplier[row["supplier_id"]].append(row)
    suppliers = retail.suppliers.keys() | base.keys()
    result = []
    for key in sorted(suppliers):
        profile = base.get(key, {"id": key, "supplier": retail.display(retail.suppliers, key), "transactions": 0})
        rows = by_supplier[key]
        covered = [row for row in rows if row["payments"]]
        balance = observed(row["unallocated"] for row in covered)
        categories = {lookup.get(eid(line, "product_id")) for row in rows for line in row["lines"]} - {None}
        count, share = len(rows), profile.get("share") or ZERO
        if not count:
            segment = "Insufficient Data"
        elif share >= 25 and count >= 4:
            segment = "Strategic suppliers"
        elif share >= 25:
            segment = "High-concentration suppliers"
        elif share >= 10:
            segment = "High-volume suppliers"
        elif count >= 4:
            segment = "Frequent suppliers"
        else:
            segment = "Occasional suppliers"
        review = bool(count and len(covered) < len(rows))
        recommendation = ("Review documents and external settlement allocation." if review else
                          "Monitor dependency and alternate sources." if share >= 25 else
                          "Review the next observed purchasing period." if count else "Verify purchase linkage before classifying.")
        result.append({**profile, "segment": segment, "settlement_review": review, "open_balance": balance,
                       "linked_payments": observed(total(p["amount"] for p in row["payments"]) for row in covered),
                       "category_count": len(categories), "recommendation": recommendation,
                       "explanation": f"{count} priced purchase documents, {share}% of scoped expenditure, "
                                      f"{len(covered)}/{count} documents with linked payment events."})
    return sorted(result, key=lambda row: -(row.get("expenditure") or ZERO))


def reference_inventory(retail, sales, scope):
    stock = defaultdict(list)
    movements = defaultdict(list)
    sell = defaultdict(list)
    for row in retail.rows("inventory"):
        if uses_egp(row) and (scope.branch is None or retail.branch(row) == scope.branch):
            stock[eid(row, "product_id")].append(row)
    for row in retail.rows("movements"):
        if scope.contains(row.get("date")) and uses_egp(row) and (scope.branch is None or retail.branch(row) == scope.branch):
            movements[eid(row, "product_id")].append(row)
    for invoice in sales:
        for line in invoice["lines"]:
            if line["product_key"] in retail.products and line.get("stock_quantity", line["quantity"]) is not None:
                sell[line["product_key"]].append(line)
    daily_counts = {key: len({line["date"] for line in lines}) for key, lines in sell.items()}
    ranked_days = sorted(daily_counts.values())
    rank_supported = len(ranked_days) >= 10 and ranked_days[-1] >= 5
    fast_cut = ranked_days[(len(ranked_days) - 1) * 3 // 4] if rank_supported else None
    slow_cut = ranked_days[(len(ranked_days) - 1) // 4] if rank_supported else None
    result = []
    for key, product in retail.products.items():
        if scope.product and scope.product != key:
            continue
        sites = defaultdict(list)
        for row in stock[key]:
            sites[eid(row, "location_id")].append(row)
        usable = [entries[0] for entries in sites.values() if len(entries) == 1]
        site_quantities = [decimal(row.get("quantity")) for row in usable]
        qty = observed(site_quantities) if len(usable) == len(sites) and all(value is not None for value in site_quantities) else None
        negative_locations = sum(value is not None and value < ZERO for value in site_quantities)
        zero_locations = sum(value == ZERO for value in site_quantities)
        component_values = []
        mismatches = 0
        for row in usable:
            units = decimal(row.get("quantity"))
            cost = money(row.get("unit_cost")) or money(product.get("unit_cost"))
            if units is not None and units >= ZERO and cost is not None and cost > ZERO:
                component_values.append(units * cost)
            events = [event for event in movements[key] if eid(event, "location_id") == eid(row, "location_id") and event["date"]]
            latest = max((event["date"] for event in events), default=None)
            current = [event for event in events if event["date"] == latest]
            if not scope.end and len(current) == 1 and row["date"] and latest <= row["date"]:
                recorded = decimal(current[0]["after_quantity"])
                mismatches += int(units is not None and recorded is not None and units != recorded)
        daily_totals = defaultdict(lambda: ZERO)
        for line in sell[key]:
            if parsed := day(line["date"]):
                daily_totals[parsed] += line.get("stock_quantity", line["quantity"])
        distinct_days = len(daily_totals)
        xyz = None
        if distinct_days >= 14 and (max(daily_totals) - min(daily_totals)).days + 1 == distinct_days:
            values = list(daily_totals.values())
            variability = pstdev(values) / float(mean(values))
            xyz = "X" if variability <= .5 else "Y" if variability <= 1 else "Z"
        activity = "insufficient_history" if not distinct_days else "observed_sales"
        if rank_supported and fast_cut > slow_cut and distinct_days:
            activity = "fast_moving" if distinct_days >= fast_cut else "slow_moving" if distinct_days <= slow_cut else activity
        result.append({"id": key, "product": product["name"], "quantity": qty, "locations": len(sites),
                       "movement_count": len(movements[key]), "movement_delta": observed(decimal(row["quantity"]) for row in movements[key]),
                       "movement_residuals": mismatches, "negative_locations": negative_locations, "zero_locations": zero_locations, "invoice_frequency": len({line["invoice_id"] for line in sell[key]}),
                       "observed_sale_days": distinct_days,
                       "value_basis": "recorded_reference_cost",
                       "reference_value": money(observed(component_values)) if len(component_values) == len(sites) else None,
                       "stock_state": "negative" if negative_locations else "insufficient" if qty is None else "zero" if qty == ZERO else "positive",
                       "activity": activity,
                       "abc": None, "xyz": xyz})
    ranked = [row for row in sorted(result, key=lambda x: -(x["reference_value"] or ZERO)) if (row["reference_value"] or ZERO) > ZERO]
    all_value = total(row["reference_value"] for row in ranked)
    running = ZERO
    for row in ranked:
        fraction = running / all_value
        row["abc"] = "A" if fraction < Decimal(".80") else "B" if fraction < Decimal(".95") else "C"
        running += row["reference_value"]
        row["cumulative_share"] = rate(running, all_value)
    return sorted(result, key=lambda row: -(row["reference_value"] or ZERO))


def anomaly_signals(retail, sales, purchases):
    findings = []

    def add(method, entity, key, category, value, threshold):
        identity = sha256(f"{entity}|{key}|{category}|{method}".encode()).hexdigest()[:24]
        findings.append({"id": identity, "entity": entity, "record_id": key, "method": method, "category": category,
                         "severity": "medium", "evidence": f"{value} / {threshold}", "disposition": "statistical_signal",
                         "impact": "Unusual value in the observed cohort.", "action": "Verify source context and posting terms.",
                         "review_status": "open"})

    for entity, cohort in (
        ("invoices", [(row["id"], row["net"]) for row in sales]),
        ("purchases", [(row["id"], row["expenditure"]) for row in purchases if row["eligible"]]),
        ("expenses", [(eid(row), money(row["amount"])) for row in retail.rows("expenses") if uses_egp(row)]),
    ):
        entries = [(key, amount) for key, amount in cohort if amount is not None]
        if len(entries) < 12:
            continue
        amounts = [amount for _, amount in entries]
        q1, _, q3 = quantiles(amounts, n=4, method="inclusive")
        center = median(amounts)
        mad = median(abs(value - center) for value in amounts)
        iqr = q3 - q1
        thresholds = {}
        if iqr > 0:
            thresholds["IQR"] = q3 + 3 * iqr
        if mad > 0:
            thresholds["Modified Z / MAD"] = center + Decimal("3.5") * mad / Decimal(".6745")
        for key, amount in entries:
            for method, threshold in thresholds.items():
                if amount > threshold:
                    add(method, entity, key, "unusual_amount", amount, money(threshold))
    payments = defaultdict(list)
    for table in ("invoice_payments", "purchase_payments"):
        for row in retail.rows(table):
            receipt = row.get("receipt_number")
            value = money(row.get("amount"))
            if receipt and value is not None and row.get("date"):
                payments[(table, receipt, row["date"], value)].append(row["id"])
    for (table, _, _, value), keys in payments.items():
        if len(keys) < 2:
            continue
        for key in keys:
            add("Receipt signature", table, key, "possible_duplicate_payment", value, len(keys))
            findings[-1].update(disposition="rule_signal", impact="Possible repeated allocation or split receipt.", severity="high")
    return findings


def build_gold(retail, original_names=None):
    scope = Scope()
    sales = retail.sales(retail.invoice_records(scope))
    purchases = retail.purchase_records(scope)
    classifications = catalog(retail, original_names)
    segments = customer_segments(retail, sales, classifications, retail.last)
    return {"taxonomy": classifications, "entity_candidates": entity_candidates(retail), "customer_segments": segments,
            "supplier_segments": supplier_segments(retail, purchases, classifications),
            "inventory_features": reference_inventory(retail, sales, scope), "anomalies": anomaly_signals(retail, sales, purchases),
            "category_contribution": category_contribution(sales, classifications),
            "reference_date": str(retail.last) if retail.last else None,
            "representative_coverage": {"eligible": len(sales), "attributed": sum(row["representative_id"] in retail.representatives for row in sales)},
            "repeat_purchase_rate": rate(sum(row.get("repeat", False) for row in segments), sum(row["frequency"] > 0 for row in segments))}
