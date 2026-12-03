import os
import pytest

import db, run_pipeline
from rimi_scraper import parse_product
from sample_data import BARBORA, RIMI, rec

PAGE = os.path.join(os.path.dirname(__file__), "fixtures", "rimi_discount_product.html")


@pytest.mark.skipif(not os.path.exists(PAGE), reason="saved Rimi page not present")
def test_rimi_discount_from_saved_page():
    r = parse_product(open(PAGE, encoding="utf-8").read(), "u")
    assert (r["price"], r["promo_price"], r["is_promotion"]) == (2.89, 2.29, True)
    assert r["promotion_needs_loyalty_card"] is False and r["promotion_valid_to"] == "2026-12-07"


def test_rimi_without_discount():
    html = '<h1 id="product_name">X, 1 l</h1><div class="price-wrapper"><div class="price"><span>3</span><sup>89</sup></div></div>'
    r = parse_product(html, "u")
    assert (r["price"], r["promo_price"], r["is_promotion"]) == (3.89, None, False)


def test_validation_drops_bad_rows_and_keeps_last_good_shop_data(conn, capsys):
    db.save_records(conn, BARBORA + RIMI)
    bad = [dict(BARBORA[0], price=None), dict(BARBORA[1], raw_name="")]
    # Rimi suddenly returns 1 of 5 products: treated as a broken site, Rimi skipped
    out = run_pipeline.validate(BARBORA[2:] + bad + RIMI[:1], conn)
    assert {r["shop"] for r in out} == {"Barbora"} and len(out) == 3
    assert "keeping the last valid Rimi data" in capsys.readouterr().out
