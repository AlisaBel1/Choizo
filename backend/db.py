"""Database access: connection, schema, saving scraper results."""
import os
from datetime import datetime, timezone

import psycopg2
import psycopg2.extras

SHOP_URLS = {"Barbora": "https://barbora.lt", "Rimi": "https://www.rimi.lt"}
HERE = os.path.dirname(os.path.abspath(__file__))


def connect(url: str = None):
    url = url or os.environ.get("DATABASE_URL", "postgresql://localhost/grocery")
    return psycopg2.connect(url, cursor_factory=psycopg2.extras.RealDictCursor)


def init_schema(conn):
    with conn.cursor() as cur:
        cur.execute(open(os.path.join(HERE, "schema.sql"), encoding="utf-8").read())
    conn.commit()


def get_or_create_category(cur, name):
    cur.execute("INSERT INTO categories(name) VALUES (%s) ON CONFLICT (name) DO NOTHING", (name,))
    cur.execute("SELECT id FROM categories WHERE name=%s", (name,))
    return cur.fetchone()["id"]


def save_record(cur, rec: dict) -> int:
    """Upsert shop + shop_item, then append one price observation. Returns shop_item id."""
    shop = rec["shop"]
    cur.execute("INSERT INTO shops(name, website_url) VALUES (%s,%s) ON CONFLICT (name) DO NOTHING",
                (shop, SHOP_URLS.get(shop, "")))
    cur.execute("SELECT id FROM shops WHERE name=%s", (shop,))
    shop_id = cur.fetchone()["id"]
    cur.execute("""
        INSERT INTO shop_items(shop_id, external_id, raw_name, raw_brand, raw_package_size, source_url, image_url)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (shop_id, external_id) DO UPDATE
           SET raw_name=EXCLUDED.raw_name, raw_brand=EXCLUDED.raw_brand,
               raw_package_size=EXCLUDED.raw_package_size, source_url=EXCLUDED.source_url,
               image_url=COALESCE(EXCLUDED.image_url, shop_items.image_url),
               last_seen_at=now()
        RETURNING id""",
        (shop_id, str(rec["external_id"]), rec["raw_name"], rec.get("raw_brand"),
         rec.get("raw_package_size"), rec.get("source_url") or "", rec.get("image_url")))
    item_id = cur.fetchone()["id"]
    if rec.get("price") is not None:
        cur.execute("""
            INSERT INTO prices(shop_item_id, amount, promo_amount, loyalty_card_required,
                               unit_price, unit_price_unit, currency, scraped_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (item_id, rec["price"], rec.get("promo_price"), rec.get("promotion_needs_loyalty_card"),
             rec.get("unit_price"), rec.get("unit_price_unit"), rec.get("currency", "EUR"),
             rec.get("scraped_at") or datetime.now(timezone.utc).isoformat()))
    return item_id


def save_records(conn, records):
    with conn.cursor() as cur:
        ids = [save_record(cur, r) for r in records]
    conn.commit()
    return ids
