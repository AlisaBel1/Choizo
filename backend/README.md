# Grocery price comparison: backend

Pipeline: scrapers (Barbora, Rimi) -> PostgreSQL -> product matching -> REST API.

## Run on your Mac
    pip install -r requirements.txt
    ./start.sh              # checks PostgreSQL, creates the DB, collects prices if empty, starts the API
    ./start.sh --refresh    # same, but collects fresh prices first

Check it: http://127.0.0.1:8000/health shows the database state, the number of products and the last update.

## Endpoints
    GET  /products?q=alpro      products with offers from each shop, cheapest shop marked
    GET  /products/{id}         one product + price history
    POST /basket                {"product_ids":[1,2]} -> totals per shop (regular / with promotions)

## Tests (need a local PostgreSQL; set TEST_ADMIN_URL if not default)
    TEST_ADMIN_URL=postgresql://localhost/postgres python3 -m pytest -q tests

Notes
- schema.sql = your ER diagram + a few extra columns (marked (+)). Update the ER diagram to match.
- tests/sample_data.py: Barbora rows are real; only the first Rimi row is real, the rest are synthetic.
- Matching thresholds are first guesses; tune them on a manually labelled set.

## Product links by hand (if category_crawl.py finds nothing)
1. Open the category page in Chrome and scroll to the very bottom, so every product is loaded:
   - Barbora: https://barbora.lt/pieno-gaminiai-kiausiniai-ir-majonezas/augaliniai-produktai/augaliniai-gerimai-ir-grietinele
   - Rimi: https://www.rimi.lt/e-parduotuve/lt/produktai/augaliniai-produktai/augaliniai-gerimai/augaliniai-gerimai/c/SH-77-23
2. Open DevTools (Cmd+Option+J) and paste:

       copy([...new Set([...document.querySelectorAll('a[href*="/p/"]')].map(a => a.href.split('?')[0]))].join('\n'))

3. The links are now in the clipboard. Paste them into slugs.txt (Barbora) or rimi_urls.txt (Rimi),
   one per line, and run ./start.sh --refresh
