#!/usr/bin/env bash
# One command to run the backend on your Mac:  ./start.sh
# 1) checks PostgreSQL  2) creates the database  3) collects prices if the DB is empty  4) starts the API
set -e
cd "$(dirname "$0")"
DB=grocery
export DATABASE_URL="${DATABASE_URL:-postgresql://localhost/$DB}"

# Postgres.app keeps its command-line tools here; use them even if they are not on PATH yet
PGAPP="/Applications/Postgres.app/Contents/Versions/latest/bin"
[ -d "$PGAPP" ] && export PATH="$PGAPP:$PATH"
if ! command -v pg_isready >/dev/null; then
  echo "PostgreSQL command-line tools not found. Install Postgres.app (postgresapp.com) or: brew install postgresql@16"
  exit 1
fi

if ! pg_isready -q -h localhost; then
  echo "PostgreSQL is not running. Start it (Postgres.app, or: brew services start postgresql@16) and run ./start.sh again."
  exit 1
fi
psql -h localhost -lqt | cut -d '|' -f1 | grep -qw "$DB" || { echo "Creating database $DB"; createdb -h localhost "$DB"; }

COUNT=$(psql "$DATABASE_URL" -tAc "SELECT count(*) FROM products" 2>/dev/null || echo 0)
if [ "${COUNT:-0}" = "0" ] || [ "$1" = "--refresh" ]; then
  echo "Finding all products in the category..."
  python3 category_crawl.py barbora > slugs.new && [ -s slugs.new ] && mv slugs.new slugs.txt || rm -f slugs.new
  python3 category_crawl.py rimi > rimi_urls.new && [ -s rimi_urls.new ] && mv rimi_urls.new rimi_urls.txt || rm -f rimi_urls.new
  echo "Barbora: $(wc -l < slugs.txt) products, Rimi: $(wc -l < rimi_urls.txt) products"
  echo "Collecting prices from Barbora and Rimi..."
  python3 run_pipeline.py --barbora slugs.txt --rimi rimi_urls.txt
fi

echo "API on http://127.0.0.1:8000  (docs: /docs, check: /health)"
exec uvicorn api:app --port 8000
