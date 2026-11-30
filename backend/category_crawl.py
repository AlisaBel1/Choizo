"""Collect every product link of a category, so the scrapers cover the whole category.

    python3 category_crawl.py rimi     > rimi_urls.txt
    python3 category_crawl.py barbora  > slugs.txt

It reads the category pages as HTML and keeps every product link it finds, page by page,
until a page brings nothing new. If a shop renders its list only with JavaScript and this
finds nothing, use the browser snippet in README.md (section "Product links by hand").
"""
import re, sys, time
import requests

CATEGORIES = {
    "rimi": "https://www.rimi.lt/e-parduotuve/lt/produktai/augaliniai-produktai/augaliniai-gerimai/augaliniai-gerimai/c/SH-77-23",
    "barbora": "https://barbora.lt/pieno-gaminiai-kiausiniai-ir-majonezas/augaliniai-produktai/augaliniai-gerimai-ir-grietinele",
}
PAGE_PARAM = {"rimi": "currentPage", "barbora": "page"}
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36")


def links_rimi(html):
    return {"https://www.rimi.lt" + m for m in re.findall(r'href="(/e-parduotuve/lt/produktai/[^"]+/p/\d+)"', html)}


def links_barbora(html):
    found = set(re.findall(r'href="/p/([a-z0-9-]+)"', html))
    # Barbora's pages also embed product JSON: "url":"<slug>" next to the category code G0E5
    found |= set(re.findall(r'"url":"([a-z0-9-]+)","categoryPathUrl":"c/G0E5', html))
    return found


def crawl(shop, max_pages=20):
    s = requests.Session(); s.headers.update({"user-agent": UA, "accept-language": "lt-LT,lt;q=0.9"})
    base, param = CATEGORIES[shop], PAGE_PARAM[shop]
    extract = links_rimi if shop == "rimi" else links_barbora
    seen = set()
    for page in range(1, max_pages + 1):
        url = f"{base}?{param}={page}" + ("&pageSize=80" if shop == "rimi" else "")
        r = s.get(url, timeout=20)
        if r.status_code != 200:
            print(f"WARN page {page}: HTTP {r.status_code}", file=sys.stderr); break
        new = extract(r.text) - seen
        print(f"INFO page {page}: {len(new)} new links", file=sys.stderr)
        if not new:
            break
        seen |= new
        time.sleep(1.0)  # NFR-06
    if not seen:
        print("WARN no product links found: use the browser snippet from README.md", file=sys.stderr)
    return sorted(seen)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in CATEGORIES:
        sys.exit(__doc__)
    print("\n".join(crawl(sys.argv[1])))
