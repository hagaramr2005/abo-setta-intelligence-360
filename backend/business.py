"""Financial measures over the sanitized warehouse snapshot."""

from collections import defaultdict
from copy import copy
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from hashlib import sha256
from unicodedata import normalize

from .taxonomy import catalog, classify_description, match_text, taxonomy_labels


ZERO = Decimal(0)
CENT = Decimal("0.01")
UNKNOWN = "__unknown__"
EXCLUDED_STATUS = {"cancelled", "canceled", "void", "voided", "draft", "deleted", "rejected"}
EGP_METHODS = {"كاش": "Cash", "cash": "Cash", "instapay": "InstaPay", "انستا باي": "InstaPay",
               "محفظة": "Mobile wallet", "wallet": "Mobile wallet", "mobile wallet": "Mobile wallet"}


def decimal(value):
    if value is None or value == "" or isinstance(value, bool):
        return None
    try:
        number = Decimal(str(value))
        return number if number.is_finite() and abs(number) < 10**14 else None
    except InvalidOperation:
        return None


def money(value):
    number = decimal(value)
    return None if number is None else number.quantize(CENT, rounding=ROUND_HALF_UP)


def total(values):
    return sum((value for value in values if value is not None), ZERO)


def rate(numerator, denominator):
    return numerator / denominator * 100 if denominator else None


def fmt(value, unit="EGP"):
    return "Unavailable" if value is None else f"{value:,.2f} {unit}"


