"""Explainable customer, sourcing, demand and alert calculations."""

from collections import Counter, defaultdict
from dataclasses import replace
from hashlib import sha256
from functools import lru_cache
from math import sqrt
from statistics import mean, median

from .business import UNKNOWN, ZERO, day, decimal, eid, eligible, fmt, is_excluded, label, money, normalized, rate, total


def grouped_sales(rows, field, name=None):
    groups = {}
    for row in rows:
        key = row.get(field)
        if key not in groups:
            groups[key] = {"id": key, "label": row.get(name or field), "sales": None, "orders": 0}
        if row["net"] is not None:
            groups[key]["sales"] = (groups[key]["sales"] or ZERO) + row["net"]
        groups[key]["orders"] += 1
    return sorted(groups.values(), key=lambda row: (row["sales"] is None, -(row["sales"] or ZERO), str(row["label"])))


def products(lines, descending=True):
    groups = {}
    for row in lines:
        key = row["product_key"]
        if key not in groups:
            groups[key] = {"id": key, "label": row["product"], "sales": None, "units": ZERO, "lines": 0,
                           "category": row["category"], "category_ar": row.get("category_ar"),
                           "category_basis": row.get("category_basis"), "category_evidence": row.get("category_evidence")}
        if row["net"] is not None:
            groups[key]["sales"] = (groups[key]["sales"] or ZERO) + row["net"]
        groups[key]["units"] += row["quantity"] or ZERO
        groups[key]["lines"] += 1
    return sorted(groups.values(), key=lambda row: (row["sales"] is None, (-1 if descending else 1) * (row["sales"] or ZERO), str(row["label"])))


def percentile(values, point):
    ordered = sorted(values)
    if not ordered:
        return None
    position = (len(ordered) - 1) * point
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return float(ordered[lower]) + (float(ordered[upper]) - float(ordered[lower])) * (position - lower)


SEGMENTS = {
    "Champions": "Maintain service priority and monitor concentration.",
    "Loyal Customers": "Offer relevant replenishment or service reminders based on recorded purchases.",
    "Potential Loyalists": "Review recorded product preferences before planning a follow-up offer.",
    "New Customers": "Schedule a first post-purchase service follow-up through an approved channel.",
    "At Risk": "Review historical order cadence and prioritize a retention conversation.",
    "Inactive Customers": "Check account history before scheduling any reactivation activity.",
}


def customers(retail, sales, reference):
    if reference is None:
        return []
    by_customer = defaultdict(list)
    for invoice in sales:
        if invoice["customer_id"] != UNKNOWN and invoice["net"] is not None:
            by_customer[invoice["customer_id"]].append(invoice)
    if not by_customer:
        return []
    recent = {key: max(day(row["date"]) for row in rows) for key, rows in by_customer.items()}
    recency = {key: max(0, (reference - value).days) for key, value in recent.items()}
    monetary = {key: total(row["net"] for row in rows) for key, rows in by_customer.items()}
    recency_cut = max(7, percentile(list(recency.values()), .35))
    risk_cut = max(21, percentile(list(recency.values()), .70))
    inactive_cut = max(35, percentile(list(recency.values()), .90))
    value_cut = percentile(list(monetary.values()), .70)
    repeat_cut = max(2, percentile([len(rows) for rows in by_customer.values()], .70))
    contributed = total(monetary.values())
    result = []
    for key, rows in by_customer.items():
        frequency = len(rows)
        days_since = recency[key]
        value = monetary[key]
        if days_since >= inactive_cut:
            segment = "Inactive Customers"
        elif days_since >= risk_cut:
            segment = "At Risk"
        elif frequency >= repeat_cut and float(value) >= value_cut and days_since <= recency_cut:
            segment = "Champions"
        elif frequency >= repeat_cut:
            segment = "Loyal Customers"
        elif frequency == 1 and days_since <= recency_cut:
            segment = "New Customers"
        else:
            segment = "Potential Loyalists"
        preference = [item for item in products(retail.sales_lines(rows)) if item["sales"] is not None]
        result.append({
            "id": key, "customer": retail.display(retail.customers, key), "segment": segment,
            "last_purchase": recent[key], "recency": days_since, "frequency": frequency, "monetary": value,
            "repeat": frequency > 1, "average_basket": money(value / frequency),
            "contribution": rate(value, contributed), "preference": preference[0]["label"] if preference else None,
            "explanation": f"{days_since} days since last purchase, {frequency} eligible invoices, {fmt(value)} recorded merchandise.",
            "recommendation": SEGMENTS[segment],
        })
    return sorted(result, key=lambda row: -row["monetary"])


