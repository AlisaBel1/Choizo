"""Barbora product scraper (Source 1).

Uses the JSON endpoint the barbora.lt site itself calls:
    GET https://barbora.lt/proxy/api/v1/product/by-url/<slug>

Usage:
    python3 barbora_scraper.py slugs.txt            # live, one slug per line
    python3 barbora_scraper.py --file sample.json   # offline test of the parser

If the site answers 403 (Cloudflare), set BARBORA_COOKIE to the Cookie header
copied from your browser (never commit it to git; it expires).
"""
import json, os, re, sys, time
from datetime import datetime, timezone

import requests

BASE = "https://barbora.lt"
API = BASE + "/proxy/api/v1/product/by-url/{slug}"
SHOP_NAME = "Barbora"


def regular_price(raw: dict):
    """Price WITHOUT loyalty-card conditions (requirement FR-01).

    In Barbora data a 'Discount' promotion that needs a loyalty card already
    has the discounted value in `price` and the normal one in `oldPrice`.
    Multi-buy deals (XForY, CategoryPercentage) keep the normal price in `price`.
    """
    promo = raw.get("promotion") or {}
    if promo.get("loyaltyCardRequired") and promo.get("oldPrice") is not None:
        return promo["oldPrice"]
    return raw.get("price")


def promo_price(raw: dict):
    """Discounted price for simple 'Discount' promotions (loyalty card or not).

    Multi-buy deals (XForY, CategoryPercentage) are not converted to a single
    price here: the raw promotion is kept in `promotion` and handled later.
    """
    promo = raw.get("promotion") or {}
    if promo.get("type") == "Discount":
        return raw.get("price")
    return None


def parse_product(raw: dict) -> dict:
    """Map Barbora JSON to the fields of our shop_items / prices tables."""
    title = raw.get("title")
    m = re.search(r",\s*([\d.,]+\s*(?:ml|l|g|kg))\s*$", title or "", re.I)
    comp = raw.get("comparativeUnit") or {}
    promo = raw.get("promotion")
    return {
        "shop": SHOP_NAME,
        "external_id": raw.get("id"),
        "raw_name": title,
        "raw_brand": raw.get("brand"),
        "raw_package_size": m.group(1) if m else None,
        "net_amount": raw.get("netAmount"),
        "source_url": f"{BASE}/p/{raw.get('url')}" if raw.get("url") else None,
        "image_url": (raw.get("images") or raw.get("imagesOriginal") or [raw.get("image")])[0],
        "price": regular_price(raw),
        "promo_price": promo_price(raw),
        "displayed_price": raw.get("price"),
        "unit_price": comp.get("price"),
        "unit_price_unit": comp.get("type"),
        "currency": "EUR",
        "is_promotion": promo is not None,
        "promotion_type": (promo or {}).get("type"),
        "promotion": promo,
        "promotion_needs_loyalty_card": (promo or {}).get("loyaltyCardRequired"),
        "promotion_valid_to": (promo or {}).get("validTo"),
        "attributes": raw.get("productAttributes"),
        "ingredients": raw.get("ingredients"),
        "allergens": raw.get("allergens"),
        "available": raw.get("status") == "active",
        "scraped_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def fetch_product(slug: str, session: requests.Session) -> dict:
    slug = slug.rstrip("/").split("/p/")[-1].split("?")[0]   # a full link works too
    r = session.get(API.format(slug=slug), timeout=20)
    r.raise_for_status()
    return r.json()


def make_session() -> requests.Session:
    s = requests.Session()
    s.headers.update({
        "accept": "application/json, */*",
        "accept-language": "lt-LT,lt;q=0.9,en;q=0.8",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36",
        "referer": BASE + "/",
    })
    if os.environ.get("BARBORA_COOKIE"):
        s.headers["cookie"] = os.environ["BARBORA_COOKIE"]
    return s


def main(argv):
    if len(argv) == 3 and argv[1] == "--file":
        raw = json.load(open(argv[2], encoding="utf-8"))
        print(json.dumps(parse_product(raw), ensure_ascii=False, indent=2))
        return
    if len(argv) != 2:
        sys.exit(__doc__)
    slugs = [l.strip() for l in open(argv[1], encoding="utf-8") if l.strip()]
    s, out = make_session(), []
    for slug in slugs:
        try:
            out.append(parse_product(fetch_product(slug, s)))
        except requests.HTTPError as e:
            print(f"WARN {slug}: HTTP {e.response.status_code}", file=sys.stderr)
        except Exception as e:
            print(f"WARN {slug}: {e}", file=sys.stderr)
        time.sleep(1.0)  # be polite to the site
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print(f"INFO: extracted {len(out)} of {len(slugs)} products", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
