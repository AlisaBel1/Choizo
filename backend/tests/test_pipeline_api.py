from fastapi.testclient import TestClient

import db, matching
from sample_data import BARBORA, RIMI


def build(conn):
    db.save_records(conn, BARBORA + RIMI)
    return matching.assign_products(conn, "Plant-based drinks")


def test_pipeline_links_across_shops(conn):
    stats = build(conn)
    cur = conn.cursor()
    cur.execute("SELECT count(*) AS n FROM shop_items"); assert cur.fetchone()["n"] == 10
    cur.execute("SELECT count(*) AS n FROM products"); n_products = cur.fetchone()["n"]
    # 10 items; pairs that must merge: Avižų ALPRO, Avižų ALPRO Barista, VALSOIA ZERO  -> 7 products
    assert n_products == 7, stats
    cur.execute("""SELECT p.name, count(DISTINCT si.shop_id) AS shops FROM products p
                   JOIN shop_items si ON si.product_id=p.id GROUP BY p.id, p.name""")
    shops = {r["name"]: r["shops"] for r in cur.fetchall()}
    assert shops["Avižų gėrimas ALPRO, 1 l"] == 2
    assert shops["Avižų gėrimas ALPRO BARISTA, 1 l"] == 2
    assert shops["Migdolinis gėrimas be cukrų ALPRO, 1 l"] == 1      # not merged with Rimi Barista almond
    assert shops["Migdolų gėrimas ALPRO Barista, 1 l"] == 1


def test_rerun_keeps_history_and_does_not_duplicate_items(conn):
    build(conn)
    db.save_records(conn, BARBORA)           # a second night
    matching.assign_products(conn, "Plant-based drinks")
    cur = conn.cursor()
    cur.execute("SELECT count(*) AS n FROM shop_items"); assert cur.fetchone()["n"] == 10
    cur.execute("SELECT count(*) AS n FROM prices"); assert cur.fetchone()["n"] == 15   # old observations kept (FR-04)


def test_api_compare_and_basket(conn):
    build(conn)
    import api
    c = TestClient(api.app)
    h = c.get("/health").json(); assert h["status"] == "ok" and h["products"] == 7
    prods = c.get("/products", params={"q": "ALPRO"}).json()
    oat = next(p for p in prods if p["name"] == "Avižų gėrimas ALPRO, 1 l")
    assert oat["offers_count"] == 2
    rimi = next(o for o in oat["offers"] if o["shop"] == "Rimi")
    assert rimi["price"] == 3.19 and rimi["promo_price"] == 2.89 and rimi["loyalty_card_required"] is True
    assert oat["cheapest_shop"] == "Rimi"                       # 2.89 with promo beats Barbora 3.09
    d = c.get(f"/products/{oat['id']}").json()
    assert len(d["history"]) == 2
    assert c.get("/products/99999").status_code == 404
    bz = next(p for p in prods if p["name"] == "Avižų gėrimas ALPRO BARISTA, 1 l")
    r = c.post("/basket", json={"product_ids": [oat["id"], bz["id"]]}).json()
    assert r["totals"]["Barbora"]["total_regular"] == round(3.09 + 3.69, 2)
    assert r["totals"]["Rimi"]["total_with_promotions"] == round(2.89 + 3.59, 2)
    assert r["cheapest_complete_shop"] == "Rimi"
    # a product sold in one shop only -> that shop's basket is flagged incomplete
    soy = next(p for p in c.get("/products", params={"q": "Sojų"}).json() if p["name"] == "Sojų gėrimas ALPRO, 1 l")
    r2 = c.post("/basket", json={"product_ids": [oat["id"], soy["id"]]}).json()
    assert r2["totals"]["Barbora"]["complete"] is False and r2["cheapest_complete_shop"] == "Rimi"


def test_bad_database_gives_readable_503(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody@/no_such_db?host=/tmp&port=5433")
    import api
    c = TestClient(api.app, raise_server_exceptions=False)
    r = c.get("/products")
    assert r.status_code == 503 and "Database problem" in r.json()["detail"]
    assert c.get("/health").status_code == 503


def test_cards_per_shop_and_split(conn):
    build(conn)
    import api
    c = TestClient(api.app)
    prods = c.get("/products", params={"q": "ALPRO"}).json()
    oat = next(p for p in prods if p["name"] == "Avižų gėrimas ALPRO, 1 l")
    soy = next(p for p in c.get("/products", params={"q": "Sojų"}).json() if p["name"] == "Sojų gėrimas ALPRO, 1 l")
    # Rimi oat costs 2.89 only with the Rimi card
    with_card = c.post("/basket", json={"product_ids": [oat["id"]], "cards": ["Rimi"]}).json()
    no_card = c.post("/basket", json={"product_ids": [oat["id"]], "cards": []}).json()
    assert with_card["totals"]["Rimi"]["total_with_promotions"] == 2.89
    assert no_card["totals"]["Rimi"]["total_with_promotions"] == 3.19
    assert no_card["cheapest_complete_shop"] == "Barbora"
    split = c.post("/basket", json={"product_ids": [oat["id"], soy["id"]], "cards": ["Rimi"]}).json()["split"]
    assert split["total"] == round(2.89 + 2.49, 2) and split["shops"] == ["Rimi"]


def test_review_link_and_reject_survive_rematch(conn):
    db.save_records(conn, BARBORA + RIMI)
    from sample_data import rec
    # an uncertain pair: Rimi item with an extra product-line word
    db.save_records(conn, [rec("Rimi", "S9", "Migdolinis gėrimas be cukrų ALPRO Protein, 1 l", None, "1 l", 3.10)])
    matching.assign_products(conn, "Plant-based drinks")
    import api
    c = TestClient(api.app)
    pending = c.get("/review").json()
    pair = next(r for r in pending if "Protein" in r["a"]["name"] or "Protein" in r["b"]["name"])
    assert c.post(f"/review/{pair['id']}", json={"decision": "link"}).json() == {"ok": True}
    almond = next(p for p in c.get("/products", params={"q": "Migdolinis"}).json())
    assert almond["offers_count"] == 2
    matching.rematch_all(conn, "Plant-based drinks")           # the person's decision is kept
    almond = next(p for p in c.get("/products", params={"q": "Migdolinis"}).json())
    assert almond["offers_count"] == 2
    assert c.post("/review/99999", json={"decision": "link"}).status_code == 404
