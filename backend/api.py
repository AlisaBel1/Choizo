"""REST API for the client (web or iOS). Reads only cached data from PostgreSQL;
it never scrapes (requirement NFR-01)."""
from typing import List, Optional

import logging

import psycopg2
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import db, matching

log = logging.getLogger("api")
app = FastAPI(title="Grocery Price Comparison API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
def ensure_schema():
    """Create the tables if they do not exist yet, so a fresh database does not answer 500."""
    try:
        conn = db.connect(); db.init_schema(conn); conn.close()
    except psycopg2.Error as e:
        log.error("Database not ready: %s", e)


@app.exception_handler(psycopg2.Error)
def db_error(_: Request, e: psycopg2.Error):
    # A readable answer instead of a bare 500: the client shows this text.
    msg = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
    return JSONResponse(status_code=503, content={"detail": f"Database problem: {msg}",
                                                   "hint": "Check that PostgreSQL runs and DATABASE_URL is right, then run run_pipeline.py."})


def get_conn():
    conn = db.connect()
    try:
        yield conn
    finally:
        conn.close()


LATEST_OFFERS = """
SELECT p.id AS product_id, p.name, p.brand, p.package_quantity, p.package_unit,
       s.name AS shop, si.source_url, si.image_url, pr.amount, pr.promo_amount, pr.loyalty_card_required,
       pr.unit_price, pr.unit_price_unit, pr.currency, pr.scraped_at
FROM products p
JOIN shop_items si ON si.product_id = p.id
JOIN shops s ON s.id = si.shop_id
JOIN LATERAL (SELECT * FROM prices x WHERE x.shop_item_id = si.id
              ORDER BY x.scraped_at DESC, x.id DESC LIMIT 1) pr ON TRUE
{where}
ORDER BY p.name, s.name
"""


def _offer(r):
    best = r["promo_amount"] if r["promo_amount"] is not None else r["amount"]
    return {"shop": r["shop"], "url": r["source_url"], "price": float(r["amount"]),
            "promo_price": float(r["promo_amount"]) if r["promo_amount"] is not None else None,
            "loyalty_card_required": r["loyalty_card_required"], "best_price": float(best),
            "unit_price": float(r["unit_price"]) if r["unit_price"] is not None else None,
            "unit": r["unit_price_unit"], "currency": r["currency"],
            "last_updated": r["scraped_at"].isoformat()}


def _group(rows):
    out = {}
    for r in rows:
        p = out.setdefault(r["product_id"], {
            "id": r["product_id"], "name": r["name"], "brand": r["brand"],
            "package": f"{float(r['package_quantity']):g} {r['package_unit']}" if r["package_quantity"] else None,
            "image": None, "offers": []})
        p["image"] = p["image"] or r["image_url"]
        p["offers"].append(_offer(r))
    for p in out.values():
        p["cheapest_shop"] = min(p["offers"], key=lambda o: o["best_price"])["shop"]
        p["offers_count"] = len(p["offers"])
    return list(out.values())


@app.get("/health")
def health():
    try:
        conn = db.connect()
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) AS n FROM products"); n = cur.fetchone()["n"]
            cur.execute("SELECT max(scraped_at) AS t FROM prices"); t = cur.fetchone()["t"]
            cur.execute("SELECT count(*) AS n FROM shop_items WHERE image_url IS NOT NULL"); imgs = cur.fetchone()["n"]
            cur.execute("SELECT s.name, count(*) AS n FROM shop_items si JOIN shops s ON s.id = si.shop_id GROUP BY s.name"); per_shop = {r["name"]: r["n"] for r in cur.fetchall()}
        conn.close()
        return {"status": "ok", "database": "ok", "products": n, "items_per_shop": per_shop,
                "items_with_photo": imgs, "last_update": t.isoformat() if t else None}
    except psycopg2.Error as e:
        return JSONResponse(status_code=503, content={"status": "error", "database": str(e).strip().splitlines()[0]})


@app.get("/products")
def products(q: Optional[str] = Query(None, description="search in name/brand"), conn=Depends(get_conn)):
    where, params = "", ()
    if q:
        where, params = "WHERE p.name ILIKE %s OR p.brand ILIKE %s", (f"%{q}%", f"%{q}%")
    with conn.cursor() as cur:
        cur.execute(LATEST_OFFERS.format(where=where), params)
        return _group(cur.fetchall())


