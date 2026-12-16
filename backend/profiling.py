"""Snapshot profiling and comparable source-to-warehouse measurements."""

from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
from math import sqrt
import re
from statistics import mean, median, pstdev, quantiles

from .warehouse_model import TABLES, key
from .warehouse_quality import (PRIVATE_FIELDS, RESTRICTED_STORES, canonical_json, index,
                                minor, missing, normalized, pick, source_fingerprint_input)

UNKNOWN = {"unknown", "غير معروف", "غير محدد"}
NOT_APPLICABLE = {"n/a", "not applicable", "لا ينطبق"}
PUBLIC_CODES = {"status", "type", "kind", "currency", "paymentMethod", "partyType", "method"}


def type_name(value):
    return {str: "string", int: "integer", bool: "boolean", float: "number", Decimal: "number",
            dict: "object", list: "array", type(None): "null"}.get(type(value), "other")


def distribution(values):
    if not values:
        return None
    lo, hi, avg, spread = min(values), max(values), mean(values), pstdev(values)
    result = {"min": lo, "max": hi, "mean": avg, "median": median(values), "stddev": spread}
    if len(values) > 1:
        qs = quantiles(values, n=20, method="inclusive")
        result.update(p05=qs[0], p25=qs[4], p75=qs[14], p95=qs[18])
    if spread and len(values) >= 3:
        result["skewness"] = mean(((v - avg) / spread) ** 3 for v in values) * sqrt(len(values) * (len(values) - 1)) / (len(values) - 2)
    if spread and len(values) >= 4:
        n = len(values)
        moment = mean(((v - avg) / spread) ** 4 for v in values) - 3
        result["excess_kurtosis"] = (n - 1) * ((n + 1) * moment + 6) / ((n - 2) * (n - 3))
    return {key: round(value, 6) for key, value in result.items()}


def histogram(values):
    if not values:
        return []
    low, high = min(values), max(values)
    if low == high:
        return [{"lower": low, "upper": high, "count": len(values)}]
    bins = min(12, max(3, int(sqrt(len(values)))))
    width = (high - low) / bins
    counts = Counter(min(bins - 1, int((value - low) / width)) for value in values)
    return [{"lower": round(low + i * width, 6), "upper": round(low + (i + 1) * width, 6),
             "count": counts[i]} for i in range(bins)]


def phone_quality(values):
    candidates = [value for element in values for value in (element if isinstance(element, list) else [element])
                  if not missing(value)]
    valid = 0
    for value in candidates:
        if not isinstance(value, str):
            continue
        value = re.sub(r"[\s().-]", "", value)
        valid += bool(re.fullmatch(r"(?:(?:\+20|0020|0)1[0125]\d{8}|(?:\+20|0020|0)[2-9]\d{7,8}|\+[1-9]\d{7,14})", value))
    return {"checked": len(candidates), "plausible": valid, "invalid": len(candidates) - valid}


