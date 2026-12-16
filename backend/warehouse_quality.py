"""Deterministic source discovery, validation and transformation."""

from collections import Counter, defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
import re
import unicodedata

from .warehouse_model import EXPECTED_COUNTS, INVOICE_STATES, STORES, TABLES, key


RESTRICTED_STORES = {"users", "notifications", "audit", "settings", "scheduledReports"}
PRIVATE_FIELDS = re.compile(r"password|credential|secret|token|phone|email|gmail|address|notes?|payload|proof|detail|reason|requestedby|recordedby|createdby|updatedby|cancelledby|suppliername|customername|partyname|salesname|creator|footer", re.I)
MONEY_LIMIT = Decimal("1000000000000000")
CENT = Decimal(".01")
RULES = {
    "DQ01": ("informational", "informational", "Source store is empty."),
    "DQ02": ("critical", "critical financial inconsistency", "Source record is malformed and is quarantined."),
    "DQ03": ("high", "requires human review", "The same exact source payload is repeated with the same record identity. The later copy is quarantined."),
    "DQ04": ("critical", "critical financial inconsistency", "The same source identity has conflicting payloads. All copies are quarantined for review."),
    "DQ05": ("high", "requires human review", "Required source value is missing."),
    "DQ06": ("high", "requires human review", "Value could not be validated against the expected data type."),
    "DQ07": ("info", "automatically correctable", "Harmless Unicode, whitespace or formatting normalization was applied to the curated layer."),
    "DQ08": ("warning", "requires human review", "Source identifier has no matching master record. Source value is retained without guessing a mapping."),
    "DQ09": ("informational", "informational", "A manual line does not have a governed product master link. Retained at line-description grain."),
    "DQ10": ("warning", "requires human review", "Recorded cost is missing or zero and is unavailable for profit calculations."),
    "DQ11": ("critical", "critical financial inconsistency", "Transaction money or quantity is out of the permitted range for its grain."),
    "DQ12": ("critical", "critical financial inconsistency", "Invoice status is unknown. Confirm its disposition before financial inclusion."),
    "DQ13": ("critical", "critical financial inconsistency", "Invoice total differs from subtotal minus invoice discount plus shipping and recorded tax."),
    "DQ14": ("critical", "critical financial inconsistency", "Header subtotal differs from the independently aggregated recorded lines."),
    "DQ15": ("critical", "critical financial inconsistency", "Invoice payments exceed the invoice header total. Timing, reversal and posting scope require review."),
    "DQ16": ("warning", "requires human review", "Multiple source identities share a normalized name. No records were merged."),
    "DQ17": ("warning", "requires human review", "An invoice has the same party, date, amount, and line signature as another invoice. Both are retained for review."),
    "DQ18": ("critical", "critical financial inconsistency", "An explicit non-EGP currency requires a separately governed conversion or currency scope."),
    "DQ19": ("warning", "requires human review", "Recorded unit price times quantity differs from the line total after recorded line discounts."),
    "DQ20": ("warning", "requires human review", "Branch attribution is missing. The row is retained in the unassigned group."),
    "DQ21": ("warning", "requires human review", "Stock balance is negative."),
    "DQ22": ("info", "informational", "The source snapshot has an amount-only invoice. There are no product lines to reconcile."),
    "DQ23": ("warning", "requires human review", "Source invoiceDate and date disagree. The explicit invoiceDate takes precedence pending review."),
    "DQ24": ("warning", "requires human review", "A documented store is absent from this backup."),
    "DQ25": ("warning", "requires human review", "The source relationship uses a legacy or polymorphic key. Only the documented party-specific dimension is checked."),
    "DQ26": ("high", "requires human review", "An unplaceable nested object or invalid parent was quarantined."),
}


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False)


def source_fingerprint_input(value):
    # Type tags preserve distinctions among numeric strings, integers, and decimal JSON values.
    if isinstance(value, dict):
        return ["object", {k: source_fingerprint_input(v) for k, v in value.items()}]
    if isinstance(value, list):
        return ["array", [source_fingerprint_input(item) for item in value]]
    return [type(value).__name__, value]


def missing(value):
    return value is None or (isinstance(value, str) and not value.strip())


