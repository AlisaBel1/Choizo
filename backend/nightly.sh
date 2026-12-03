#!/usr/bin/env bash
# The nightly job (NFR-01): find all products, collect prices, match. Log in logs/nightly.log.
cd "$(dirname "$0")"
mkdir -p logs
PGAPP="/Applications/Postgres.app/Contents/Versions/latest/bin"
[ -d "$PGAPP" ] && export PATH="$PGAPP:$PATH"
export DATABASE_URL="${DATABASE_URL:-postgresql://localhost/grocery}"
{
  echo "=== $(date '+%Y-%m-%d %H:%M:%S') nightly update ==="
  source .venv/bin/activate
  python3 category_crawl.py barbora > slugs.new && [ -s slugs.new ] && mv slugs.new slugs.txt || rm -f slugs.new
  python3 category_crawl.py rimi > rimi_urls.new && [ -s rimi_urls.new ] && mv rimi_urls.new rimi_urls.txt || rm -f rimi_urls.new
  python3 run_pipeline.py --barbora slugs.txt --rimi rimi_urls.txt
  echo "=== done $(date '+%H:%M:%S') ==="
} >> logs/nightly.log 2>&1