def vendor_metrics(retail, purchases, weights=(0.4, 0.35, 0.25)):
    by_supplier = defaultdict(list)
    for row in purchases:
        if row["eligible"]:
            by_supplier[row["supplier_id"]].append(row)
    expenditure = total(row["expenditure"] for rows in by_supplier.values() for row in rows)
    max_orders = max((len(rows) for rows in by_supplier.values()), default=0)
    max_products = max((len({eid(line, "product_id") for row in rows for line in row["lines"] if eid(line, "product_id")})
                        for rows in by_supplier.values()), default=0)
    result = []
    for key, rows in by_supplier.items():
        spending = total(row["expenditure"] for row in rows)
        quantity = total(row["quantity"] for row in rows)
        share = rate(spending, expenditure)
        sources = {eid(line, "product_id") for row in rows for line in row["lines"] if eid(line, "product_id") in retail.products}
        score = 100 * (
            weights[0] * len(rows) / max_orders
            + weights[1] * (len(sources) / max_products if max_products else 0)
            + weights[2] * (1 - float(share or 0) / 100)
        )
        linked = [row["paid"] for row in rows if row["paid"] is not None]
        product_history = defaultdict(list)
        for row in sorted(rows, key=lambda item: str(item["date"])):
            for line in row["lines"]:
                price = money(line.get("unit_cost"))
                if eid(line, "product_id") in sources and price is not None and price > ZERO:
                    product_history[eid(line, "product_id")].append((row["date"], price))
        comparisons = [
            rate(points[-1][1] - points[0][1], points[0][1])
            for points in product_history.values() if len(points) > 1 and points[-1][0] != points[0][0]
        ]
        party = retail.suppliers.get(key, {})
        result.append({
            "id": key, "supplier": retail.display(retail.suppliers, key), "party_type": party.get("type") or party.get("party_type"),
            "expenditure": spending, "transactions": len(rows), "quantity": quantity, "share": share,
            "average_purchase": money(spending / len(rows)), "linked_payments": total(linked) if linked else None,
            "linked_payment_coverage": rate(sum(bool(item["payments"]) for item in rows), len(rows)),
            "document_gap": total(row["unallocated"] for row in rows) if linked else None,
            "products": len(sources), "last_purchase": max((row["date"] for row in rows), default=None),
            "cost_change": median(comparisons) if comparisons else None,
            "score": round(score, 1), "lead_time": None,
            "action": "Review exposure and qualify alternate sourcing." if (share or ZERO) >= 25 else "Review comparable cost records before renegotiation.",
        })
    return sorted(result, key=lambda row: -row["expenditure"])