def as_decimal(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal, str)):
        return None
    try:
        parsed = Decimal(str(value).strip())
    except InvalidOperation:
        return None
    if not parsed.is_finite() or abs(parsed) >= MONEY_LIMIT or parsed.as_tuple().exponent < -64:
        return None
    return parsed


def minor(value):
    if value is None:
        return None
    return int((Decimal(value) / CENT).quantize(Decimal("1")))


def normalized(value, kind):
    if missing(value):
        return None
    if kind in ("number", "money"):
        parsed = as_decimal(value)
        return format(parsed, "f") if parsed is not None else None
    if kind == "bool":
        if isinstance(value, bool):
            return value
        if isinstance(value, (str, int)) and str(value).strip().casefold() in ("true", "false", "1", "0"):
            return str(value).strip().casefold() in ("true", "1")
        return None
    if kind == "date":
        if not isinstance(value, str):
            return None
        try:
            text = value.strip()
            if len(text) == 10:
                return date.fromisoformat(text).isoformat()
            return datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
        except ValueError:
            return None
    if kind == "id":
        if isinstance(value, bool) or not isinstance(value, (int, str)) or len(str(value)) > 300:
            return None
        # Identifier spelling is preserved. Space trimming is surfaced in the correction log.
        return str(value).strip()
    if not isinstance(value, str):
        return None
    text = unicodedata.normalize("NFC", value)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
    text = " ".join(text.split())
    if len(text) > 450:
        return None
    if kind == "name" and re.search(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b|(?:^|\s)(?:\+\d[\d .-]{8,}\d|01\d{9})(?:$|\s)", text):
        return None
    if kind == "code":
        lookup = {"canceled": "cancelled", "cancel": "cancelled", "egp": "EGP", "ج.م": "EGP", "le": "EGP"}
        return lookup.get(text.casefold(), text.casefold())
    return text


def folded_name(value):
    value = unicodedata.normalize("NFKC", value.casefold())
    arabic = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ـ": ""})
    return "".join(ch for ch in value.translate(arabic) if unicodedata.category(ch) != "Mn").strip()


def scalar(value):
    if isinstance(value, Decimal):
        return format(value, "f")
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return "<structured value withheld>"


def safe_evidence(value, kind=None):
    if isinstance(value, str):
        if len(value) > 160 or re.search(r"@|(?:\+?\d[\s.-]?){10,}", value) and kind != "id":
            return "<value withheld>"
    return scalar(value)


def index(record):
    return {key(field): value for field, value in record.items()}


def pick(record, aliases):
    for alias in aliases:
        if alias in record and not missing(record[alias]):
            return record[alias]
    return next((record[alias] for alias in aliases if alias in record), None)


def source_store_map(payload):
    if not isinstance(payload, dict):
        raise ValueError("The backup must contain a JSON object of source stores.")
    if "stores" in payload and not isinstance(payload["stores"], dict):
        raise ValueError("The backup's stores property must be a JSON object.")
    root = payload.get("stores", payload)
    alias_map = {key(alias): canonical for canonical, aliases in STORES.items() for alias in aliases}
    result = {}
    for name, records in root.items():
        if root is payload and key(name) in {"version", "createdat", "db", "metadata"}:
            continue
        if not isinstance(name, str):
            continue
        canonical = alias_map.get(key(name), name)
        if canonical in result:
            raise ValueError("The backup contains overlapping names for the same source store.")
        if isinstance(records, dict) and not records:
            records = []
        if isinstance(records, dict):
            records = list(records.values())
        if isinstance(records, list):
            result[canonical] = records
        else:
            raise ValueError("A source store has an unsupported structure. A collection of records is required.")
    return result


def field_inventory(records):
    fields = {}
    private = Counter()

    def visit(value, path, depth):
        if depth > 3:
            return
        if isinstance(value, dict):
            for field, child in value.items():
                if PRIVATE_FIELDS.search(field):
                    private[field] += 1
                    continue
                if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,69}", field):
                    visit(child, f"{path}.{field}" if path else field, depth + 1)
            return
        stats = fields.setdefault(path, {"path": path, "occurrences": 0, "empty": 0, "types": Counter()})
        stats["occurrences"] += 1
        stats["empty"] += int(missing(value) or value == [])
        stats["types"][type(value).__name__] += 1
        if isinstance(value, list):
            for item in value:
                visit(item, f"{path}[]", depth + 1)

    for record in records:
        if isinstance(record, dict):
            visit(record, "", 0)
    return list(fields.values()), sum(private.values())