@app.get("/products/{product_id}")
def product(product_id: int, conn=Depends(get_conn)):
    with conn.cursor() as cur:
        cur.execute(LATEST_OFFERS.format(where="WHERE p.id = %s"), (product_id,))
        found = _group(cur.fetchall())
        if not found:
            raise HTTPException(404, "product not found")
        cur.execute("""SELECT s.name AS shop, pr.amount, pr.promo_amount, pr.scraped_at
                       FROM prices pr JOIN shop_items si ON si.id = pr.shop_item_id
                       JOIN shops s ON s.id = si.shop_id
                       WHERE si.product_id = %s ORDER BY pr.scraped_at""", (product_id,))
        found[0]["history"] = [{"shop": h["shop"], "price": float(h["amount"]),
                                "promo_price": float(h["promo_amount"]) if h["promo_amount"] is not None else None,
                                "at": h["scraped_at"].isoformat()} for h in cur.fetchall()]
        return found[0]


class Basket(BaseModel):
    product_ids: List[int]
    # shops whose loyalty card the user has; None = all cards
    cards: Optional[List[str]] = None


def _price(o, cards):
    """Price the user actually pays: promo applies if it needs no card, or the user has that card."""
    if o["promo_price"] is None:
        return o["price"]
    if o["loyalty_card_required"] and cards is not None and o["shop"] not in cards:
        return o["price"]
    return o["promo_price"]


@app.post("/basket")
def basket(b: Basket, conn=Depends(get_conn)):
    """Shopping list totals per shop, plus the cheapest split between shops."""
    if not b.product_ids:
        raise HTTPException(400, "empty list")
    with conn.cursor() as cur:
        cur.execute(LATEST_OFFERS.format(where="WHERE p.id = ANY(%s)"), (b.product_ids,))
        prods = {p["id"]: p for p in _group(cur.fetchall())}
    shops = sorted({o["shop"] for p in prods.values() for o in p["offers"]})
    totals = {}
    for shop in shops:
        reg = paid = 0.0
        missing, items = [], []
        for pid in b.product_ids:
            p = prods.get(pid)
            o = next((x for x in (p["offers"] if p else []) if x["shop"] == shop), None)
            if o is None:
                missing.append(p["name"] if p else f"#{pid}")
                continue
            pay = _price(o, b.cards)
            reg += o["price"]; paid += pay
            items.append({"product_id": pid, "price": pay, "regular_price": o["price"],
                          "card_price": pay != o["price"] and bool(o["loyalty_card_required"])})
        totals[shop] = {"total_regular": round(reg, 2), "total_with_promotions": round(paid, 2),
                        "missing_items": missing, "complete": not missing, "items": items}
    complete = [s for s, t in totals.items() if t["complete"]]
    cheapest = min(complete, key=lambda s: totals[s]["total_with_promotions"]) if complete else None

    # split basket: every item where it is cheapest
    split_items, split_total = [], 0.0
    for pid in b.product_ids:
        p = prods.get(pid)
        if not p:
            continue
        o = min(p["offers"], key=lambda x: _price(x, b.cards))
        split_items.append({"product_id": pid, "shop": o["shop"], "price": _price(o, b.cards)})
        split_total += _price(o, b.cards)
    split = {"total": round(split_total, 2), "shops": sorted({i["shop"] for i in split_items}),
             "items": split_items, "complete": len(split_items) == len(b.product_ids)}
    return {"totals": totals, "cheapest_complete_shop": cheapest, "split": split}


@app.get("/review")
def review(conn=Depends(get_conn)):
    """Uncertain pairs waiting for a person: link, not link, or leave undecided."""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT r.id, r.score, r.reason,
                   si.raw_name AS a_name, sa.name AS a_shop, si.image_url AS a_image,
                   o.raw_name AS b_name, sb.name AS b_shop, o.image_url AS b_image
            FROM match_review r
            JOIN shop_items si ON si.id = r.shop_item_id JOIN shops sa ON sa.id = si.shop_id
            JOIN LATERAL (SELECT * FROM shop_items x WHERE x.product_id = r.product_id ORDER BY x.id LIMIT 1) o ON TRUE
            JOIN shops sb ON sb.id = o.shop_id
            ORDER BY r.score DESC""")
        return [{"id": r["id"], "score": float(r["score"]), "reason": r["reason"],
                 "a": {"name": r["a_name"], "shop": r["a_shop"], "image": r["a_image"]},
                 "b": {"name": r["b_name"], "shop": r["b_shop"], "image": r["b_image"]}} for r in cur.fetchall()]


class Decision(BaseModel):
    decision: str


@app.post("/review/{review_id}")
def review_decide(review_id: int, d: Decision, conn=Depends(get_conn)):
    if d.decision not in ("link", "reject"):
        raise HTTPException(400, "decision must be link or reject")
    if not matching.decide(conn, review_id, d.decision)["ok"]:
        raise HTTPException(404, "pair not found")
    return {"ok": True}