def fields_for(records, restricted):
    """Count a field against its immediate parent grain, including absent keys."""
    profiles = []

    def walk(values, path, private):
        dictionaries = [value for value in values if isinstance(value, dict)]
        keys = sorted({key for value in dictionaries for key in value})
        for key in keys:
            matched = [row[key] for row in dictionaries if key in row]
            field = f"{path}.{key}" if path else key
            hidden = private or bool(PRIVATE_FIELDS.search(key))
            nulls = sum(value is None for value in matched)
            blanks = sum(isinstance(value, str) and not value.strip() for value in matched)
            empty = sum(value == [] or value == {} for value in matched)
            absent = len(dictionaries) - len(matched)
            present = [value for value in matched if not missing(value) and value != [] and value != {}]
            distribution_types = Counter(map(type_name, matched))
            distinct = Counter(canonical_json(source_fingerprint_input(value)) for value in present)
            numeric = []
            if not hidden and not key.lower().endswith(('id', 'sku', 'number')):
                numeric = [float(x) for v in present for x in [normalized(v, "number")] if x is not None]
            date_candidate = key.lower().endswith(("date", "timestamp", "createdat", "updatedat", "dueat", "recordedat"))
            top = []
            if not hidden and key in PUBLIC_CODES:
                for label, count in Counter(v for v in present if isinstance(v, str)).most_common(12):
                    if len(label) <= 35 and label.replace("_", "").replace("-", "").replace(" ", "").isalpha():
                        top.append({"label": label, "count": count})
            profiles.append({"field": field, "privacy_restricted": hidden, "denominator": len(dictionaries),
                             "present": len(present), "absent": absent, "null": nulls, "blank": blanks,
                             "empty_container": empty, "missing_pct": round(100 * (absent + nulls + blanks + empty) / len(dictionaries), 2),
                             "types": dict(distribution_types), "inferred_type": (
                                 "numeric text" if numeric and len(numeric) == len(present) and set(map(type_name, present)) == {"string"}
                                 else "/".join(sorted(set(map(type_name, present)))) or "unobserved"
                             ), "cardinality": len(distinct), "singletons": sum(x == 1 for x in distinct.values()),
                             "invalid_dates": sum(normalized(v, "date") is None for v in present) if date_candidate else None,
                             "numeric_count": len(numeric), "statistics": distribution(numeric), "histogram": histogram(numeric),
                             "phone_quality": phone_quality(present) if "phone" in key.casefold() else None, "frequencies": top,
                             "frequency_rank_counts": [] if hidden else sorted(distinct.values(), reverse=True)[:12]})
            if len(field) < 500:
                walk(matched, field, hidden)
        children = [item for value in values if isinstance(value, list) for item in value]
        if children and len(path) < 500:
            element_types = Counter(map(type_name, children))
            leaf = [value for value in children if not isinstance(value, (list, dict))]
            if leaf:
                nulls = sum(value is None for value in leaf)
                blanks = sum(isinstance(value, str) and not value.strip() for value in leaf)
                distinct = Counter(canonical_json(source_fingerprint_input(value)) for value in leaf if not missing(value))
                profiles.append({"field": path + "[]", "privacy_restricted": private, "denominator": len(children),
                                 "present": len(children) - nulls - blanks, "absent": 0, "null": nulls, "blank": blanks,
                                 "empty_container": 0, "missing_pct": round(100 * (nulls + blanks) / len(children), 2),
                                 "types": dict(element_types), "inferred_type": "/".join(sorted(element_types)),
                                 "cardinality": len(distinct), "singletons": sum(x == 1 for x in distinct.values()),
                                 "invalid_dates": None, "numeric_count": 0, "statistics": None, "frequencies": [],
                                 "frequency_rank_counts": [] if private else sorted(distinct.values(), reverse=True)[:12]})
            walk(children, path + "[]", private)

    walk(records, "", restricted)
    return profiles


def source_profile(stores):
    result = {}
    for collection, records in stores.items():
        signatures = Counter(sha256(canonical_json(source_fingerprint_input(row)).encode()).digest() for row in records)
        identifiers = defaultdict(set)
        for row in records:
            if isinstance(row, dict):
                record_id = normalized(pick(index(row), ("id", "_id", "key", "uuid")), "id")
                if record_id:
                    identifiers[record_id].add(sha256(canonical_json(source_fingerprint_input(row)).encode()).digest())
        shapes = Counter(tuple(sorted(row)) for row in records if isinstance(row, dict))
        result[collection] = {"records": len(records), "schema_shapes": len(shapes), "dominant_shape_records": max(shapes.values(), default=0), "exact_copies": sum(count - 1 for count in signatures.values()),
                              "conflicting_ids": sum(len(digests) > 1 for digests in identifiers.values()),
                              "fields": fields_for(records, collection in RESTRICTED_STORES)}
    return result


def original_for(transform, table, row):
    spec = TABLES[table]
    positions = row["source_position"].split("/")
    source = transform.stores[spec.source][int(positions[0])]
    return index(source)[key(positions[1])][int(positions[2])] if spec.parent else source