class Transform:
    def __init__(self, stores):
        self.stores = stores
        self.rows = {name: [] for name in TABLES}
        self.issues = {}
        self.inventory = []
        self.dictionary = []
        self.quarantine = {}
        self.counters = defaultdict(Counter)
        self.extractions = Counter()

    def issue(self, rule, entity, record_id, field, original=None, proposal=None, *, applied=None, instance="", explanation=None, kind=None):
        severity, classification, default = RULES[rule]
        issue_id = sha256(canonical_json([rule, entity, record_id, field, instance]).encode()).hexdigest()[:24]
        self.issues[issue_id] = {
            "issue_id": issue_id, "entity": entity, "record_id": record_id, "field": field, "rule_id": rule,
            "severity": "info" if severity == "informational" else severity, "classification": classification, "original_value": safe_evidence(original, kind),
            "proposed_corrected_value": safe_evidence(proposal, kind), "applied_correction": safe_evidence(applied, kind),
            "explanation": explanation or default, "review_status": "auto_applied" if applied is not None else (
                "informational" if classification == "informational" else "open"
            ),
        }

    def check(self, metric, passed):
        self.counters[metric]["checked"] += 1
        self.counters[metric]["passed"] += int(passed)
        return passed

    def reject(self, entity, source_index, record_id, rule):
        self.quarantine[f"{entity}:{source_index}"] = {
            "entity": entity, "source_position": str(source_index), "record_id": record_id, "rule_id": rule
        }

    def discover(self):
        for source in dict.fromkeys((*STORES, *self.stores)):
            records = self.stores.get(source, [])
            known = source in STORES
            public_name = source if known or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,69}", source) else "<unrecognized store>"
            safe_fields, restricted_count = ([], sum(len(r) for r in records if isinstance(r, dict))) if source in RESTRICTED_STORES else field_inventory(records)
            mapped_tables = [name for name, spec in TABLES.items() if spec.source == source]
            dictionary_start = len(self.dictionary)
            self.dictionary.extend({"entity": public_name, **field} for field in safe_fields)
            present = source in self.stores
            self.inventory.append({
                "entity": public_name, "present": present, "record_count": len(records),
                "documented_count": EXPECTED_COUNTS.get(source), "count_matches_documented": (
                    len(records) == EXPECTED_COUNTS[source] if present and source in EXPECTED_COUNTS else None
                ), "curated_tables": mapped_tables, "schema_fields": len(self.dictionary) - dictionary_start,
                "withheld_field_observations": restricted_count, "data_available": bool(records),
                "coverage": "curated" if mapped_tables else "metadata only",
            })
            if not present:
                self.issue("DQ24", public_name, None, "store")
            elif not records:
                self.issue("DQ01", public_name, None, "store")
            self.check_primary_keys(source, public_name, records)

    def check_primary_keys(self, source, public_name, records):
        groups = defaultdict(list)
        expose_id = source not in RESTRICTED_STORES
        for position, record in enumerate(records):
            if not isinstance(record, dict):
                self.reject(public_name, position, None, "DQ02")
                self.issue("DQ02", public_name, None, "record", instance=position)
                continue
            record_id = normalized(pick(index(record), ("id", "_id", "key", "uuid")), "id")
            if record_id is None:
                self.check("completeness", False)
                self.issue("DQ05", public_name, None, "id", instance=position)
                continue
            self.check("completeness", True)
            groups[record_id].append((position, canonical_json(source_fingerprint_input(record))))
        for record_id, duplicates in groups.items():
            if len(duplicates) == 1:
                self.check("uniqueness", True)
                continue
            conflict = len({fingerprint for _, fingerprint in duplicates}) > 1
            for duplicate_index, (position, _) in enumerate(duplicates):
                keep = not conflict and duplicate_index == 0
                self.check("uniqueness", keep)
                if keep:
                    continue
                rule = "DQ04" if conflict else "DQ03"
                public_id = record_id if expose_id else None
                self.issue(rule, public_name, public_id, "id", instance=position)
                self.reject(public_name, position, public_id, rule)

    def normalize(self, table, spec, record, source_position, *, parent_id=None, generated_id=None):
        indexed = index(record)
        source_id = normalized(pick(indexed, spec.fields["id"].aliases), "id")
        row = {name: None for name in spec.fields}
        row["id"] = source_id if source_id is not None else generated_id
        row["_key"] = f"{table}:{source_position}"
        row["source_entity"] = spec.source
        row["source_position"] = str(source_position)
        row["source_record_id"] = source_id
        if spec.parent_key:
            row[spec.parent_key] = parent_id
        for field, column in spec.fields.items():
            if field in ("id", spec.parent_key):
                continue
            raw = pick(indexed, column.aliases)
            value = normalized(raw, column.kind)
            row[field] = value
            if field in spec.required:
                self.check("completeness", not missing(raw))
                if missing(raw):
                    self.issue("DQ05", table, row["id"], field, instance=source_position)
            if missing(raw):
                continue
            if not self.check("validity", value is not None):
                self.issue("DQ06", table, row["id"], field, raw, instance=source_position, kind=column.kind)
            elif column.kind in ("name", "date", "bool", "id") and isinstance(raw, str) and value != raw:
                # Expected timestamp-to-business-day transforms are modeled separately from input cleanup.
                expected_timestamp = column.kind == "date" and len(raw) > 10 and raw[10] in ("T", " ")
                if not expected_timestamp:
                    self.issue("DQ07", table, row["id"], field, raw, value, applied=value, instance=source_position, kind=column.kind)
        if table == "ledger":
            party_type = row["party_type"]
            if party_type in {"supplier", "importer"}:
                row["supplier_id"] = row["supplier_id"] or row["party_id"]
                row["customer_id"] = None
            if party_type == "customer":
                row["customer_id"] = row["customer_id"] or row["party_id"]
        if table == "invoices":
            invoice_date, backup_date = normalized(indexed.get("invoicedate"), "date"), normalized(indexed.get("date"), "date")
            if invoice_date and backup_date and invoice_date != backup_date:
                self.issue("DQ23", table, row["id"], "date", backup_date, invoice_date, instance=source_position)
            if row["party_type"] in {"importer", "supplier"} and not row["supplier_id"]:
                row["supplier_id"] = row["party_id"]
        return row

    def row_rules(self, name, row):
        record_id = row["id"]
        position = row["source_position"]
        if name in {"invoice_items", "products"}:
            covered = row["unit_cost"] is not None and Decimal(row["unit_cost"]) > 0
            if not covered:
                self.issue("DQ10", name, record_id, "unit_cost", row["unit_cost"], instance=position)
        if name in {"invoices", "purchases"} and row["branch_id"] is None:
            self.issue("DQ20", name, record_id, "branch_id", instance=position)
        if name == "invoices" and row["status"] is not None:
            recognized = row["status"] in INVOICE_STATES
            if not self.check("validity", recognized):
                self.issue("DQ12", name, record_id, "status", row["status"], instance=position)
        if name in {"invoices", "purchases", "invoice_payments", "purchase_payments", "invoice_items", "purchase_items"}:
            for field in ("total", "amount", "subtotal", "discount", "shipping", "quantity", "unit_cost", "unit_price"):
                if row.get(field) is None:
                    continue
                amount = Decimal(row[field])
                acceptable = amount > 0 if field == "quantity" else amount >= 0
                if not self.check("validity", acceptable):
                    self.issue("DQ11", name, record_id, field, row[field], instance=position)
        if name in {"invoice_items", "purchase_items"}:
            price = row["unit_price"] if name == "invoice_items" else row["unit_cost"] or row["unit_price"]
            if row["quantity"] is not None and row["total"] is not None and price is not None:
                should_be = Decimal(row["quantity"]) * Decimal(price) - Decimal(row["discount"] or "0")
                if not self.check("validity", abs(should_be - Decimal(row["total"])) <= CENT):
                    self.issue("DQ19", name, record_id, "total", row["total"], str(should_be), instance=position)
        if name == "inventory" and row["quantity"] is not None and Decimal(row["quantity"]) < 0:
            self.issue("DQ21", name, record_id, "quantity", row["quantity"], instance=position)
        if row.get("currency"):
            if not self.check("validity", row["currency"] == "EGP"):
                self.issue("DQ18", name, record_id, "currency", row["currency"], instance=position)

    def add_children(self, parent_name, parent_record, parent, source_position):
        normalized_parent = index(parent_record)
        for name, spec in TABLES.items():
            if spec.parent != parent_name:
                continue
            if name == "return_items" and any(key(alias) in normalized_parent for alias in spec.nested[:2]):
                aliases = spec.nested[:2]
            else:
                aliases = (next((alias for alias in spec.nested if key(alias) in normalized_parent), spec.nested[0]),)
            for child_collection in aliases:
                children = normalized_parent.get(key(child_collection), [])
                if children is None:
                    continue
                if not isinstance(children, list):
                    bad_position = f"{source_position}/{child_collection}"
                    self.extractions[name] += 1
                    self.issue("DQ26", name, parent["id"], child_collection, instance=bad_position)
                    self.reject(name, bad_position, parent["id"], "DQ26")
                    continue
                child_identities = defaultdict(list)
                for child_index, child in enumerate(children):
                    if isinstance(child, dict):
                        child_id = normalized(pick(index(child), spec.fields["id"].aliases), "id")
                        if child_id is not None:
                            child_identities[child_id].append((child_index, canonical_json(source_fingerprint_input(child))))
                duplicates = {}
                for child_id, positions in child_identities.items():
                    if len(positions) > 1:
                        conflicting = len({fingerprint for _, fingerprint in positions}) > 1
                        duplicates.update({
                            duplicate_position: (child_id, "DQ04" if conflicting else "DQ03")
                            for duplicate_position, _ in (positions if conflicting else positions[1:])
                        })
                for child_index, child in enumerate(children):
                    position = f"{source_position}/{child_collection}/{child_index}"
                    self.extractions[name] += 1
                    if not isinstance(child, dict):
                        self.issue("DQ26", name, parent["id"], child_collection, instance=position)
                        self.reject(name, position, parent["id"], "DQ26")
                        continue
                    if child_index in duplicates:
                        child_id, rule = duplicates[child_index]
                        self.issue(rule, name, child_id, "id", instance=position)
                        self.reject(name, position, child_id, rule)
                        continue
                    generated = f"{parent['id']}/{child_collection}/{child_index + 1}"
                    if name == "invoice_versions" and isinstance(child.get("snapshot"), dict):
                        version = child["snapshot"]
                        child = dict(child)
                        for target, source in (("snapshot_subtotal", "subtotal"), ("snapshot_discount", "discount"), ("snapshot_total", "total"), ("snapshot_shipping", "shippingCost"), ("snapshot_status", "status")):
                            child[target] = version.get(source)
                        for field in ("items", "payments"):
                            if isinstance(version.get(field), list):
                                child["snapshot_" + field[:-1] + "_count"] = len(version[field])
                    row = self.normalize(name, spec, child, position, parent_id=parent["id"], generated_id=generated)
                    if name == "return_items":
                        row["kind"] = {"returnedItems": "returned", "replacementItems": "replacement"}.get(child_collection, row["kind"] or "returned")
                    if "date" in parent and "date" not in row:
                        row["date"] = parent["date"]
                    if "date" in row and row["date"] is None and name != "invoice_versions":
                        row["date"] = parent.get("date")
                        row["date_inferred_from_parent"] = row["date"] is not None
                    self.row_rules(name, row)
                    self.rows[name].append(row)

    def extract(self):
        for name, spec in TABLES.items():
            if spec.parent:
                continue
            for position, record in enumerate(self.stores.get(spec.source, [])):
                self.extractions[name] += 1
                if f"{spec.source}:{position}" in self.quarantine:
                    continue
                row = self.normalize(name, spec, record, position)
                if row["id"] is None or ("date" in spec.required and row["date"] is None):
                    self.reject(spec.source, position, row["id"], "DQ05" if row["id"] is None else "DQ06")
                    continue
                self.row_rules(name, row)
                self.rows[name].append(row)
                self.add_children(name, record, row, position)

    def validate_relations(self):
        indexes = {name: {row["id"] for row in rows} for name, rows in self.rows.items()}
        for table, spec in TABLES.items():
            for row in self.rows[table]:
                for field, target in spec.relationship.items():
                    value = row[field]
                    if table == "invoices" and field == "customer_id" and row["party_type"] not in (None, "customer"):
                        continue
                    if table == "returns" and field == "customer_id" and row["party_type"] not in (None, "customer"):
                        continue
                    if not value:
                        if field == "product_id" and row.get("manual"):
                            self.issue("DQ09", table, row["id"], field, instance=row["source_position"], kind="id")
                        continue
                    if not self.check("referential_integrity", value in indexes[target]):
                        rule = "DQ09" if field == "product_id" and row.get("manual") else "DQ08"
                        self.issue(rule, table, row["id"], field, value, instance=row["source_position"], kind="id")
        for table in ("customers", "suppliers", "products", "branches", "sales"):
            groups = defaultdict(list)
            for row in self.rows[table]:
                if row["name"]:
                    groups[folded_name(row["name"])].append(row)
            for group in groups.values():
                if len(group) > 1:
                    for row in group:
                        self.issue("DQ16", table, row["id"], "name", row["name"], instance=row["source_position"])

    def reconcile(self):
        invoice_lines = defaultdict(list)
        purchase_lines = defaultdict(list)
        invoice_payments = defaultdict(list)
        duplicates = defaultdict(list)
        for row in self.rows["invoice_items"]:
            invoice_lines[row["invoice_id"]].append(row)
        for row in self.rows["purchase_items"]:
            purchase_lines[row["purchase_id"]].append(row)
        for row in self.rows["invoice_payments"]:
            invoice_payments[row["invoice_id"]].append(row)
        for invoice in self.rows["invoices"]:
            invoice_id = invoice["id"]
            position = invoice["source_position"]
            if invoice["amount_only"]:
                self.issue("DQ22", "invoices", invoice_id, "items", instance=position)
            if invoice["subtotal"] is not None and invoice["total"] is not None:
                subtotal = Decimal(invoice["subtotal"])
                expected = subtotal - Decimal(invoice["discount"] or "0") + Decimal(invoice["shipping"] or "0") + Decimal(invoice["tax"] or "0")
                if not self.check("validity", abs(expected - Decimal(invoice["total"])) <= CENT):
                    self.issue("DQ13", "invoices", invoice_id, "total", invoice["total"], str(expected), instance=position)
                line_values = [Decimal(line["total"]) for line in invoice_lines[invoice_id] if line["total"] is not None]
                if not invoice["amount_only"] and len(line_values) == len(invoice_lines[invoice_id]):
                    line_total = sum(line_values, Decimal("0"))
                    if not self.check("validity", abs(line_total - subtotal) <= CENT):
                        self.issue("DQ14", "invoices", invoice_id, "subtotal", invoice["subtotal"], str(line_total), instance=position)
                paid = sum((Decimal(pay["amount"]) for pay in invoice_payments[invoice_id] if pay["amount"] is not None), Decimal("0"))
                if invoice["status"] not in {"cancelled", "void", "rejected", "draft"} and not self.check("validity", paid <= Decimal(invoice["total"]) + CENT):
                    self.issue("DQ15", "invoices", invoice_id, "payments", str(paid), invoice["total"], instance=position)
            if invoice["status"] not in {"cancelled", "void", "rejected", "draft"}:
                party = invoice["party_id"] or invoice["customer_id"] or invoice["supplier_id"]
                lines = sorted(
                    ((line["product_id"] or "", folded_name(line["name"]) if line["name"] else "", line["quantity"] or "", line["total"] or "") for line in invoice_lines[invoice_id])
                )
                if party and invoice["total"] is not None:
                    duplicates[canonical_json([party, invoice["date"], invoice["total"], lines])].append(invoice)
        for group in duplicates.values():
            if len(group) > 1:
                for invoice in group:
                    self.issue("DQ17", "invoices", invoice["id"], "invoice_number", invoice["invoice_number"], instance=invoice["source_position"])
        for purchase in self.rows["purchases"]:
            lines = purchase_lines[purchase["id"]]
            if purchase["total"] is not None and lines and all(line["total"] is not None for line in lines):
                expected = sum((Decimal(line["total"]) for line in lines), Decimal("0"))
                if not self.check("validity", abs(expected - Decimal(purchase["total"])) <= CENT):
                    self.issue("DQ14", "purchases", purchase["id"], "total", purchase["total"], str(expected), instance=purchase["source_position"])

    def run(self):
        self.discover()
        self.extract()
        self.validate_relations()
        self.reconcile()
        return self
