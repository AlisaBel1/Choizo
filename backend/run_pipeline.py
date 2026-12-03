"""Nightly pipeline: scrape -> save -> match.

    python3 run_pipeline.py --barbora slugs.txt --rimi rimi_urls.txt
    python3 run_pipeline.py --from-json barbora.json rimi.json     (offline, no scraping)
Schedule with cron, e.g.  0 3 * * *  (03:00 local time, requirement NFR-01).
"""
import argparse, json, time

import db, images, matching

CATEGORY = "Plant-based drinks"
PAUSE = 1.0
MIN_SHARE = 0.5   # a shop that suddenly returns less than half of its known items is treated as broken


def validate(recs, conn):
    """NFR-05: drop records that cannot be right, and skip a shop whose result looks broken
    (then its last valid data stays in the database, NFR-04)."""
    good, dropped = [], 0
    for r in recs:
        p = r.get("price")
        if not r.get("raw_name") or not r.get("external_id") or not isinstance(p, (int, float)) or not 0 < p < 500:
            dropped += 1
            print(f"WARN invalid record skipped: {r.get('shop')} {r.get('external_id')} {r.get('raw_name')!r} price={p!r}")
            continue
        good.append(r)
    with conn.cursor() as cur:
        cur.execute("SELECT s.name, count(*) AS n FROM shop_items si JOIN shops s ON s.id = si.shop_id GROUP BY s.name")
        known = {x["name"]: x["n"] for x in cur.fetchall()}
    out = []
    for shop in sorted({r["shop"] for r in good} | set(known)):
        mine = [r for r in good if r["shop"] == shop]
        if known.get(shop) and len(mine) < MIN_SHARE * known[shop]:
            print(f"ERROR {shop}: got {len(mine)} products, expected about {known[shop]}. "
                  f"The site may have changed; keeping the last valid {shop} data.")
            continue
        out.extend(mine)
    if dropped:
        print(f"validation: {dropped} invalid records skipped")
    return out


def scrape(barbora_file, rimi_file):
    recs = []
    if barbora_file:
        import barbora_scraper as b
        s = b.make_session()
        for slug in [l.strip() for l in open(barbora_file) if l.strip()]:
            try:
                recs.append(b.parse_product(b.fetch_product(slug, s)))
            except Exception as e:
                print(f"WARN barbora {slug}: {e}")
            time.sleep(PAUSE)  # NFR-06: at most one request per second
    if rimi_file:
        import requests, rimi_scraper as r
        s = requests.Session(); s.headers["user-agent"] = "Mozilla/5.0"
        for url in [l.strip() for l in open(rimi_file) if l.strip()]:
            try:
                resp = s.get(url, timeout=20); resp.raise_for_status()
                recs.append(r.parse_product(resp.text, url))
            except Exception as e:
                print(f"WARN rimi {url}: {e}")
            time.sleep(PAUSE)
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--barbora"); ap.add_argument("--rimi")
    ap.add_argument("--from-json", nargs="*")
    ap.add_argument("--rematch", action="store_true", help="match all products again with the current rules")
    ap.add_argument("--no-photos", action="store_true", help="skip downloading photos for matching")
    a = ap.parse_args()
    if a.from_json:
        recs = [r for f in a.from_json for r in json.load(open(f, encoding="utf-8"))]
    else:
        recs = scrape(a.barbora, a.rimi)
    conn = db.connect()
    db.init_schema(conn)
    if a.rematch and not (a.barbora or a.rimi or a.from_json):
        if not a.no_photos:
            print("photo hashes:", images.hash_missing(conn))
        print("re-matched:", matching.rematch_all(conn, CATEGORY))
        return
    recs = validate(recs, conn)
    # NFR-04: if nothing was collected, keep the last valid data untouched
    if not recs:
        print("No records collected; database left unchanged.")
        return
    db.save_records(conn, recs)
    if not a.no_photos:
        print("photo hashes:", images.hash_missing(conn))
    print("saved", len(recs), "records;", matching.assign_products(conn, CATEGORY))


if __name__ == "__main__":
    main()
