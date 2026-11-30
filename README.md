# Grocery price comparison (Barbora vs Rimi)

Term paper project, Informatics Systems, Vytautas Magnus University, 2026.
Author: Alisa Biliavska. Supervisor: Monika Briedienė.

An information system that collects prices of plant-based drinks from two Lithuanian online
shops, recognises the same product in both shops and shows where a shopping list costs less.

## Structure

| Folder | What it is |
| --- | --- |
| `backend/` | Python: scrapers (Barbora, Rimi), PostgreSQL schema, product matching, FastAPI REST API, tests |
| `web/` | React + Vite mobile web client |

The database is PostgreSQL (Postgres.app on macOS). Its structure is in `backend/schema.sql`;
the data itself is not stored in the repository, it is collected by the scrapers.

## Run

1. Start PostgreSQL (Postgres.app).
2. Backend:

        cd backend
        python3 -m venv .venv && source .venv/bin/activate
        pip install -r requirements.txt
        ./start.sh --refresh

3. Client, in a second terminal:

        cd web
        npm install
        npm run dev

   Open http://localhost:5173

## Tests

    cd backend && source .venv/bin/activate
    TEST_ADMIN_URL=postgresql://localhost/postgres python3 -m pytest -q tests
