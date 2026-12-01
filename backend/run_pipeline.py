"""Nightly pipeline: scrape -> save -> match.

    python3 run_pipeline.py --barbora slugs.txt --rimi rimi_urls.txt
    python3 run_pipeline.py --from-json barbora.json rimi.json     (offline, no scraping)
Schedule with cron, e.g.  0 3 * * *  (03:00 local time, requirement NFR-01).
"""
import argparse, json

import db, images, matching

CATEGORY = "Plant-based drinks"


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
    if rimi_file:
        import requests, rimi_scraper as r
        s = requests.Session(); s.headers["user-agent"] = "Mozilla/5.0"
        for url in [l.strip() for l in open(rimi_file) if l.strip()]:
            try:
                resp = s.get(url, timeout=20); resp.raise_for_status()
                recs.append(r.parse_product(resp.text, url))
            except Exception as e:
                print(f"WARN rimi {url}: {e}")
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
