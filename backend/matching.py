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

import images

MATCH_MIN_SIM = 60.0  # to be validated on labelled data

# controlled vocabulary: canonical value -> stems found in LT/EN names (accents removed)
TYPES = {
    "oat": ["aviz", "oat"], "almond": ["migdol", "almond"], "soy": ["soj", "soya", "soy"],
    "coconut": ["kokos", "coconut"], "rice": ["ryz", "rice"], "hazelnut": ["lazdyn", "hazelnut"],
    "pea": ["zirni", "pea "], "cashew": ["anakard", "cashew"], "buckwheat": ["grik"],
}
VARIANTS = {
    "barista": ["barista"],
    "sugar_free": ["be cukr", "no sugar", "unsweet", "zero", "nesaldint"],
    # "no ADDED sugar" is a different claim from "sugar-free" (term paper, section 1.3)
    "no_added_sugar": ["pridet", "nepapildyt", "no added"],
    "cinnamon": ["cinamon", "cinnamon"], "vanilla": ["vanil"],
    "chocolate": ["sokolad", "chocol", "kakav", "mocha"], "matcha": ["maci", "matcha"],
    "caramel": ["karamel", "caramel"], "mango": ["mang"], "organic": ["ekolog", "organic", " bio "],
}
NOT_BRAND = {"BARISTA", "ZERO", "BIO", "ORIGINAL", "ORGANIC", "UAT", "UHT", "KIDS"}
BRAND_ALIASES = {"VALSOJA": "VALSOIA", "NATURLI": "NATURLI'"}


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


def _brand(b):
    b = strip_accents(b).upper().strip()
    return BRAND_ALIASES.get(b, b)


def guess_brand(name: str, brand: str = None):
    if brand:
        return _brand(brand)
    for tok in re.findall(r"[^\W\d_]{3,}", name or ""):
        if tok.isupper() and strip_accents(tok).upper() not in NOT_BRAND:
            return _brand(tok)
    return None


def _find(table, text):
    # a stem must start a word: the brand VALSOJA must not read as "soj" (soy)
    t = f" {norm(text)} "
    return frozenset(k for k, stems in table.items()
                     if any(re.search(r"(?<![a-z0-9])" + re.escape(s.strip()), t) for s in stems))


# words that describe every drink in the category or only repeat label claims, not the product itself
GENERIC = {"gerimas", "drink", "milk", "pienas", "be", "su", "ir", "and", "skonio", "vnt", "no", "added", "original",
           "augalinis", "augalines", "kilmes", "laktozes", "glitimo", "pieno", "baltymo", "baltymu", "dirbtiniu",
           "konservantu", "uat", "uht", "natural", "naturalus", "kalciu", "kalcis", "vitaminais", "vitaminu",
           "jodu", "praturtintas", "praturtinta", "kavai"}
SIZE_RE = re.compile(r"\d+(?:[.,]\d+)?\s*(?:ml|l|kg|g)\b")


def residual(name: str, brand: str = None) -> str:
    """Words NOT explained by type, variant, brand, size or generic terms.
    Cross-language names ('oat drink' / 'avizu gerimas') then compare as equal."""
    stems = [s.strip() for tbl in (TYPES, VARIANTS) for v in tbl.values() for s in v]
    stems += ["cukr", "sugar", "sweet"]
    b = norm(brand or "")
    out = []
    for t in norm(SIZE_RE.sub(" ", strip_accents(name or "").lower())).split():
        if t in GENERIC or t == b or (b and _brand(t) == b.upper()) or re.fullmatch(r"[\d.,]+|ml|l|g|kg", t):
            continue
        if any(st and t.startswith(st.split()[0]) for st in stems):
            continue
        out.append(t)
    return " ".join(out)


def features(name, brand=None, size_text=None):
    return {
        "types": _find(TYPES, name), "variants": _find(VARIANTS, name),
        "size": parse_size(size_text) or parse_size(name), "brand": guess_brand(name, brand),
        "norm": norm(name), "residual": residual(name, (guess_brand(name, brand) or "").lower()),
    }


