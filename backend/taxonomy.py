"""Conservative bilingual catalog classification and entity matching."""

from collections import Counter
from difflib import SequenceMatcher
from hashlib import sha256
from itertools import combinations
from math import log, sqrt
import re

from .warehouse_quality import folded_name

# Terms reflect the observed haberdashery and craft catalog. IDs are stable across languages.
TAXONOMY = {
    "textiles": ("Textiles & trims", "أقمشة وزينة", {
        "ribbon": ("Ribbon", "شرائط", "ستان|ribbon|satin"),
        "fringe": ("Fringe & tassels", "شراشيب وكُلف", "شراشيب|شرشوبه|شرشوب|شرابه|tassels?|fringe"),
        "velvet": ("Velvet & plush trims", "قطيفة وكُلف وبرية", "قطيفه|المخمل|velvet|عود فرو"),
        "sewing_support": ("Interfacing", "فازلين تدعيم", "فازلين|فزلين|interfacing"),
        "woven": ("Woven craft trims", "أشرطة وخامات منسوجة", "حصيره|فيرزاتشي نسيج|نسيج|woven"),
        "lace": ("Lace & braid", "دانتيل وجدائل", "جبير|جوبير|جالون|جلون|دانتيل|دانتيلا|دانتيليه|lace|braid"),
        "sheer": ("Tulle & organza", "تل وأورجانزا", "تل|اورجانزا|اورجانز|اورجنزا|اورجنز|organza|tulle"),
        "thread": ("Thread", "خيوط", "خيط|خيوط|بوليستير|بيرلون|thread"),
        "elastic": ("Elastic", "أشرطة مطاطية", "استك|استيك|elastic"),
    }),
    "embellishments": ("Embellishments", "إكسسوارات الزينة", {
        "beads": ("Beads & pearls", "خرز ولؤلؤ", "خرز|لولي|صدف|سبحه|سبح|pearls?|beads?"),
        "stones": ("Decorative stones", "فصوص الزينة", "الماظ|الماس|استراس|استرس|كريستال|كرستال|rhinestones?|crystal"),
        "floral": ("Decorative flowers", "ورد للزينة", "ورد|ورده|وردتين|بيبي فلاور|يد بوكيه|flowers?"),
        "resin": ("Resin & acrylic", "راتنج وأكريليك", "رازين|اكرلك|اكريليك|resin|acrylic"),
        "chain": ("Decorative chain", "سلاسل زينة", "سلسله|سلسلهقزاز|سلاسل|زرد|chains?"),
        "ornaments": ("Decorative shapes", "أشكال وحليات زينة", "نص كوره|نصف كوره|كوره زينه|كوره بنبوني|ابليكه|عمله معدن|عمله معون|حروف واصل وقلب|فراشه برق|فراشات|شمس فضي|سنابل فضي|سمبله"),
        "spacers": ("Craft spacers", "فواصل للأشغال", "فواصل|spacers?"),
        "sequins": ("Sequins & glitter", "ترتر ولمعة للزينة", "ترتر|ترتور|جليتر|sequins?"),
    }),
    "fasteners": ("Fasteners", "مستلزمات الإغلاق", {
        "snaps": ("Snaps & buttons", "كبسونات وأزرار", "كبسون|زرار|ازرار|buttons?|snaps?"),
        "zips": ("Zippers", "سوست", "سوسته|جراره|zipper"),
        "findings": ("Rings & clips", "حلقات ومشابك", "حلقات|ملقاط|دبوس|توکه|توكه|توكيه|clips?"),
    }),
    "tools": ("Tools & adhesives", "أدوات ومواد لاصقة", {
        "cutting": ("Scissors", "مقصات", "مقص|scissors"),
        "adhesive": ("Glue & applicators", "مواد وأدوات اللصق", "مسدس شمع|شمع|سيلكون|سيليكون|glue|silicone"),
        "measuring": ("Measuring tools", "أدوات القياس", "مازوره|مزوره|ماروره|measuring tape"),
        "sewing_tools": ("Needles & pliers", "إبر وأدوات تثبيت", "زراديا|زراديه|ابره|فرشات|pliers?"),
    }),
    "packaging": ("Packaging", "تغليف", {
        "bags": ("Bags & wrapping", "أكياس وورق تغليف", "اكياس سلفان|اكياس شنط|ورق تغليف|cellophane|wrapping paper"),
        "boxes": ("Gift boxes", "علب هدايا", "علبه هدايا|علبه خاتم|gift box"),
    }),
    "craft_materials": ("Craft materials", "خامات الأشغال اليدوية", {
        "wood": ("Wood craft components", "خشب ومكوّنات خشبية", "خشب|خشبيه|wood"),
        "foam": ("Foam sheets & shapes", "فوم وأشكال فوم", "فوم|foam"),
        "film": ("Decorative film", "جيلاتين وخامات التزيين", "جيلاتين"),
        "wire": ("Craft wire", "سلك تشكيل", "سلك|wire"),
        "print": ("Printing supplies", "مستلزمات الطباعة والتشكيل", "اكلشيه|كليشيه"),
        "frames": ("Craft frames & mirrors", "إطارات ومرايات", "فريم|فريمات|مرايه|مرايا|frame"),
        "fans": ("Hand fans", "مراوح يدوية", "مروحه|مراوح"),
    }),
}
MIXED_CATEGORY = "mixed_merchandise"
NON_ITEMIZED_CATEGORY = "non_itemized_description"
REVIEW_CATEGORY = "needs_description"
DESCRIPTION_CATEGORIES = {
    MIXED_CATEGORY: ("Mixed-category bundle", "بند مجمّع من فئات مختلفة"),
    NON_ITEMIZED_CATEGORY: ("Total-only description", "بند إجمالي دون تفصيل"),
    REVIEW_CATEGORY: ("Description needs review", "وصف يحتاج توضيح"),
}
GLUE_CODE = re.compile(r"(?<![a-z0-9])(?:[be][78]000|[78]000[be])(?![a-z0-9])")
PACKAGE_NAME = re.compile(r"^(?:علبه|علب|كيس|اكياس|كيسعبور|سلوفان)(?: |$)")
LEADING_PRODUCT = (
    ("embellishments", "floral", re.compile(r"^(?:ورد|ورده|وردتين|بيبي فلاور)(?: |$)")),
    ("embellishments", "beads", re.compile(r"^(?:لولي|خرز)(?: |$)")),
    ("embellishments", "ornaments", re.compile(r"^(?:سمبله|عين حصان زجاج)(?: |$)")),
    ("textiles", "sheer", re.compile(r"^(?:اورجانزا|اورجانز|اورجنزا|اورجنز)(?: |$)")),
    ("textiles", "fringe", re.compile(r"^(?:شراشيب|شرشوبه|شرشوب|شرابه)(?: |$)")),
    ("tools", "sewing_tools", re.compile(r"^(?:زراديا|زراديه)(?: |$)")),
    ("fasteners", "snaps", re.compile(r"^(?:زرار|ازرار)(?: |$)")),
    ("fasteners", "findings", re.compile(r"^دبوس(?: |$)")),
    ("craft_materials", "fans", re.compile(r"^مروحه(?: |$)")),
)
RULES = [(category, subcategory, re.compile(r"(?<![^\W\d_])(?:و(?=[\u0600-\u06ff]))?(?:" + terms + r")(?![^\W\d_])", re.IGNORECASE))
         for category, (_, _, children) in TAXONOMY.items() for subcategory, (_, _, terms) in children.items()]