def missing_reason(raw, after, applicable, kind):
    if not applicable:
        return "not_applicable"
    if missing(raw):
        return "recovered_from_relationship" if after is not None else "truly_missing"
    marker = raw.strip().casefold() if isinstance(raw, str) else None
    if marker in UNKNOWN:
        return "unknown"
    if marker in NOT_APPLICABLE:
        return "not_applicable"
    if after is None and kind == "money":
        return "unrecoverable_financial_value"
    if after is None:
        return "invalid"
    return None


def compare_layers(transform):
    """Use only retained matched rows and agreed field applicability on both sides."""
    fields, relationships, transformations, financial = [], [], [], []
    entities = []
    ids = {table: {row["id"] for row in data} for table, data in transform.rows.items()}
    for table, spec in TABLES.items():
        entries = [(row, index(original_for(transform, table, row))) for row in transform.rows[table]]
        entity_checks = defaultdict(Counter) if table in {"customers", "suppliers", "products", "sales", "branches", "invoices"} else None
        for field, column in spec.fields.items():
            if field == "id":
                continue
            counts = Counter()
            for row, raw_row in entries:
                raw = pick(raw_row, column.aliases)
                after = row[field]
                applicable = not ((field == "product_id" and row.get("manual")) or
                                  (table in {"invoices", "returns"} and field == "customer_id" and row.get("party_type") not in (None, "customer")))
                reason = missing_reason(raw, after, applicable, column.kind)
                if reason:
                    counts[reason] += 1
                if applicable and reason != "not_applicable":
                    counts["checked"] += 1
                    counts["before"] += int(not missing(raw) and reason != "unknown")
                    counts["after"] += int(after is not None and reason != "unknown")
                if entity_checks is not None and applicable and field in spec.required and reason != "not_applicable":
                    score = entity_checks[row["_key"]]
                    score["checked"] += 1
                    score["before"] += int(not missing(raw) and reason != "unknown")
                    score["after"] += int(after is not None and reason != "unknown")
                if column.kind == "money":
                    before_money = normalized(raw, "money")
                    if before_money is not None:
                        counts["source_values"] += 1
                        counts["source_minor"] += minor(before_money)
                    if after is not None:
                        counts["silver_values"] += 1
                        counts["silver_minor"] += minor(after)
                changed = after is not None and (raw != after or type(raw) is not type(after))
                if changed or (not missing(raw) and after is None):
                    method = "relationship" if missing(raw) else "invalid" if after is None else "normalize"
                    transformations.append((table, row["source_position"], field, method))
                if applicable and field in spec.relationship:
                    counts["relationship_rows"] += 1
                    counts["populated"] += int(bool(after))
                    counts["valid_links"] += int(after in ids[spec.relationship[field]])
            fields.append({"table": table, "field": field, "kind": column.kind, "checked": counts["checked"],
                           "before": counts["before"], "after": counts["after"], "required": field in spec.required,
                           "reasons": {k: counts[k] for k in ("not_applicable", "truly_missing", "unknown", "invalid",
                                                              "unrecoverable_financial_value", "recovered_from_relationship")}})
            if column.kind == "money" and (counts["source_values"] or counts["silver_values"]):
                financial.append({"table": table, "field": field, "source_values": counts["source_values"],
                                  "silver_values": counts["silver_values"], "source_minor": counts["source_minor"],
                                  "silver_minor": counts["silver_minor"],
                                  "difference_minor": counts["silver_minor"] - counts["source_minor"]})
            if field in spec.relationship:
                relationships.append({"table": table, "field": field, "target": spec.relationship[field],
                                      "applicable": counts["relationship_rows"], "populated": counts["populated"],
                                      "matched": counts["valid_links"], "violations": counts["populated"] - counts["valid_links"]})
        if entity_checks is not None:
            for row, _ in entries:
                score = entity_checks[row["_key"]]
                entities.append({"id": row["id"], "table": table, "source_position": row["source_position"],
                                 **{key: score[key] for key in ("checked", "before", "after")}})
    totals = {key: sum(row[key] for row in fields) for key in ("checked", "before", "after")}
    return {"fields": fields, "totals": totals, "relationships": relationships,
            "financial": financial, "entities": entities, "methods": dict(Counter(item[3] for item in transformations))}, transformations
