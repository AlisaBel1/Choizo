import os, sys
import psycopg2, pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ADMIN = os.environ.get("TEST_ADMIN_URL", "postgresql://postgres@/postgres?host=/tmp&port=5433")
TEST_URL = ADMIN.rsplit("/postgres", 1)[0] + "/grocery_test" + ADMIN.rsplit("/postgres", 1)[1]


@pytest.fixture()
def conn(monkeypatch):
    admin = psycopg2.connect(ADMIN); admin.autocommit = True
    cur = admin.cursor()
    cur.execute("DROP DATABASE IF EXISTS grocery_test"); cur.execute("CREATE DATABASE grocery_test")
    monkeypatch.setenv("DATABASE_URL", TEST_URL)
    import db
    c = db.connect(); db.init_schema(c)
    yield c
    c.close()
    cur.execute("DROP DATABASE IF EXISTS grocery_test"); admin.close()