# Label claims that one shop prints and the other often leaves out: never a reason to split.
SOFT_VARIANTS = {"no_added_sugar"}
PHOTO_SAME = 8      # pHash distance (0..64) for "same pack shot"; tune on labelled pairs
PHOTO_CLOSE = 4     # very close photos: worth a human look even if a variant word differs


def compare(a: dict, b: dict, photo_distance=None):
    """Return (status, score, reason). a, b are outputs of features().
    photo_distance: pHash distance of the two product photos, if both are known."""
    if a["types"] != b["types"]:
        return "no", 0.0, f"different drink type {set(a['types'])} vs {set(b['types'])}"
    if a["size"] != b["size"]:
        return "no", 0.0, "different package size"
    if a["brand"] and b["brand"] and a["brand"] != b["brand"]:
        return "no", 0.0, "different brand"
    if (a["variants"] - SOFT_VARIANTS) != (b["variants"] - SOFT_VARIANTS):
        if photo_distance is not None and photo_distance <= PHOTO_CLOSE:
            return "uncertain", 50.0, "variant words differ, but the photos are almost identical"
        return "no", 0.0, f"different variant {set(a['variants'])} vs {set(b['variants'])}"
    ra, rb = a["residual"], b["residual"]
    sim = 100.0 if not ra and not rb else fuzz.ratio(ra, rb)   # unexplained words must agree
    photo_ok = photo_distance is not None and photo_distance <= PHOTO_SAME
    if not (a["brand"] and b["brand"]):
        return ("match", sim, "brand unknown on one side, photos agree") if photo_ok else ("uncertain", sim, "brand unknown on one side")
    if sim >= MATCH_MIN_SIM:
        return "match", sim, "type, size, variant, brand agree"
    if photo_ok:
        return "match", sim, "names differ, photos agree"
    return "uncertain", sim, "attributes agree but unexplained words differ"


def block_key(f):
    """Blocking (NFR-03): only items with the same drink type and package size are compared."""
    return (f["types"], f["size"])


