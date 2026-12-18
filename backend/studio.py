"""Evidence for the interactive workspaces. All inputs are already scoped by Reports."""
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from itertools import combinations
from statistics import median
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field

from . import commerce, planning
from .business import UNKNOWN, Scope, day, eid, money, observed, total, uses_egp
from .views import sales_trend

PAGES = {"universe", "timeline", "dna", "leakage", "radar", "twin", "memory",
         "landscape", "affinity", "predict", "experiments"}


def baskets(sales):
    counts, pairs = Counter(), Counter()
    documents = 0
    for invoice in sales:
        items = sorted({row["product_key"] for row in invoice["lines"] if row["quantity"]})
        if not items:
            continue
        documents += 1
        counts.update(items)
        pairs.update(combinations(items, 2))
    rules = []
    for (left, right), count in pairs.most_common():
        if count < 2:
            continue
        rules.append({"a": left, "b": right, "count": count, "support": count / documents,
                      "forward": count / counts[left], "reverse": count / counts[right],
                      "lift": count * documents / (counts[left] * counts[right])})
    return {"documents": documents, "rules": rules}


def retention(sales):
    """Non-overlapping seven-observation targets, with an untouched last window."""
    days = sorted({row["date"] for row in sales if row["date"]})
    histories = defaultdict(list)
    index = {value: i for i, value in enumerate(days)}
    for row in sales:
        if row["customer_id"] not in (UNKNOWN, None, "") and row["date"] in index:
            histories[row["customer_id"]].append(index[row["date"]])
    if len(days) < 21 or len(histories) < 10:
        return None

    def examples(end):
        for customer, visits in histories.items():
            past = [value for value in visits if value < end]
            if past:
                yield customer, [end - max(past), len(past), len(set(past))], int(any(end <= n < end + 7 for n in visits))

    train = [item for end in range(len(days) - 14, 6, -7) for item in examples(end)]
    test = list(examples(len(days) - 7))
    if len(train) < 20 or len(test) < 10 or len({y for _, _, y in train}) < 2:
        return None
    from sklearn.linear_model import LogisticRegression
    model = LogisticRegression(max_iter=500)
    model.fit([x for _, x, _ in train], [y for _, _, y in train])
    prior = sum(y for _, _, y in train) / len(train)
    probabilities = model.predict_proba([x for _, x, _ in test])[:, 1]
    loss = sum((float(p) - y) ** 2 for p, (_, _, y) in zip(probabilities, test)) / len(test)
    baseline = sum((prior - y) ** 2 for _, _, y in test) / len(test)
    future = list(examples(len(days)))
    estimate = float(model.predict_proba([x for _, x, _ in future])[:, 1].mean()) if loss < baseline else prior
    return {"loss": loss, "baseline": baseline, "count": len(test), "estimate": estimate}


def history(report):
    rows = sales_trend(report.sales)
    branches = defaultdict(dict)
    for sale in report.sales:
        if sale["net"] is not None:
            group = branches[str(sale["date"])].setdefault(
                sale["branch_id"], {"name": sale["branch"], "sales": 0})
            group["sales"] += sale["net"]
    for i, row in enumerate(rows):
        row["branches"] = branches[row["date"]]
        past = [point["sales"] for point in rows[max(0, i-14):i]]
        row["unusual"] = False
        if len(past) >= 7:
            center = median(past)
            spread = median(abs(value - center) for value in past)
            row["unusual"] = bool(spread and abs(row["sales"] - center) > 3 * spread)
    return rows


def measures(report, rows):
    customers = [r for r in report.return_rows if r["party_type"] == "customer"]
    expenses = [money(row.get("amount")) for row in report.retail.rows("expenses")
                if report.scope.contains(row.get("date")) and uses_egp(row)
                and (not report.scope.branch or report.scope.branch == report.retail.branch(row))]
    priced = [row for row in report.sales if row["net"] is not None]
    return {"sales": report.customer_revenue(), "subtotal": observed(r["subtotal"] for r in priced),
            "discount": observed(r["discount"] for r in priced), "adjusted": report.return_adjusted(),
            "returns": len(customers), "expenses": observed(expenses), "costs": report.costs(),
            "balance": report.operating_brief()["sales"]["open"], "days": len(rows),
            "orders": len(report.sales), "priced": len(priced)}


def records(report):
    invoices = []
    items = {}
    for sale in report.sales:
        invoice = {key: sale[key] for key in ("id", "date", "number", "customer", "customer_id", "branch",
                                                "net", "discount", "balance")}
        invoice["lines"] = []
        for row in sale["lines"]:
            key = row["product_key"]
            items[key] = {"id": key, "name": row["product"], "category": row["category"],
                          "category_ar": row["category_ar"], "category_id": row["category_id"]}
            invoice["lines"].append({"key": key, "date": sale["date"], "units": row["quantity"], "stock_units": row["stock_quantity"],
                                     "sales": row["net"], "cost": row["recorded_cost"]})
        invoices.append(invoice)
    return invoices, items


