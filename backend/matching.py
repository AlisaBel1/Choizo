"""Baseline product matching (entity resolution) for plant-based drinks.

Interpretable rules instead of a trained model (see term paper, section 1.3):
  hard checks  - same drink type, same package size, same variant, compatible brand
  soft score   - fuzzy similarity (rapidfuzz) of the words the hard checks cannot explain
  result       - 'match' | 'uncertain' | 'no'   (link / undecided / not link)
Thresholds are first guesses and must be tuned on a manually labelled set.
"""
import re
import unicodedata

from rapidfuzz import fuzz

MATCH_MIN_SIM = 60.0  # to be validated on labelled data

# controlled vocabulary: canonical value -> stems found in LT/EN names (accents removed)
TYPES = {
    "oat": ["avizu", "avizos", "oat"], "almond": ["migdol", "almond"], "soy": ["soju", "soya", "soy"],
    "coconut": ["kokos", "coconut"], "rice": ["ryziu", "rice"], "hazelnut": ["lazdyn", "hazelnut"],
    "pea": ["zirniu", "pea "], "cashew": ["anakard", "cashew"],
}
VARIANTS = {
    "barista": ["barista"],
    "sugar_free": ["be cukr", "no sugar", "unsweet", "zero", "nesaldint"],
    "cinnamon": ["cinamon", "cinnamon"], "vanilla": ["vanil"],
    "chocolate": ["sokolad", "chocol", "kakav"], "organic": ["ekolog", "organic", " bio "],
    "calcium_plus": ["su kalciu", "calcium"],
}
NOT_BRAND = {"BARISTA", "ZERO", "BIO", "ORIGINAL", "ORGANIC"}


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c))


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w%.]+", " ", strip_accents(s).lower())).strip()


def parse_size(text: str):
    """'1 l' -> (1000.0, 'ml'); '250 g' -> (250.0, 'g'); None if not found."""
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(ml|l|kg|g)\b", (text or "").lower())
    if not m:
        return None
    qty, unit = float(m.group(1).replace(",", ".")), m.group(2)
    return {"l": (qty * 1000, "ml"), "kg": (qty * 1000, "g")}.get(unit, (qty, unit))


def guess_brand(name: str, brand: str = None):
    if brand:
        return strip_accents(brand).upper().strip()
    for tok in re.findall(r"[^\W\d_]{3,}", name or ""):
        if tok.isupper() and strip_accents(tok).upper() not in NOT_BRAND:
            return strip_accents(tok).upper()
    return None


def _find(table, text):
    t = f" {norm(text)} "
    return frozenset(k for k, stems in table.items() if any(s in t for s in stems))


GENERIC = {"gerimas", "drink", "milk", "pienas", "be", "su", "ir", "and", "skonio", "vnt", "no", "added", "original"}


def residual(name: str, brand: str = None) -> str:
    """Words NOT explained by type, variant, brand, size or generic terms.
    Cross-language names ('oat drink' / 'avizu gerimas') then compare as equal."""
    stems = [s.strip() for tbl in (TYPES, VARIANTS) for v in tbl.values() for s in v]
    stems += ["cukr", "sugar", "sweet"]
    b = norm(brand or "")
    out = []
    for t in norm(name).split():
        if t in GENERIC or t == b or re.fullmatch(r"[\d.,]+|ml|l|g|kg", t):
            continue
        if any(st and st.split()[0] in t for st in stems):
            continue
        out.append(t)
    return " ".join(out)


def features(name, brand=None, size_text=None):
    return {
        "types": _find(TYPES, name), "variants": _find(VARIANTS, name),
        "size": parse_size(size_text) or parse_size(name), "brand": guess_brand(name, brand),
        "norm": norm(name), "residual": residual(name, guess_brand(name, brand)),
    }


def compare(a: dict, b: dict):
    """Return (status, score, reason). a, b are outputs of features()."""
    if a["types"] != b["types"]:
        return "no", 0.0, f"different drink type {set(a['types'])} vs {set(b['types'])}"
    if a["size"] != b["size"]:
        return "no", 0.0, "different package size"
    if a["variants"] != b["variants"]:
        return "no", 0.0, f"different variant {set(a['variants'])} vs {set(b['variants'])}"
    if a["brand"] and b["brand"] and a["brand"] != b["brand"]:
        return "no", 0.0, "different brand"
    ra, rb = a["residual"], b["residual"]
    sim = 100.0 if not ra and not rb else fuzz.ratio(ra, rb)   # unexplained words must agree
    if not (a["brand"] and b["brand"]):
        return "uncertain", sim, "brand unknown on one side"
    if sim >= MATCH_MIN_SIM:
        return "match", sim, "type, size, variant, brand agree"
    return "uncertain", sim, "attributes agree but unexplained words differ"


def assign_products(conn, category_name: str) -> dict:
    """Link every unlinked shop_item to a canonical product (or create one)."""
    stats = {"matched": 0, "created": 0, "review": 0}
    with conn.cursor() as cur:
        cur.execute("INSERT INTO categories(name) VALUES (%s) ON CONFLICT (name) DO NOTHING", (category_name,))
        cur.execute("SELECT id FROM categories WHERE name=%s", (category_name,))
        cat_id = cur.fetchone()["id"]
        cur.execute("SELECT * FROM shop_items WHERE product_id IS NULL ORDER BY id")
        items = cur.fetchall()
        for it in items:
            fi = features(it["raw_name"], it["raw_brand"], it["raw_package_size"])
            cur.execute("""SELECT p.*, (SELECT s.id FROM shop_items s WHERE s.product_id=p.id AND s.shop_id=%s LIMIT 1) AS same_shop
                           FROM products p WHERE p.category_id=%s""", (it["shop_id"], cat_id))
            best = None
            for p in cur.fetchall():
                if p["same_shop"]:       # one canonical product holds at most one item per shop
                    continue
                fp = features(p["name"], p["brand"], f"{p['package_quantity']} {p['package_unit']}"
                              if p["package_quantity"] else None)
                status, score, reason = compare(fi, fp)
                rank = {"match": 2, "uncertain": 1}
                if status != "no" and (best is None or (rank[status], score) > (rank[best[0]], best[1])):
                    best = (status, score, reason, p["id"])
            if best and best[0] == "match":
                cur.execute("UPDATE shop_items SET product_id=%s WHERE id=%s", (best[3], it["id"]))
                stats["matched"] += 1
                continue
            size = fi["size"]
            cur.execute("""INSERT INTO products(category_id,name,brand,package_quantity,package_unit)
                           VALUES (%s,%s,%s,%s,%s) RETURNING id""",
                        (cat_id, it["raw_name"], fi["brand"], size[0] if size else None, size[1] if size else None))
            pid = cur.fetchone()["id"]
            cur.execute("UPDATE shop_items SET product_id=%s WHERE id=%s", (pid, it["id"]))
            stats["created"] += 1
            if best:  # uncertain candidate -> keep for review instead of merging silently
                cur.execute("""INSERT INTO match_review(shop_item_id, product_id, score, reason)
                               VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                            (it["id"], best[3], best[1], best[2]))
                stats["review"] += 1
    conn.commit()
    return stats
