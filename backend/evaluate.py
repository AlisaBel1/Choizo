"""Evaluation for the term paper (task 5): matching quality, blocking, API speed.

1) Make the labelling sheet from the current database:
       python3 evaluate.py export pairs.csv
   Open pairs.csv (Numbers / Excel / VS Code). In the column "same" write y if the two
   products are the same product, n if not. Check the shop pages when unsure.
2) Score the matcher against your labels:
       python3 evaluate.py score pairs.csv
3) Blocking effect and matching time (NFR-03):
       python3 evaluate.py blocking
4) API response time (NFR-02), with the API running:
       python3 evaluate.py latency

Pairs in the sheet: every Barbora/Rimi pair with the same drink type and package size and no
conflicting brand. Pairs outside it differ in type, size or brand and are not the same product.
"""
import csv, statistics, sys, time
import concurrent.futures as cf

import db, matching


def _items(cur, shop):
    cur.execute("""SELECT si.id, si.raw_name, si.raw_brand, si.raw_package_size, si.product_id, si.image_hash
                   FROM shop_items si JOIN shops s ON s.id = si.shop_id WHERE s.name = %s ORDER BY si.id""", (shop,))
    return cur.fetchall()


def export(path):
    conn = db.connect()
    with conn.cursor() as cur:
        B, R = _items(cur, "Barbora"), _items(cur, "Rimi")
    rows = []
    for b in B:
        fb = matching.features(b["raw_name"], b["raw_brand"], b["raw_package_size"])
        for r in R:
            fr = matching.features(r["raw_name"], r["raw_brand"], r["raw_package_size"])
            if matching.block_key(fb) != matching.block_key(fr):
                continue
            if fb["brand"] and fr["brand"] and fb["brand"] != fr["brand"]:
                continue
            # the system's answer is left out on purpose, so it cannot bias the person labelling
            rows.append({"barbora_id": b["id"], "rimi_id": r["id"], "barbora_name": b["raw_name"],
                         "rimi_name": r["raw_name"], "same": ""})
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["same"]); w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} pairs written to {path}. Fill the 'same' column with y or n.")


def score(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    rows = [r for r in rows if r["same"].strip().lower() in ("y", "n")]
    if not rows:
        sys.exit("No labelled rows: write y or n in the 'same' column.")
    # use the database as it is now, so decisions made in "Check matches" count
    conn = db.connect()
    with conn.cursor() as cur:
        cur.execute("SELECT id, product_id FROM shop_items")
        pid = {x["id"]: x["product_id"] for x in cur.fetchall()}
    tp = fp = fn = tn = 0
    for r in rows:
        truth = r["same"].strip().lower() == "y"
        said = pid.get(int(r["barbora_id"])) is not None and pid.get(int(r["barbora_id"])) == pid.get(int(r["rimi_id"]))
        tp += truth and said; fp += (not truth) and said; fn += truth and not said; tn += (not truth) and not said
    p = tp / (tp + fp) if tp + fp else 0.0
    rcl = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * rcl / (p + rcl) if p + rcl else 0.0
    print(f"labelled pairs: {len(rows)}  (true matches: {tp + fn})")
    print(f"TP {tp}  FP {fp}  FN {fn}  TN {tn}")
    print(f"precision {p:.2f}  recall {rcl:.2f}  F1 {f1:.2f}")
    if fp or fn:
        print("\nMistakes:")
        for r in rows:
            truth = r["same"].strip().lower() == "y"
            said = pid.get(int(r["barbora_id"])) is not None and pid.get(int(r["barbora_id"])) == pid.get(int(r["rimi_id"]))
            if truth != said:
                print(f"  {'missed' if truth else 'wrong link'}: {r['barbora_name']}  <->  {r['rimi_name']}")


def blocking():
    conn = db.connect()
    with conn.cursor() as cur:
        B, R = _items(cur, "Barbora"), _items(cur, "Rimi")
    fb = [matching.features(b["raw_name"], b["raw_brand"], b["raw_package_size"]) for b in B]
    fr = [matching.features(r["raw_name"], r["raw_brand"], r["raw_package_size"]) for r in R]
    t = time.perf_counter()
    full = sum(1 for a in fb for b in fr if matching.compare(a, b)[0] != "x")
    t_full = time.perf_counter() - t
    t = time.perf_counter()
    groups = {}
    for b in fr:
        groups.setdefault(matching.block_key(b), []).append(b)
    blocked = 0
    for a in fb:
        for b in groups.get(matching.block_key(a), []):
            matching.compare(a, b); blocked += 1
    t_block = time.perf_counter() - t
    print(f"Barbora {len(B)} x Rimi {len(R)} = {full} pairs without blocking ({t_full * 1000:.1f} ms)")
    print(f"with blocking on type + size: {blocked} pairs ({t_block * 1000:.1f} ms)")
    print(f"reduction: {100 * (1 - blocked / full):.1f}% fewer comparisons" if full else "no data")


def latency(base="http://127.0.0.1:8000", n=200, parallel=20):
    import httpx
    c = httpx.Client(base_url=base, timeout=30)
    ids = [p["id"] for p in c.get("/products").json()][:10]
    def one(i):
        t = time.perf_counter()
        r = c.get("/products") if i % 2 else c.post("/basket", json={"product_ids": ids})
        r.raise_for_status()
        return time.perf_counter() - t
    with cf.ThreadPoolExecutor(parallel) as ex:
        ts = sorted(ex.map(one, range(n)))
    print(f"{n} requests (/products and /basket), {parallel} at a time")
    print(f"median {statistics.median(ts) * 1000:.0f} ms   95th percentile {ts[int(n * 0.95) - 1] * 1000:.0f} ms   max {ts[-1] * 1000:.0f} ms")
    print("NFR-02 (95% under 1 s):", "met" if ts[int(n * 0.95) - 1] < 1 else "NOT met")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "export" and len(sys.argv) == 3: export(sys.argv[2])
    elif cmd == "score" and len(sys.argv) == 3: score(sys.argv[2])
    elif cmd == "blocking": blocking()
    elif cmd == "latency": latency()
    else: sys.exit(__doc__)