def match_text(value):
    value = folded_name(value or "").translate(str.maketrans({"ة": "ه", "ؤ": "و", "ئ": "ي", **dict(zip("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))}))
    return " ".join(re.findall(r"[^\W_]+", value, flags=re.UNICODE))


def classify_name(value):
    form = match_text(value)
    matches = [(category, subcategory, match.group()) for category, subcategory, rule in RULES
               if (match := rule.search(form))]
    if (adhesive := GLUE_CODE.search(form)) and not any(sub == "adhesive" for _, sub, _ in matches):
        matches.append(("tools", "adhesive", adhesive.group()))
    if not matches and (container := PACKAGE_NAME.search(form)):
        kind = "boxes" if container.group().startswith("علب") else "bags"
        matches.append(("packaging", kind, container.group().strip()))
    categories = {category for category, _, _ in matches}
    if len(categories) > 1 and not re.search(r"[+＋&/،]", value or ""):
        for category, subcategory, rule in LEADING_PRODUCT:
            if head := rule.search(form):
                evidence = list(dict.fromkeys([head.group().strip(), *(word for _, _, word in matches)]))
                return category, subcategory, "leading_product_term", evidence
    if len(categories) != 1:
        return None, None, "ambiguous_terms" if matches else "no_supported_term", [word for _, _, word in matches]
    subcategories = {subcategory for _, subcategory, _ in matches}
    return matches[0][0], next(iter(subcategories)) if len(subcategories) == 1 else None, "catalog_keyword", [
        word for _, _, word in matches]


def classify_description(value):
    form = match_text(value)
    if re.fullmatch(r"(?:اجمالي|الاجمالي|الاجمالى|مبلغ اجمالي|total|invoice total)", form):
        return NON_ITEMIZED_CATEGORY, None, "total_only_description", [form]
    category, subcategory, method, evidence = classify_name(value)
    if category:
        return category, subcategory, "leading_product_term" if method == "leading_product_term" else "invoice_description", evidence
    if method == "ambiguous_terms" and re.search(r"[+＋&/،]", value or ""):
        return MIXED_CATEGORY, None, "mixed_description", evidence
    return REVIEW_CATEGORY, None, method, evidence


def taxonomy_labels(category, subcategory):
    if category in DESCRIPTION_CATEGORIES:
        en, ar = DESCRIPTION_CATEGORIES[category]
        return {"category_label": en, "category_ar": ar, "subcategory_label": None, "subcategory_ar": None}
    if category not in TAXONOMY:
        return {}
    en, ar, children = TAXONOMY[category]
    sub = children.get(subcategory)
    return {"category_label": en, "category_ar": ar, "subcategory_label": sub[0] if sub else None,
            "subcategory_ar": sub[1] if sub else None}


def catalog(retail, original_names=None):
    categories = retail.index("categories")
    original_names = original_names or {}
    result = []
    for key, product in retail.products.items():
        name = product.get("name")
        category, subcategory, method, evidence = classify_name(name)
        source = categories.get(product.get("category_id"))
        source_category = source.get("name") if source else None
        if source_category:
            category, subcategory, method, evidence = "source", None, "verified_source_key", [product["category_id"]]
        result.append({
            "id": key, "name": name, "original_name": original_names.get(key, name), "standardized_name": match_text(name), "sku": product.get("sku"),
            "product_status": "active" if product.get("active") is True else "inactive" if product.get("active") is False else "unknown",
            "unit": product.get("unit"), "category": category, "subcategory": subcategory, "source_category": source_category,
            "source_category_id": product["category_id"] if source_category else None,
            "method": method, "certainty": "verified" if source_category else "rule_supported" if category else "unclassified",
            "evidence": ", ".join(evidence), "review_status": "accepted_source" if source_category else "pending",
            **taxonomy_labels(category, subcategory),
        })
    return result


def ngrams(value):
    padded = " " + value + " "
    return {padded[position:position + 3] for position in range(len(padded) - 2)}


def document_vectors(documents):
    sets = {key: ngrams(value) for key, value in documents.items()}
    frequency = Counter(term for terms in sets.values() for term in terms)
    weights = {term: log((1 + len(documents)) / (1 + count)) + 1 for term, count in frequency.items()}
    return {key: {term: weights[term] / sqrt(sum(weights[t] ** 2 for t in terms)) for term in terms}
            for key, terms in sets.items()}


def levenshtein_ratio(left, right):
    previous = list(range(len(right) + 1))
    for i, left_char in enumerate(left, 1):
        current = [i]
        for j, right_char in enumerate(right, 1):
            current.append(min(previous[j] + 1, current[-1] + 1, previous[j - 1] + (left_char != right_char)))
        previous = current
    return 1 - previous[-1] / max(len(left), len(right))


def jaro_winkler(left, right):
    if left == right:
        return 1.0
    window = max(0, max(len(left), len(right)) // 2 - 1)
    used = set()
    matched = []
    for i, character in enumerate(left):
        for j in range(max(0, i - window), min(len(right), i + window + 1)):
            if j not in used and character == right[j]:
                used.add(j)
                matched.append(character)
                break
    if not matched:
        return 0.0
    n = len(matched)
    shifted = sum(a != b for a, b in zip(matched, (right[j] for j in sorted(used)))) / 2
    jaro = (n / len(left) + n / len(right) + (n - shifted) / n) / 3
    prefix = next((i for i, (a, b) in enumerate(zip(left[:4], right[:4])) if a != b), min(4, len(left), len(right)))
    return jaro + prefix * .1 * (1 - jaro) if jaro > .7 else jaro


def entity_candidates(retail):
    result = []
    for table in ("customers", "suppliers", "products"):
        indexed = retail.index(table)
        names = {key: match_text(row.get("name")) for key, row in indexed.items() if match_text(row.get("name"))}
        vectors = document_vectors(names)
        blocks = {}
        for key, name in names.items():
            row = indexed[key]
            sku = str(row.get("sku") or "").strip().casefold() if table == "products" else ""
            for block in {name[:2], *("word:" + word for word in name.split() if len(word) >= 3),
                          *(["sku:" + sku] if sku else [])}:
                if block:
                    blocks.setdefault(block, []).append(key)
        pairs = {tuple(sorted((left, right))) for block in blocks.values() for left, right in combinations(block, 2)}
        for left, right in sorted(pairs):
            a, b = names[left], names[right]
            keys_a, keys_b = set(a.split()), set(b.split())
            score_tokens = len(keys_a & keys_b) / len(keys_a | keys_b)
            score_ngram = sum(weight * vectors[right].get(term, 0) for term, weight in vectors[left].items())
            row_a, row_b = indexed[left], indexed[right]
            sku_match = table == "products" and bool(row_a.get("sku")) and str(row_a["sku"]).strip().casefold() == str(row_b.get("sku") or "").strip().casefold()
            if a != b and not sku_match and score_ngram < .38 and SequenceMatcher(None, a, b).ratio() < .82:
                continue
            score_edit = levenshtein_ratio(a, b)
            score = .55 * score_edit + .30 * score_ngram + .15 * score_tokens
            if not (a == b or sku_match or score >= .75):
                continue
            conflicts = [field for field in ("branch_id", "type", "sku", "unit_price")
                         if row_a.get(field) is not None and row_b.get(field) is not None and row_a[field] != row_b[field]]
            digits_a, digits_b = re.findall(r"\d+", a), re.findall(r"\d+", b)
            if table == "products" and digits_a != digits_b:
                conflicts.append("variant_numbers")
            identity = sha256(f"{table}|{left}|{right}".encode()).hexdigest()[:24]
            evidence = ["normalized_exact"] if a == b else ["fuzzy_name"]
            if sku_match:
                evidence.append("shared_sku")
            result.append({"id": identity, "entity": table, "left_id": left, "right_id": right, "left_name": row_a["name"],
                           "right_name": row_b["name"], "score": round(score * 100, 2), "evidence": ", ".join(evidence),
                           "edit_similarity": round(score_edit * 100, 2), "jaro_winkler": round(100 * jaro_winkler(a, b), 2),
                           "ngram_similarity": round(score_ngram * 100, 2),
                           "token_similarity": round(score_tokens * 100, 2), "conflicts": ", ".join(conflicts),
                           "confidence": "strong_signal" if not conflicts and (a == b or sku_match) else "review_required",
                           "recommendation": "verify_identifiers_and_variants", "review_status": "open"})
    return sorted(result, key=lambda row: (-row["score"], row["id"]))