def stock(retail, scope, sales, current=True):
    balances = defaultdict(list)
    supplied = set()
    if scope.supplier:
        supplied = {eid(item, "product_id") for purchase in retail.rows("purchases")
                    if eligible(purchase) and retail.supplier_id(purchase) == scope.supplier
                    for item in retail.purchase_lines.get(eid(purchase), [])}
    for row in retail.rows("inventory"):
        key = eid(row, "product_id")
        if scope.category and scope.category != retail.catalog_category(key):
            continue
        if scope.product and scope.product != key:
            continue
        if scope.branch and scope.branch != retail.branch(row):
            continue
        if scope.supplier and not (
            retail.products.get(key, {}).get("supplier_id") == scope.supplier
            or key in supplied
        ):
            continue
        balances[key].append(row)
    active_dates = {invoice["date"] for invoice in sales if invoice["net"] is not None}
    lines = retail.sales_lines(sales)
    matched = defaultdict(list)
    for line in lines:
        if line["product_key"] in retail.products and line.get("stock_quantity", line["quantity"]) is not None:
            matched[line["product_key"]].append(line)
    movements = defaultdict(list)
    for row in retail.rows("movements"):
        if scope.branch is not None and scope.branch != retail.branch(row):
            continue
        parsed = day(row.get("date"))
        if parsed and (scope.end is None or parsed <= scope.end):
            movements[eid(row, "product_id")].append(parsed)
    result = []
    for key, rows in balances.items():
        product = retail.products.get(key, {})
        quantities = [decimal(row.get("quantity")) for row in rows]
        quantity = total(quantities) if any(amount is not None for amount in quantities) else None
        reference_cost = money(product.get("unit_cost"))
        book = money(quantity * reference_cost) if quantity is not None and reference_cost is not None and reference_cost > ZERO else None
        demand = matched.get(key, [])
        units = total(row.get("stock_quantity", row["quantity"]) for row in demand)
        velocity = units / len(active_dates) if len(active_dates) >= 7 and demand else None
        stock_days = quantity / velocity if quantity is not None and velocity else None
        reorder = max(ZERO, velocity * scope.lead_time - quantity) if quantity is not None and velocity else None
        last_movement = max(movements[key], default=None)
        last_sale = max((day(row["date"]) for row in demand), default=None)
        if quantity is None:
            review = "Quantity unavailable"
        elif quantity < 0:
            review = "Negative stock"
        elif quantity == 0:
            review = "Zero recorded stock"
        elif stock_days is not None and stock_days <= scope.lead_time:
            review = "Potential stockout"
        elif last_sale and retail.last and (retail.last - last_sale).days >= 30:
            review = "Slow-movement candidate"
        elif not last_sale:
            review = "No verified sales link"
        else:
            review = "Monitor"
        result.append({
            "id": key, "product": label(product, key or "Unclassified"), "quantity": quantity,
            "location": ", ".join(sorted({eid(row, "location_id") for row in rows if eid(row, "location_id")})) or None,
            "snapshot_date": max((str(row.get("date")) for row in rows if row.get("date")), default=None),
            "reference_unit_cost": reference_cost, "reference_exposure": book, "velocity": velocity,
            "stock_days": stock_days, "reorder_quantity": reorder, "last_movement": last_movement, "last_sale": last_sale,
            "recorded_balances": len(rows), "review": review,
        })
    status_rank = {"Negative stock": 0, "Zero recorded stock": 1, "Potential stockout": 2, "Slow-movement candidate": 3,
                   "Quantity unavailable": 4, "No verified sales link": 5, "Monitor": 6}
    return sorted(result, key=lambda row: (status_rank.get(row["review"], 7), -(row["reference_exposure"] or ZERO)))