def profiles(report, items):
    stock = {row["id"]: row for row in report.stock_rows}
    products = commerce.catalogue(report)
    catalog_ids = {item["id"] for item in products}
    supplied = defaultdict(set)
    returns = Counter()
    for purchase in report.purchases:
        if purchase["eligible"] and purchase["supplier_id"] in report.retail.suppliers:
            for line in purchase["lines"]:
                supplied[eid(line, "product_id")].add(purchase["supplier_id"])
    for event in report.return_rows:
        if event["party_type"] == "customer":
            for key in {eid(line, "product_id") for line in report.retail.return_lines.get(event["id"], [])
                        if "return" in str(line.get("kind")).lower()}:
                returns[key] += 1
    for product in products:
        key = product["id"]
        info = stock.get(key, {})
        raw = report.retail.products[key]
        vendor = eid(raw, "supplier_id")
        if not report.scope.supplier and vendor in report.retail.suppliers:
            supplied[key].add(vendor)
        last = day(info.get("last_movement"))
        ref = report.reference
        product.update(velocity=info.get("velocity"), unit_cost=info.get("reference_unit_cost"),
                       idle=(ref-last).days if last and ref and last <= ref else None,
                       suppliers=[{"id": vendor_id, "name": report.retail.display(report.retail.suppliers, vendor_id)}
                                  for vendor_id in sorted(supplied[key])], returns=returns.get(key), catalog=True,
                       variant=raw.get("variant") or raw.get("variant_id"))
    products.extend(dict(item, catalog=False) for key, item in items.items() if key not in catalog_ids)
    return products


def predictions(report, rows):
    output = {"revenue": planning.forecast(rows, report.scope.horizon), "retention": retention(report.sales)}
    units = defaultdict(list)
    for line in report.lines:
        if line["quantity"] is not None:
            units[line["date"]].append(line["quantity"])
    demand = [{"date": date, "sales": total(values)} for date, values in sorted(units.items()) if date]
    output["demand"] = planning.forecast(demand, report.scope.horizon)
    output["product_forecasts"] = {}
    for key in {r["product_key"] for r in report.lines}:
        daily = defaultdict(list)
        for row in report.lines:
            if row["product_key"] == key and row["date"] and row["stock_quantity"] is not None:
                daily[row["date"]].append(row["stock_quantity"])
        if len(daily) >= 12:
            series = [{"date": dt, "sales": total(qty)} for dt, qty in sorted(daily.items())]
            output["product_forecasts"][key] = planning.forecast(series, report.scope.horizon)
    return output


def content(page, report):
    rows = history(report)
    data = {"history": rows, "summary": measures(report, rows), "data_version": commerce.version(report),
            "tables": [], "horizon": report.scope.horizon}
    if page == "assistant":
        totals, names = Counter(), {}
        for line in report.lines:
            if line["net"] is not None:
                key = line["product_key"]
                names[key] = line["product"]
                totals[key] += line["net"]
        data["leaders"] = [{"name": names[key], "sales": value} for key, value in totals.most_common(4)]
        data["revenue"] = planning.forecast(rows, report.scope.horizon)
        return data
    invoices, items = records(report)
    data["invoices"] = invoices
    if page in {"universe", "dna", "landscape", "affinity", "predict", "radar"}:
        data["products"] = profiles(report, items)
    if page in {"affinity", "dna", "radar"}:
        data.update(baskets(report.sales))
    if page in {"predict", "dna"}:
        data.update(predictions(report, rows))
    if page == "timeline":
        data["revenue"] = planning.forecast(rows, report.scope.horizon)
    if page == "predict":
        data["signals"] = [{k: entry[k] for k in ("title", "method", "evidence", "record_id")}
                           for entry in report.all_alerts if entry["entity"] == "invoices"]
    return data


class Experiment(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    key: UUID
    version: str = Field(min_length=3, max_length=300)
    kind: Literal["promotion", "price", "bundle", "display"]
    name: str = Field(min_length=2, max_length=120)
    assumption: str = Field(min_length=3, max_length=500)
    start: date = Field(ge=date(1901, 1, 1), le=date(9998, 1, 1))
    days: int = Field(ge=1, le=180)
    target: float = Field(ge=-100, le=10000, allow_inf_nan=False)
    branch: str | None = Field(default=None, max_length=180)
    product: str | None = Field(default=None, max_length=180)


def write_experiment(connection_factory, report, body, actor):
    if not body.version or body.version != commerce.version(report):
        raise HTTPException(409, "حدّث البيانات قبل الحفظ")
    if ((body.branch and body.branch not in report.retail.branches)
            or (body.product and body.product not in report.retail.catalog)):
        raise HTTPException(422, "راجع نطاق التجربة")
    payload = body.model_dump_json(exclude={"version", "key"})
    with closing(connection_factory()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        old = conn.execute("SELECT payload FROM studio_experiments WHERE id=?", (str(body.key),)).fetchone()
        if old and old[0] != payload:
            raise HTTPException(409, "تعارض في بيانات التجربة")
        conn.execute("INSERT OR IGNORE INTO studio_experiments VALUES (?,?,?,?,?)",
                     (str(body.key), payload, actor, datetime.now(timezone.utc).isoformat(), body.version))
    return {"id": str(body.key)}


def experiments(connection_factory, report):
    import json
    with closing(connection_factory()) as conn:
        rows = conn.execute("SELECT * FROM studio_experiments ORDER BY created DESC").fetchall()
    result = []
    for row in rows:
        item = json.loads(row["payload"])
        start = date.fromisoformat(item["start"])
        end = start + timedelta(days=item["days"] - 1)
        length = min(item["days"], max(0, ((report.retail.last or date.min) - start).days + 1))

        def period(first):
            if not length or not report.retail.first or first < report.retail.first:
                return {"sales": None, "days": 0}
            scope = Scope(start=first, end=first + timedelta(days=length-1), branch=item["branch"], product=item["product"])
            trend = sales_trend(report.retail.sales(report.retail.invoice_records(scope)))
            return {"sales": observed(point["sales"] for point in trend), "days": len(trend)}

        result.append({**item, "end": end, "elapsed": length, "before": period(start-timedelta(days=length)),
                       "during": period(start), "created": row["created"],
                       "branch_name": report.retail.display(report.retail.branches, item["branch"]) if item["branch"] else None,
                       "product_name": report.retail.catalog.get(item["product"]) if item["product"] else None})
    return result
