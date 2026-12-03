"""Rimi product scraper (Source 2), DRAFT based on the product page markup.

Rimi serves product pages as HTML:
  - product code:  <div data-product-code="962515">
  - name:          <h1 id="product_name">
  - unit price:    <p class="price-per">3,89 €/l</p>
  - structured data: <script type="application/ld+json"> (schema.org Product)

Usage:
    python3 rimi_scraper.py urls.txt        # one product URL per line (live)
    python3 rimi_scraper.py --file page.html [url]   # offline test on saved HTML
"""
import json, re, sys, time
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

SHOP_NAME = "Rimi"


def _num(text):
    m = re.search(r"(\d+)[,.](\d+)|(\d+)", text or "")
    if not m:
        return None
    return float(f"{m.group(1)}.{m.group(2)}") if m.group(1) else float(m.group(3))


def _ld_product(soup):
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except (ValueError, TypeError):
            continue
        for item in (data if isinstance(data, list) else [data]):
            if isinstance(item, dict) and item.get("@type") == "Product":
                return item
    return {}


def parse_product(html: str, url: str = None) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    ld = _ld_product(soup)
    offers = ld.get("offers") or {}
    if isinstance(offers, list):
        offers = offers[0] if offers else {}

    code_tag = soup.select_one("[data-product-code]")
    name_tag = soup.select_one("#product_name")
    name = (name_tag.get_text(" ", strip=True) if name_tag else None) or ld.get("name")

    price = _num(str(offers.get("price"))) if offers.get("price") is not None else None
    if price is None:  # fallback: visible price like "3 89" in div.price
        p = soup.select_one(".price-wrapper .price")
        if p:
            digits = re.findall(r"\d+", p.get_text(" ", strip=True))
            if len(digits) >= 2:
                price = float(f"{digits[0]}.{digits[1]}")

    # A discount shows the normal price struck through in p.price__old-price;
    # the main price and the structured data then hold the discounted price.
    old_tag = soup.select_one(".price-wrapper .price__old-price") or soup.select_one(".price__old-price")
    regular = _num(old_tag.get_text(" ", strip=True)) if old_tag else None
    promo = None
    if regular is not None and price is not None and regular > price:
        promo, price = price, regular
    box = soup.select_one(".product__main") or soup
    box_text = box.get_text(" ", strip=True).lower()
    needs_card = promo is not None and ("mano rimi" in box_text or "kortel" in box_text)
    notice = box.select_one(".notice")
    until = re.search(r"iki\s+(\d{4}\.\d{2}\.\d{2})", notice.get_text(" ", strip=True)) if notice else None

    per = soup.select_one("p.price-per")
    per_text = per.get_text(" ", strip=True) if per else ""
    unit_m = re.search(r"€\s*/\s*(\w+)", per_text)

    brand = ld.get("brand")
    brand = brand.get("name") if isinstance(brand, dict) else brand
    size = re.search(r",\s*([\d.,]+\s*(?:ml|l|g|kg))\s*$", name or "", re.I)

    img = ld.get("image")
    if isinstance(img, list):
        img = img[0] if img else None
    if not img:
        og = soup.find("meta", property="og:image")
        img = og.get("content") if og else None

    return {
        "shop": SHOP_NAME,
        "external_id": code_tag["data-product-code"] if code_tag else ld.get("sku"),
        "raw_name": name,
        "raw_brand": brand,
        "raw_package_size": size.group(1) if size else None,
        "gtin": ld.get("gtin13") or ld.get("gtin") or None,
        "source_url": url,
        "image_url": img,
        "price": price,
        "promo_price": promo,
        "unit_price": _num(per_text),
        "unit_price_unit": unit_m.group(1) if unit_m else None,
        "currency": offers.get("priceCurrency") or "EUR",
        "is_promotion": promo is not None,
        "promotion_needs_loyalty_card": needs_card if promo is not None else None,
        "promotion_valid_to": until.group(1).replace(".", "-") if until else None,
        "scraped_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def main(argv):
    if len(argv) >= 3 and argv[1] == "--file":
        html = open(argv[2], encoding="utf-8").read()
        print(json.dumps(parse_product(html, argv[3] if len(argv) > 3 else None),
                         ensure_ascii=False, indent=2))
        return
    if len(argv) != 2:
        sys.exit(__doc__)
    s = requests.Session()
    s.headers.update({
        "accept-language": "lt-LT,lt;q=0.9,en;q=0.8",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36",
    })
    urls = [l.strip() for l in open(argv[1], encoding="utf-8") if l.strip()]
    out = []
    for u in urls:
        try:
            r = s.get(u, timeout=20); r.raise_for_status()
            out.append(parse_product(r.text, u))
        except Exception as e:
            print(f"WARN {u}: {e}", file=sys.stderr)
        time.sleep(1.0)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print(f"INFO: extracted {len(out)} of {len(urls)} products", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