def forecast(history, horizon):
    values = [float(row["sales"]) for row in history]
    if len(values) < 12:
        return {"history": history, "predictions": [], "models": [], "backtest": [], "selected": None, "holdout": 0}

    def naive(series):
        return series[-1]

    def moving(series):
        return mean(series[-5:])

    def exponential(series):
        level = series[0]
        for value in series[1:]:
            level = .30 * value + .70 * level
        return level

    candidates = {"Naive": naive, "Moving average (5 observations)": moving, "Exponential smoothing (α=0.30)": exponential}
    intervals = [(day(second["date"]) - day(first["date"])).days for first, second in zip(history, history[1:])]
    if len(values) >= 42 and all(interval == 1 for interval in intervals):
        candidates["Seasonal naive (7 days)"] = lambda series: series[-7]
    holdout = min(12, max(4, len(values) // 3))
    comparison = []
    candidates_records = {}
    for name, predict in candidates.items():
        answered = []
        residuals = []
        actual_total = 0
        for i in range(len(values) - holdout, len(values)):
            predicted = max(0.0, predict(values[:i]))
            sample = values[i]
            residuals.append(sample - predicted)
            actual_total += abs(sample)
            answered.append({"date": history[i]["date"], "actual": sample, "forecast": round(predicted, 2),
                             "error": round(sample - predicted, 2)})
        mae = mean(abs(point) for point in residuals)
        comparison.append({"id": name, "method": name, "mae": mae, "rmse": sqrt(mean(point**2 for point in residuals)),
                           "wape": 100 * sum(abs(point) for point in residuals) / actual_total if actual_total else None,
                           "bias": mean(-point for point in residuals), "test_observations": holdout})
        candidates_records[name] = (answered, residuals)
    comparison.sort(key=lambda row: (row["mae"], row["method"] != "Naive"))
    selected = comparison[0]["method"]
    answered, residuals = candidates_records[selected]
    best_predict = candidates[selected]
    residual_range = percentile([abs(point) for point in residuals], .80) if holdout >= 8 else None
    extension = values.copy()
    predicted = []
    for offset in range(1, horizon + 1):
        prediction = max(0.0, best_predict(extension))
        extension.append(prediction)
        uncertainty = residual_range * sqrt(offset) if residual_range is not None else None
        predicted.append({
            "step": f"+{offset}", "forecast": round(prediction, 2), "lower": round(max(0, prediction - uncertainty), 2) if uncertainty is not None else None,
            "upper": round(prediction + uncertainty, 2) if uncertainty is not None else None,
        })
    return {"history": history, "predictions": predicted, "models": comparison, "backtest": answered,
            "selected": selected, "holdout": holdout}


@lru_cache(maxsize=8)
def anomaly_predictions(features):
    from sklearn.ensemble import IsolationForest
    model = IsolationForest(n_estimators=64, max_samples=min(128, len(features)), contamination=.025, random_state=360, n_jobs=1)
    return tuple(model.fit_predict(features))


def alerts(retail, invoice_rows, sales, styles, vendor_rows, stock_rows, reference):
    entries = []

    def add(rule, entity, key, severity, title, evidence, action, method="Deterministic rule", certainty="Rule matched"):
        identity = sha256(f"{rule}|{entity}|{key}".encode()).hexdigest()[:24]
        entries.append({
            "id": identity, "rule": rule, "entity": entity, "record_id": key, "severity": severity,
            "title": title, "impact": evidence, "evidence": evidence, "method": method,
            "action": action, "certainty": certainty, "status": "open", "owner": None,
        })

    eligible_invoices = [row for row in invoice_rows if row["eligible"]]
    sales_amounts = [float(row["net"]) for row in sales if row["net"] is not None]
    central = median(sales_amounts) if len(sales_amounts) >= 12 else None
    mad = median(abs(value - central) for value in sales_amounts) if central is not None else None
    repeats = defaultdict(list)
    for row in eligible_invoices:
        if row["header_residual"] not in (None, ZERO) or (row["item_residual"] not in (None, ZERO) and not row["amount_only"]):
            add("invoice_reconciliation", "invoices", row["id"], "critical", "Invoice reconciliation difference",
                f"Header residual {fmt(row['header_residual'])}; item residual {fmt(row['item_residual'])}.",
                "Check the invoice components against the captured document.")
        if row["overpayment"] and row["overpayment"] > ZERO:
            add("invoice_overpayment", "invoices", row["id"], "high", "Recorded receipts exceed billed amount",
                f"Linked receipt allocations exceed the bill by {fmt(row['overpayment'])}.",
                "Reconcile the payment records and check whether an adjustment exists.")
        net, subtotal = row["net"], row["subtotal"]
        if subtotal and row["discount"] and row["discount"] / subtotal >= decimal(".20"):
            add("high_discount", "invoices", row["id"], "medium", "Discount of at least 20%",
                f"Invoice-level discount {fmt(row['discount'])} on {fmt(subtotal)} subtotal.",
                "Review the recorded discount authorization.")
        if row["party_type"] == "customer" and net is not None and mad and float(net) > central + 4.5 * 1.4826 * mad:
            add("invoice_value", "invoices", row["id"], "medium", "Unusual customer invoice value",
                f"Invoice merchandise {fmt(net)} compared with cohort median {fmt(central)}.",
                "Compare with original invoice and commercial terms.", "Median absolute deviation", "Statistical signal")
        if row["party_type"] == "customer" and row["balance"] and row["due_date"] and reference:
            due = day(row["due_date"])
            if due and due < reference:
                add("overdue_invoice", "invoices", row["id"], "medium", "Invoice balance past recorded due date",
                    f"{fmt(row['balance'])} apparent document balance and due date {due}.",
                    "Confirm external settlements and agree a collection action.")
        if row["customer_id"] != UNKNOWN and row["billed"] is not None and row["lines"]:
            signature = tuple(sorted((line["product_key"], str(line["quantity"]), str(line["line_total"])) for line in row["lines"]))
            repeats[(row["customer_id"], row["date"], row["billed"], signature)].append(row)
    for group in repeats.values():
        if len(group) > 1:
            ids = ", ".join(row["number"] for row in group)
            add("possible_repeat_invoice", "invoices", group[0]["id"], "medium", "Similar customer invoices on the same date",
                f"Invoices {ids} share customer, date, billed value and line signature.",
                "Confirm whether the source records reflect legitimate repeated transactions.")
    cost_gaps = [row for row in sales if any(line["recorded_cost"] is None for line in row["lines"])]
    if cost_gaps:
        add("missing_invoice_cost", "invoices", cost_gaps[0]["id"], "high", "Recorded sales costs missing",
            f"{len(cost_gaps)} selected customer invoices contain at least one uncosted line.",
            "Capture historically valid line costs and verify SKU attribution before calculating margin.")
    for row in stock_rows:
        state = row["review"]
        if state in {"Negative stock", "Potential stockout", "Zero recorded stock", "Slow-movement candidate"}:
            add("stock_" + normalized(state).replace(" ", "_"), "inventory", row["id"],
                "high" if state == "Negative stock" else "medium", state,
                f"{row['product']} shows {row['quantity']} recorded stock units at the available snapshot.",
                "Verify stock on hand before making a replenishment or liquidation decision.")
    for row in styles:
        if row["segment"] in {"At Risk", "Inactive Customers"}:
            add("customer_inactivity", "customers", row["id"], "medium", "Customer inactivity signal",
                f"{row['customer']} last purchased {row['recency']} days before the reference date.",
                row["recommendation"], "RFM recency and frequency", "Cohort rule matched")
    for row in vendor_rows:
        if (row["share"] or ZERO) >= 25:
            add("vendor_exposure", "suppliers", row["id"], "high", "Supplier exposure exceeds 25%",
                f"{row['supplier']} represents {float(row['share']):.1f}% of eligible purchases in scope.",
                "Review purchasing dependency, payment allocations and alternative supply.")
        if (row["cost_change"] or ZERO) >= 20 and row["products"] >= 2:
            add("vendor_cost_change", "suppliers", row["id"], "medium", "Recorded purchase unit costs increased",
                f"{row['supplier']} has a {float(row['cost_change']):.1f}% median change among comparable records.",
                "Verify matching products and dated prices before renegotiating.")
    active_daily = sorted((row for row in grouped_sales(sales, "date") if row["sales"] is not None), key=lambda row: row["label"])
    if len(active_daily) >= 12:
        recent = mean(float(row["sales"]) for row in active_daily[-4:])
        earlier = mean(float(row["sales"]) for row in active_daily[-8:-4])
        if earlier > 0 and abs(recent / earlier - 1) >= .35:
            add("sales_shift", "invoices", sales[-1]["id"], "medium", "Customer sales shifted across observed days",
                f"Mean observed-day sales changed by {100 * (recent / earlier - 1):+.1f}% across two four-day windows.",
                "Review invoice volume, product mix and activity coverage before attributing the change.",
                "Observed-window comparison", "Monitoring signal")
    if len(sales_amounts) >= 80 and len(set(sales_amounts)) >= 20:
        try:
            from sklearn.ensemble import IsolationForest
        except ImportError:
            IsolationForest = None
        if IsolationForest is not None:
            observations = [row for row in sales if row["net"] is not None and row["subtotal"] and row["lines"]]
            if len(observations) >= 80:
                features = [[float(row["net"]), len(row["lines"]), float(row["discount"] / row["subtotal"])] for row in observations]
                results = anomaly_predictions(tuple(map(tuple, features)))
                for row, result in zip(observations, results):
                    if result == -1:
                        add("invoice_outlier_model", "invoices", row["id"], "medium", "Unusual invoice pattern",
                            f"{fmt(row['net'])}, {len(row['lines'])} lines and {float(row['discount'] / row['subtotal']):.1%} discount share.",
                            "Inspect invoice context and underlying documents.", "Isolation Forest", "Exploratory model signal")
    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    return sorted(entries, key=lambda row: (severity_order[row["severity"]], row["title"], row["id"]))