def day(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def normalized(text):
    return " ".join(normalize("NFKC", str(text or "")).split()).casefold()


def label(record, fallback="Unassigned"):
    return record.get("name") or record.get("label") or fallback


def keyed(rows, field="id"):
    indexed = defaultdict(list)
    for row in rows:
        if row.get(field) is not None:
            indexed[str(row[field])].append(row)
    return indexed


def eid(record, field="id"):
    return str(record.get(field) or "")


def status(record):
    return normalized(record.get("status")) or "unspecified"


def is_excluded(record):
    return (
        status(record) in EXCLUDED_STATUS
        or normalized(record.get("is_draft")) in {"true", "1", "yes"}
        or normalized(record.get("archived")) in {"true", "1", "yes"}
    )


def uses_egp(record):
    return normalized(record.get("currency")) in {"", "egp", "e£", "جنيه مصري", "ج.م", "جنيه"}


def observed(amounts):
    values = [amount for amount in amounts if amount is not None]
    return total(values) if values else None


def eligible(record):
    amount = money(record.get("total"))
    return (
        not is_excluded(record)
        and day(record.get("date")) is not None
        and amount is not None and amount >= 0
        and uses_egp(record)
    )


@dataclass(frozen=True)
class Scope:
    start: date | None = None
    end: date | None = None
    branch: str | None = None
    customer: str | None = None
    product: str | None = None
    supplier: str | None = None
    representative: str | None = None
    status: str | None = None
    horizon: int = 7
    lead_time: int = 14
    category: str | None = None

    def contains(self, value):
        parsed = day(value)
        return parsed is not None and (self.start is None or self.start <= parsed) and (self.end is None or parsed <= self.end)

    def earlier(self, first, last):
        first, last = self.start or first, self.end or last
        if not first or not last:
            return None
        return replace(self, start=first - (last - first) - timedelta(days=1), end=first - timedelta(days=1))


class Retail:
    def __init__(self, snapshot):
        self.data = snapshot
        self.invoice_links = {}
        self.customers = self.index("customers")
        self.suppliers = self.index("suppliers")
        self.branches = self.index("branches")
        self.representatives = self.index("sales")
        self.products = self.index("products")
        self.invoices = self.index("invoices")
        self.purchases = self.index("purchases")
        self.lines = keyed(self.rows("invoice_items"), "invoice_id")
        self.invoice_payments = keyed(self.rows("invoice_payments"), "invoice_id")
        self.purchase_lines = keyed(self.rows("purchase_items"), "purchase_id")
        self.purchase_payments = keyed(self.rows("purchase_payments"), "purchase_id")
        self.return_lines = keyed(self.rows("return_items"), "return_id")
        self.invoice_returns = keyed(self.rows("returns"), "invoice_id")
        self.product_categories = {row["id"]: row for row in catalog(self)}
        self.representative_names = defaultdict(set)
        for key, row in self.representatives.items():
            if name := match_text(row.get("name")):
                self.representative_names[name].add(key)
        self.party_branches = defaultdict(set)
        for invoice in self.invoices.values():
            branch = self.branch(invoice)
            party = self.invoice_party(invoice)
            if branch != UNKNOWN and party[1] != UNKNOWN and eligible(invoice):
                self.party_branches[party].add(branch)
        dates = sorted({parsed for row in self.rows("invoices") if eligible(row) for parsed in [day(row.get("date"))]})
        self.first = dates[0] if dates else None
        self.last = dates[-1] if dates else None
        self.catalog = {key: label(item, key) for key, item in self.products.items()}
        for row in self.rows("invoice_items"):
            product = self.product_key(row)
            if product.startswith("manual-"):
                self.catalog.setdefault(product, f"{label(row)} · manual description")

    def with_taxonomy(self, classifications):
        configured = copy(self)
        configured.product_categories = {row["id"]: row for row in classifications}
        return configured

    def with_invoice_links(self, links):
        configured = copy(self)
        configured.invoice_links = links
        return configured

    def invoice_link(self, kind, subject):
        row = self.invoice_links.get((kind, subject), {})
        return {} if row.get("decision") == "clear" else row

    def rows(self, store):
        return self.data.get(store, [])

    def index(self, store):
        return {eid(row): row for row in self.rows(store) if eid(row)}

    def raw_product_key(self, row):
        product = eid(row, "product_id")
        if product in self.products and normalized(row.get("manual")) not in {"true", "1", "yes"}:
            return product
        name = normalized(row.get("name"))
        return "manual-" + sha256(name.encode()).hexdigest()[:20] if name else UNKNOWN

    def product_key(self, row):
        return self.raw_product_key(row)

    def source_line_key(self, row):
        position = row.get("source_position")
        return f"line:{position}" if position is not None else f"line:{eid(row, 'invoice_id')}/{eid(row)}"

    def display(self, dimension, key, fallback="Unassigned"):
        return label(dimension.get(key, {}), fallback)

    def branch(self, record):
        key = eid(record, "branch_id")
        return key if key in self.branches else UNKNOWN

    def representative_evidence(self, record):
        key = eid(record, "sales_rep_id")
        if key in self.representatives:
            return key, "invoice_rep_id"
        decision = self.invoice_link("representative", eid(record))
        if decision.get("decision") == "entry_operator":
            return UNKNOWN, "entry_operator_approved"
        if (approved := decision.get("target_id")) in self.representatives:
            return approved, "approved_representative"
        matches = self.representative_names.get(match_text(record.get("recorded_sales_name")), set())
        if not key and len(matches) == 1:
            return next(iter(matches)), "exact_rep_name"
        return UNKNOWN, "recorded_rep_label" if record.get("recorded_sales_name") else "missing_rep"

    def representative(self, record):
        return self.representative_evidence(record)[0]

    def party_type(self, row):
        party_type = normalized(row.get("party_type"))
        if not party_type and eid(row, "customer_id") in self.customers:
            return "customer"
        return party_type or UNKNOWN

    def customer_id(self, row):
        if self.party_type(row) != "customer":
            return UNKNOWN
        key = eid(row, "party_id") or eid(row, "customer_id")
        return key if key in self.customers else UNKNOWN

    def supplier_id(self, row):
        explicit = eid(row, "supplier_id")
        if explicit in self.suppliers:
            return explicit
        party = eid(row, "party_id")
        if self.party_type(row) in {"supplier", "importer"} and party in self.suppliers:
            return party
        return UNKNOWN

    def invoice_party(self, row):
        kind = self.party_type(row)
        return kind, self.customer_id(row) if kind == "customer" else self.supplier_id(row)

    def invoice_branch(self, row):
        recorded = self.branch(row)
        approved = self.invoice_link("branch", eid(row)).get("target_id")
        return approved if recorded == UNKNOWN and approved in self.branches else recorded

    def branch_evidence(self, row):
        branch = self.invoice_branch(row)
        if branch != UNKNOWN:
            return branch, "approved_invoice_branch" if self.branch(row) == UNKNOWN else "invoice_branch"
        party = self.invoice_party(row)
        observed = self.party_branches.get(party, set())
        if len(observed) == 1:
            return next(iter(observed)), "other_invoices_branch"
        if len(observed) > 1:
            return UNKNOWN, "conflicting_party_branches"
        kind, key = party
        if kind == "customer":
            assigned = self.branch(self.customers.get(key, {}))
            if assigned != UNKNOWN:
                return assigned, "customer_default_branch"
        return UNKNOWN, "missing_branch"

    def line_classification(self, product_key, description):
        classification = self.product_categories.get(product_key)
        if classification and classification.get("category"):
            category = classification["category"]
            category_id = f"source:{classification['source_category_id']}" if category == "source" else category
            return {"category_id": category_id,
                    "category": classification.get("category_label") or classification["source_category"],
                    "category_ar": classification.get("category_ar") or classification.get("source_category"),
                    "category_basis": classification["method"], "category_evidence": classification["evidence"]}
        if classification and classification["method"] == "human_review":
            category, method, evidence = "needs_description", "human_review", []
        else:
            category, _, method, evidence = classify_description(description)
        labels = taxonomy_labels(category, None)
        return {"category_id": category, "category": labels["category_label"], "category_ar": labels["category_ar"],
                "category_basis": method, "category_evidence": ", ".join(evidence)}

    def catalog_category(self, product):
        return self.line_classification(product, self.catalog.get(product, ""))["category_id"]

    def matches_line(self, line, scope):
        return (scope.product is None or line["product_key"] == scope.product) and (
            scope.category is None or line["category_id"] == scope.category)

    def matches_purchase_line(self, line, scope):
        key = self.product_key(line)
        return (scope.product is None or scope.product == key) and (scope.category is None or self.catalog_category(key) == scope.category)

    def includes_invoice(self, row, scope):
        return (
            scope.contains(row.get("date"))
            and (scope.branch is None or scope.branch == self.invoice_branch(row))
            and (scope.customer is None or (self.party_type(row) == "customer" and scope.customer == self.customer_id(row)))
            and (scope.representative is None or scope.representative == self.representative(row))
            and (scope.status is None or scope.status == status(row))
            and (scope.supplier is None or scope.supplier == self.supplier_id(row))
            and (not (scope.product or scope.category) or any(self.matches_line(line, scope) for line in self.line_rows(row)))
        )

    def includes_purchase(self, row, scope):
        return (
            scope.contains(row.get("date"))
            and (scope.branch is None or scope.branch == self.branch(row))
            and (scope.supplier is None or scope.supplier == self.supplier_id(row))
            and (scope.status is None or scope.status == status(row))
            and (not (scope.product or scope.category) or any(
                self.matches_purchase_line(item, scope) for item in self.purchase_lines.get(eid(row), [])
            ))
        )

    def return_amount(self, row):
        returned = money(row.get("returned_value"))
        replacement = money(row.get("replacement_value"))
        if returned is not None and replacement is not None and returned >= ZERO and replacement >= ZERO:
            return returned - replacement
        return None

    def return_events(self, scope):
        result = []
        for row in self.rows("returns"):
            invoice = self.invoices.get(eid(row, "invoice_id"), {})
            if not scope.contains(row.get("date")) or is_excluded(row) or not uses_egp(row):
                continue
            if invoice and not eligible(invoice):
                continue
            if not invoice and any((scope.customer, scope.branch, scope.representative, scope.supplier, scope.status)):
                continue
            if invoice and not self.includes_invoice(invoice, replace(scope, start=None, end=None, product=None, category=None)):
                continue
            adjustment = self.return_amount(row)
            if scope.product or scope.category:
                children = self.return_lines.get(eid(row), [])
                selected = [item for item in children if self.matches_purchase_line(item, scope)]
                if not selected:
                    continue
                if len(selected) != len(children):
                    adjustment = None
            result.append({
                "id": eid(row), "invoice_id": eid(row, "invoice_id"), "date": row.get("date"),
                "party_type": self.party_type(invoice) if invoice else normalized(row.get("party_type")) or UNKNOWN,
                "type": row.get("type"), "returned_value": money(row.get("returned_value")),
                "replacement_value": money(row.get("replacement_value")), "net_adjustment": adjustment,
                "cash_effect": money(row.get("cash_effect")), "profit_effect": money(row.get("profit_effect")),
            })
        return result

    def payment_rows(self, invoice, scope, account_type="invoice"):
        key = eid(invoice)
        payments = self.invoice_payments if account_type == "invoice" else self.purchase_payments
        as_of = scope.end
        selected = []
        for row in payments.get(key, []):
            amount = money(row.get("amount"))
            payment_day = day(row.get("date"))
            if is_excluded(row) or not uses_egp(row) or amount is None:
                continue
            if as_of and (payment_day is None or payment_day > as_of):
                continue
            selected.append({
                "id": eid(row), f"{account_type}_id": key, "date": row.get("date"), "amount": amount,
                "payment_method": EGP_METHODS.get(normalized(row.get("payment_method")), row.get("payment_method") or "Unspecified"),
                "source_payment_method": row.get("payment_method"), "source": row.get("source"),
                "receipt_number": row.get("receipt_number"), "party_type": self.party_type(invoice),
            })
        return selected

    def line_rows(self, invoice):
        key = eid(invoice)
        for row in self.lines.get(key, []):
            raw_key = self.raw_product_key(row)
            source_key = self.source_line_key(row)
            source_description = label(row, self.display(self.products, eid(row, "product_id"), "Unclassified"))
            split = self.invoice_link("split_line", source_key)
            if split:
                for ordinal, item in enumerate(split["components"], 1):
                    part_id = item["product_id"]
                    name = self.display(self.products, part_id)
                    yield {"id": f"{eid(row)}:component:{ordinal}", "invoice_id": key,
                           "product_key": part_id, "product_id": part_id, "product": name,
                           "source_key": source_key, "source_description": source_description, "link_source": "approved_split",
                           "date": invoice.get("date"), "quantity": decimal(item["quantity"]), "stock_quantity": decimal(item["quantity"]),
                           "gross": money(item["line_amount"]), "line_total": money(item["line_amount"]),
                           "unit_cost": None, "recorded_cost": None, **self.line_classification(part_id, name)}
                continue
            quantity = decimal(row.get("quantity"))
            price = decimal(row.get("unit_price"))
            gross = money(quantity * price) if quantity is not None and price is not None and quantity > ZERO else None
            line_total = money(row.get("total"))
            if line_total is None and gross is not None:
                line_total = gross - (money(row.get("discount")) or ZERO)
            cost = decimal(row.get("unit_cost"))
            alias = self.invoice_link("product_alias", raw_key)
            product_key = alias.get("target_id") or raw_key
            description = self.display(self.products, product_key) if alias else source_description
            stock_quantity = quantity if not alias or alias.get("unit_compatible") else None
            yield {
                "id": eid(row), "invoice_id": key, "product_key": product_key,
                "product_id": alias.get("target_id") if alias else row.get("product_id"), "product": description,
                "source_description": source_description, "source_key": source_key,
                "manual_key": raw_key if raw_key.startswith("manual-") else None,
                "link_source": "approved_product_alias" if alias else None,
                "date": invoice.get("date"), "quantity": quantity if quantity is not None and quantity > ZERO else None,
                "stock_quantity": stock_quantity if stock_quantity is not None and stock_quantity > ZERO else None,
                "gross": gross, "line_total": line_total, "unit_cost": cost if cost is not None and cost > ZERO else None,
                "recorded_cost": money(cost * quantity) if cost is not None and cost > ZERO and quantity is not None and quantity > ZERO else None,
                **self.line_classification(product_key, description),
            }

    def invoice_record(self, invoice, scope):
        key = eid(invoice)
        all_lines = list(self.line_rows(invoice))
        line_scope = bool(scope.product or scope.category)
        selected_lines = [row for row in all_lines if self.matches_line(row, scope)]
        subtotal = money(invoice.get("subtotal"))
        total_amount = money(invoice.get("total"))
        discount = money(invoice.get("discount")) or ZERO
        shipping = money(invoice.get("shipping")) or ZERO
        tax = money(invoice.get("tax")) or ZERO
        net = subtotal - discount if subtotal is not None else None
        expected = net + shipping + tax if net is not None else None
        residual = total_amount - expected if total_amount is not None and expected is not None else None
        item_total = observed(row["line_total"] for row in all_lines)
        has_complete_lines = bool(all_lines) and all(row["line_total"] is not None for row in all_lines)
        item_residual = subtotal - item_total if subtotal is not None and item_total is not None else None
        itemized = has_complete_lines and item_residual == ZERO and (
            subtotal > ZERO or (subtotal == ZERO and discount == ZERO))
        selected_amount = total(row["line_total"] for row in selected_lines)
        allocations = ZERO
        running_amount = ZERO
        for row in all_lines:
            row["net"] = None
            if itemized:
                running_amount += row["line_total"]
                allocated_through_line = money(discount * running_amount / subtotal) if subtotal else ZERO
                row["net"] = row["line_total"] - allocated_through_line + allocations
                allocations = allocated_through_line
        scoped_discount = total(row["line_total"] - row["net"] for row in selected_lines if row["net"] is not None)
        payments = self.payment_rows(invoice, scope)
        paid = total(row["amount"] for row in payments)
        if not payments and not self.invoice_payments.get(key) and money(invoice.get("paid")) is not None:
            paid = money(invoice.get("paid"))
        balance = max(ZERO, total_amount - paid) if total_amount is not None else None
        branch_key = self.invoice_branch(invoice)
        customer_key = self.customer_id(invoice)
        supplier_key = self.supplier_id(invoice)
        sales_key, rep_basis = self.representative_evidence(invoice)
        branch_presented, branch_basis = self.branch_evidence(invoice)
        suggestion = self.display(self.branches, branch_presented, "Branch not recorded")
        rep_label = invoice.get("recorded_sales_name")
        party = self.party_type(invoice)
        return {
            "id": key, "number": invoice.get("invoice_number") or invoice.get("number") or key, "date": invoice.get("date"),
            "due_date": invoice.get("due_date"), "status": status(invoice), "party_type": party,
            "customer_id": customer_key, "customer": self.display(self.customers, customer_key),
            "supplier_id": supplier_key, "supplier": self.display(self.suppliers, supplier_key),
            "account_party": (self.display(self.suppliers, supplier_key, "Party not recorded") if party in {"supplier", "importer"}
                              else self.display(self.customers, customer_key, "Party not recorded")),
            "branch_id": branch_key, "branch": self.display(self.branches, branch_key),
            "branch_display": suggestion, "branch_source": branch_basis,
            "suggested_branch_id": branch_presented if branch_key == UNKNOWN and branch_presented != UNKNOWN else None,
            "related_party_branches": sorted(self.display(self.branches, key) for key in self.party_branches.get((party, customer_key if party == "customer" else supplier_key), ())) if branch_key == UNKNOWN else [],
            "representative_id": sales_key, "representative": self.display(self.representatives, sales_key),
            "representative_display": self.display(self.representatives, sales_key, rep_label or "Representative not recorded"),
            "representative_source": rep_basis, "recorded_representative": rep_label,
            "subtotal": (selected_amount if itemized else None) if line_scope else subtotal,
            "discount": (scoped_discount if itemized else None) if line_scope else discount,
            "net": (selected_amount - scoped_discount if itemized else None) if line_scope else net,
            "line_scope": line_scope, "itemized_reconciled": itemized,
            "billed": total_amount, "shipping": shipping, "tax": tax,
            "paid": paid if not line_scope else None, "balance": balance if not line_scope else None,
            "overpayment": max(ZERO, paid - total_amount) if total_amount is not None and not line_scope else None,
            "header_residual": residual, "item_residual": item_residual,
            "amount_only": normalized(invoice.get("amount_only")) in {"true", "1", "yes"},
            "eligible": eligible(invoice), "lines": selected_lines, "payments": payments if not line_scope else [],
        }

    def invoice_records(self, scope):
        return [
            self.invoice_record(row, scope)
            for row in self.rows("invoices")
            if self.includes_invoice(row, scope)
        ]

    def sales(self, records):
        return [row for row in records if row["eligible"] and row["party_type"] == "customer"]

    def sales_lines(self, invoices):
        return [line for row in invoices for line in row["lines"]]

    def purchase_records(self, scope):
        result = []
        line_scope = bool(scope.product or scope.category)
        for row in self.rows("purchases"):
            if not self.includes_purchase(row, scope):
                continue
            lines = self.purchase_lines.get(eid(row), [])
            hits = [item for item in lines if self.matches_purchase_line(item, scope)]
            amount = money(row.get("total"))
            payments = self.payment_rows(row, scope, "purchase")
            paid = total(item["amount"] for item in payments)
            if not payments and not self.purchase_payments.get(eid(row)) and money(row.get("paid")) is not None:
                paid = money(row.get("paid"))
            supplier_key = self.supplier_id(row)
            result.append({
                "id": eid(row), "number": row.get("purchase_number") or row.get("number") or eid(row),
                "date": row.get("date"), "status": status(row), "supplier_id": supplier_key,
                "supplier": self.display(self.suppliers, supplier_key), "branch": self.display(self.branches, self.branch(row)),
                "expenditure": observed(money(item.get("total")) for item in hits) if line_scope else amount,
                "purchase_total": amount, "paid": paid if not line_scope else None,
                "unallocated": max(ZERO, amount - paid) if amount is not None and not line_scope else None,
                "quantity": total(decimal(item.get("quantity")) for item in hits),
                "eligible": eligible(row), "lines": hits, "payments": payments if not line_scope else [],
            })
        return result

    def metadata(self):
        def options(values):
            return [{"value": key, "label": value} for key, value in sorted(values.items(), key=lambda item: normalized(item[1]))]

        groups = {
            "branches": {**{key: label(row, key) for key, row in self.branches.items()}, UNKNOWN: "Unassigned branch"},
            "customers": {key: label(row, key) for key, row in self.customers.items()},
            "products": self.catalog,
            "suppliers": {key: label(row, key) for key, row in self.suppliers.items()},
            "representatives": {**{key: label(row, key) for key, row in self.representatives.items()}, UNKNOWN: "Unassigned representative"},
            "statuses": {status(row): status(row).replace("_", " ").title() for row in self.rows("invoices") + self.rows("purchases")},
        }
        return {"dates": {"min": self.first, "max": self.last}, **{key: options(group) for key, group in groups.items()}}


def strip_records(rows):
    return [{key: value for key, value in row.items() if key not in {"lines", "payments"}} for row in rows]
