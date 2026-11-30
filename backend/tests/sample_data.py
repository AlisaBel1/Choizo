"""Barbora rows are REAL scraper output (17 Nov 2026). Rimi row 1 is real; the other Rimi rows
are SYNTHETIC counterparts made up to exercise the matcher until more Rimi data is scraped."""
def rec(shop, ext, name, brand, size, price, promo=None, loyalty=None, unit=None, url=None):
    return {"shop": shop, "external_id": ext, "raw_name": name, "raw_brand": brand,
            "raw_package_size": size, "price": price, "promo_price": promo,
            "promotion_needs_loyalty_card": loyalty, "unit_price": unit or price, "unit_price_unit": "l",
            "currency": "EUR", "source_url": url or f"https://example/{ext}",
            "scraped_at": "2026-11-17T21:04:22+00:00", "image_url": None}

BARBORA = [
    rec("Barbora", "1422687", "Avižų ir sojų gėrimas ALPRO BARISTA, cinamono skonio, 1 l", "ALPRO", "1 l", 3.69),
    rec("Barbora", "1123471", "Migdolinis gėrimas be cukrų ALPRO, 1 l", "ALPRO", "1 l", 3.29),
    rec("Barbora", "1220329", "Avižų gėrimas ALPRO BARISTA, 1 l", "ALPRO", "1 l", 3.69),
    rec("Barbora", "948932", "Avižų gėrimas ALPRO, 1 l", "ALPRO", "1 l", 3.09),
    rec("Barbora", "1310653", "Avižų gėrimas be cukraus ZERO, 1 l", "VALSOIA", "1 l", 2.69),
]
RIMI = [
    rec("Rimi", "962515", "Migdolų gėrimas ALPRO Barista, 1 l", None, "1 l", 3.89),            # real
    rec("Rimi", "S1", "Avižų gėrimas ALPRO, 1 l", None, "1 l", 3.19, promo=2.89, loyalty=True),  # synthetic
    rec("Rimi", "S2", "Avižų gėrimas ALPRO Barista, 1 l", None, "1 l", 3.59),                    # synthetic
    rec("Rimi", "S3", "Avižų gėrimas VALSOIA ZERO, 1 l", None, "1 l", 2.79),                     # synthetic
    rec("Rimi", "S4", "Sojų gėrimas ALPRO, 1 l", None, "1 l", 2.49),                             # synthetic
]
