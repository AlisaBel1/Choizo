"""Evaluation for the term paper (task 5): matching quality, blocking, API speed.

1) Make the labelling page (photos side by side) from the current database:
       python3 evaluate.py label
   It opens labeling.html in the browser. Answer "Same" or "Different" for every pair
   (keys Y / N), then press "Download pairs.csv" and put the file into this folder.
   (python3 evaluate.py export pairs.csv  makes the same sheet as a plain CSV.)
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
    cur.execute("""SELECT si.id, si.raw_name, si.raw_brand, si.raw_package_size, si.product_id, si.image_hash,
                          si.image_url, si.source_url,
                          (SELECT p.amount FROM prices p WHERE p.shop_item_id = si.id ORDER BY p.scraped_at DESC LIMIT 1) AS price
                   FROM shop_items si JOIN shops s ON s.id = si.shop_id WHERE s.name = %s ORDER BY si.id""", (shop,))
    return cur.fetchall()


def candidate_pairs():
    conn = db.connect()
    with conn.cursor() as cur:
        B, R = _items(cur, "Barbora"), _items(cur, "Rimi")
    out = []
    for b in B:
        fb = matching.features(b["raw_name"], b["raw_brand"], b["raw_package_size"])
        for r in R:
            fr = matching.features(r["raw_name"], r["raw_brand"], r["raw_package_size"])
            if matching.block_key(fb) != matching.block_key(fr):
                continue
            if fb["brand"] and fr["brand"] and fb["brand"] != fr["brand"]:
                continue
            out.append((b, r))
    return out


def label(path="labeling.html"):
    import html, json, os, webbrowser
    pairs = [{"barbora_id": b["id"], "rimi_id": r["id"],
              "b": {"name": b["raw_name"], "img": b["image_url"], "url": b["source_url"], "price": float(b["price"] or 0)},
              "r": {"name": r["raw_name"], "img": r["image_url"], "url": r["source_url"], "price": float(r["price"] or 0)}}
             for b, r in candidate_pairs()]
    page = LABEL_PAGE.replace("__PAIRS__", json.dumps(pairs, ensure_ascii=False).replace("</", "<\\/"))
    open(path, "w", encoding="utf-8").write(page)
    print(f"{len(pairs)} pairs. Opening {os.path.abspath(path)}")
    webbrowser.open("file://" + os.path.abspath(path))


LABEL_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Label product pairs</title>
<style>
:root{--bg:#f5f5f0;--card:#fff;--ink:#111511;--muted:#6a716b;--line:#e3e4dd;--green:#047857;--red:#b91c1c}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 -apple-system,BlinkMacSystemFont,sans-serif}
main{max-width:860px;margin:0 auto;padding:24px 16px 120px}h1{font-size:26px;margin:0 0 6px}
.muted{color:var(--muted)}.pair{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;margin:14px 0}
.pair.current{outline:2px solid var(--ink)}.sides{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.side img{width:100%;height:220px;object-fit:contain;background:#fff;border:1px solid var(--line);border-radius:10px}
.shop{font-weight:700;margin-top:8px}.name{margin:2px 0 4px}.side a{color:var(--green);font-size:14px}
.btns{display:flex;gap:10px;margin-top:14px}.btns button{flex:1;min-height:46px;border-radius:10px;font:inherit;font-weight:700;cursor:pointer;
border:1px solid var(--line);background:#fff}.btns .y[aria-pressed=true]{background:var(--green);color:#fff;border-color:var(--green)}
.btns .n[aria-pressed=true]{background:var(--red);color:#fff;border-color:var(--red)}button:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.bar{position:fixed;left:0;right:0;bottom:0;background:var(--card);border-top:1px solid var(--line);padding:12px 16px;display:flex;gap:12px;align-items:center;justify-content:center}
.bar button{min-height:46px;padding:0 20px;border:0;border-radius:10px;background:var(--ink);color:#fff;font:inherit;font-weight:700;cursor:pointer}
.bar button:disabled{opacity:.4;cursor:not-allowed}
</style></head><body><main>
<h1>Same product or not?</h1>
<p class="muted">Look at both photos and names. Open the shop page if unsure. Keys: Y = same, N = different. Answers are kept in this browser until you download them.</p>
<div id="list"></div></main>
<div class="bar"><span id="progress"></span><button id="dl" disabled>Download pairs.csv</button></div>
<script>
const PAIRS = __PAIRS__;
const KEY = "labels-v1";
let labels = {}; try { labels = JSON.parse(localStorage.getItem(KEY) || "{}") } catch (e) {}
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;"}[c]));
const id = (p) => p.barbora_id + "-" + p.rimi_id;
function side(s, shop) {
  return `<div class="side">${s.img ? `<img src="${esc(s.img)}" alt="" referrerpolicy="no-referrer" loading="lazy">` : `<div class="muted">no photo</div>`}
  <div class="shop">${shop} ${s.price ? "€" + s.price.toFixed(2) : ""}</div><div class="name">${esc(s.name)}</div>
  ${s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">Open in ${shop}</a>` : ""}</div>`;
}
function render() {
  document.getElementById("list").innerHTML = PAIRS.map((p, i) => `<section class="pair" data-i="${i}">
    <div class="muted">Pair ${i + 1} of ${PAIRS.length}</div>
    <div class="sides">${side(p.b, "Barbora")}${side(p.r, "Rimi")}</div>
    <div class="btns"><button class="y" aria-pressed="${labels[id(p)] === "y"}" data-v="y">Same (Y)</button>
    <button class="n" aria-pressed="${labels[id(p)] === "n"}" data-v="n">Different (N)</button></div></section>`).join("");
  const done = PAIRS.filter((p) => labels[id(p)]).length;
  document.getElementById("progress").textContent = `${done} of ${PAIRS.length} answered`;
  document.getElementById("dl").disabled = done === 0;
}
let current = 0;
function answer(i, v) {
  labels[id(PAIRS[i])] = v; try { localStorage.setItem(KEY, JSON.stringify(labels)) } catch (e) {}
  render(); current = Math.min(i + 1, PAIRS.length - 1);
  const next = document.querySelector(`.pair[data-i="${current}"]`); next.classList.add("current");
  next.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}
document.addEventListener("click", (e) => { const b = e.target.closest(".btns button"); if (b) answer(+b.closest(".pair").dataset.i, b.dataset.v) });
document.addEventListener("keydown", (e) => { if (e.key === "y" || e.key === "Y") answer(current, "y"); if (e.key === "n" || e.key === "N") answer(current, "n") });
document.getElementById("dl").onclick = () => {
  const q = (s) => '"' + String(s).replace(/"/g, '""') + '"';
  const rows = ["barbora_id,rimi_id,barbora_name,rimi_name,same"].concat(PAIRS.map((p) =>
    [p.barbora_id, p.rimi_id, q(p.b.name), q(p.r.name), labels[id(p)] || ""].join(",")));
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([rows.join("\\n")], { type: "text/csv" })); a.download = "pairs.csv"; a.click();
};
render(); document.querySelector('.pair[data-i="0"]')?.classList.add("current");
</script></body></html>"""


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
    elif cmd == "label": label()
    elif cmd == "blocking": blocking()
    elif cmd == "latency": latency()
    else: sys.exit(__doc__)