def assign_products(conn, category_name: str) -> dict:
    """Link every unlinked shop_item to a canonical product (or create one)."""
    stats = {"matched": 0, "created": 0, "review": 0, "compared": 0, "all_pairs": 0}
    rank = {"match": 2, "uncertain": 1}
    with conn.cursor() as cur:
        cur.execute("INSERT INTO categories(name) VALUES (%s) ON CONFLICT (name) DO NOTHING", (category_name,))
        cur.execute("SELECT id FROM categories WHERE name=%s", (category_name,))
        cat_id = cur.fetchone()["id"]
        cur.execute("SELECT item_a, item_b, decision FROM match_decisions")
        decided = {frozenset((d["item_a"], d["item_b"])): d["decision"] for d in cur.fetchall()}

        # canonical products with their features, grouped into blocks
        cur.execute("""SELECT p.*,
                         (SELECT array_agg(s.id) FROM shop_items s WHERE s.product_id=p.id) AS member_ids,
                         (SELECT array_agg(s.shop_id) FROM shop_items s WHERE s.product_id=p.id) AS member_shops,
                         (SELECT s.image_hash FROM shop_items s WHERE s.product_id=p.id AND s.image_hash IS NOT NULL LIMIT 1) AS image_hash
                       FROM products p WHERE p.category_id=%s""", (cat_id,))
        products, blocks = {}, {}

        def add_product(p):
            f = features(p["name"], p["brand"], f"{p['package_quantity']} {p['package_unit']}" if p["package_quantity"] else None)
            products[p["id"]] = {**p, "f": f, "member_ids": list(p["member_ids"] or []), "member_shops": list(p["member_shops"] or [])}
            blocks.setdefault(block_key(f), []).append(p["id"])

        for p in cur.fetchall():
            add_product(p)

        cur.execute("SELECT * FROM shop_items WHERE product_id IS NULL ORDER BY id")
        for it in cur.fetchall():
            fi = features(it["raw_name"], it["raw_brand"], it["raw_package_size"])
            stats["all_pairs"] += len(products)
            best = None
            for pid in blocks.get(block_key(fi), []):
                p = products[pid]
                if it["shop_id"] in p["member_shops"]:   # one canonical product holds at most one item per shop
                    continue
                verdicts = {decided.get(frozenset((it["id"], m_id))) for m_id in p["member_ids"]}
                if "reject" in verdicts:                 # a person said: not the same product
                    continue
                if "link" in verdicts:                   # a person said: same product
                    best = ("match", 100.0, "confirmed by a person", pid); break
                stats["compared"] += 1
                status, score, reason = compare(fi, p["f"], images.distance(it.get("image_hash"), p["image_hash"]))
                if status != "no" and (best is None or (rank[status], score) > (rank[best[0]], best[1])):
                    best = (status, score, reason, pid)
            if best and best[0] == "match":
                cur.execute("UPDATE shop_items SET product_id=%s WHERE id=%s", (best[3], it["id"]))
                products[best[3]]["member_ids"].append(it["id"]); products[best[3]]["member_shops"].append(it["shop_id"])
                stats["matched"] += 1
                continue
            size = fi["size"]
            cur.execute("""INSERT INTO products(category_id,name,brand,package_quantity,package_unit)
                           VALUES (%s,%s,%s,%s,%s) RETURNING *""",
                        (cat_id, it["raw_name"], fi["brand"], size[0] if size else None, size[1] if size else None))
            newp = cur.fetchone()
            cur.execute("UPDATE shop_items SET product_id=%s WHERE id=%s", (newp["id"], it["id"]))
            add_product({**newp, "member_ids": [it["id"]], "member_shops": [it["shop_id"]], "image_hash": it.get("image_hash")})
            stats["created"] += 1
            if best:  # uncertain candidate -> keep for review instead of merging silently
                cur.execute("""INSERT INTO match_review(shop_item_id, product_id, score, reason)
                               VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                            (it["id"], best[3], best[1], best[2]))
                stats["review"] += 1
    conn.commit()
    return stats


def rematch_all(conn, category_name: str) -> dict:
    """Drop canonical products and links, then match again with the current rules.
    Shop items and their price history are kept."""
    with conn.cursor() as cur:
        cur.execute("DELETE FROM match_review")  # human decisions in match_decisions are kept
        cur.execute("UPDATE shop_items SET product_id = NULL")
        cur.execute("DELETE FROM products")
    conn.commit()
    return assign_products(conn, category_name)


def decide(conn, review_id: int, decision: str) -> dict:
    """A person settles one uncertain pair. 'link' merges the item into the candidate product."""
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM match_review WHERE id=%s", (review_id,))
        r = cur.fetchone()
        if not r:
            return {"ok": False}
        cur.execute("SELECT id FROM shop_items WHERE product_id=%s ORDER BY id LIMIT 1", (r["product_id"],))
        other = cur.fetchone()
        if other:
            a, b = sorted((r["shop_item_id"], other["id"]))
            cur.execute("""INSERT INTO match_decisions(item_a, item_b, decision) VALUES (%s,%s,%s)
                           ON CONFLICT (item_a, item_b) DO UPDATE SET decision=EXCLUDED.decision, decided_at=now()""",
                        (a, b, decision))
        if decision == "link":
            cur.execute("SELECT product_id FROM shop_items WHERE id=%s", (r["shop_item_id"],))
            old = cur.fetchone()["product_id"]
            cur.execute("UPDATE shop_items SET product_id=%s WHERE id=%s", (r["product_id"], r["shop_item_id"]))
            cur.execute("DELETE FROM match_review WHERE shop_item_id=%s OR product_id=%s", (r["shop_item_id"], old))
            cur.execute("DELETE FROM products p WHERE p.id=%s AND NOT EXISTS (SELECT 1 FROM shop_items s WHERE s.product_id=p.id)", (old,))
        else:
            cur.execute("DELETE FROM match_review WHERE id=%s", (review_id,))
    conn.commit()
    return {"ok": True}
