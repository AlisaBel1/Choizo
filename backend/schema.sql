-- Schema follows the ER diagram; columns marked (+) are additions needed by the pipeline.
CREATE TABLE IF NOT EXISTS shops (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL UNIQUE,
    website_url VARCHAR(255) NOT NULL
);
CREATE TABLE IF NOT EXISTS categories (
    id   SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS products (
    id               SERIAL PRIMARY KEY,
    category_id      INTEGER NOT NULL REFERENCES categories(id),
    name             VARCHAR(255) NOT NULL,
    brand            VARCHAR(150),
    package_quantity NUMERIC(10,3),
    package_unit     VARCHAR(10)
);
CREATE TABLE IF NOT EXISTS shop_items (
    id               SERIAL PRIMARY KEY,
    shop_id          INTEGER NOT NULL REFERENCES shops(id),
    product_id       INTEGER REFERENCES products(id),
    external_id      VARCHAR(64) NOT NULL,                    -- (+) shop's own product code
    raw_name         VARCHAR(500) NOT NULL,
    raw_brand        VARCHAR(255),
    raw_package_size VARCHAR(100),
    source_url       VARCHAR(2048) NOT NULL,
    first_seen_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (shop_id, external_id)
);
CREATE TABLE IF NOT EXISTS prices (
    id                    SERIAL PRIMARY KEY,
    shop_item_id          INTEGER NOT NULL REFERENCES shop_items(id),
    amount                NUMERIC(10,2) NOT NULL,             -- regular price
    promo_amount          NUMERIC(10,2),                      -- (+) discounted price, if any
    loyalty_card_required BOOLEAN,                            -- (+)
    unit_price            NUMERIC(10,2),                      -- (+) price per l / kg
    unit_price_unit       VARCHAR(10),                        -- (+)
    currency              CHAR(3) NOT NULL,
    scraped_at            TIMESTAMPTZ NOT NULL
);
-- (+) uncertain matches wait here for a human decision (link / not link / undecided)
CREATE TABLE IF NOT EXISTS match_review (
    id           SERIAL PRIMARY KEY,
    shop_item_id INTEGER NOT NULL REFERENCES shop_items(id),
    product_id   INTEGER NOT NULL REFERENCES products(id),
    score        NUMERIC(5,1) NOT NULL,
    reason       VARCHAR(255),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (shop_item_id, product_id)
);
ALTER TABLE shop_items ADD COLUMN IF NOT EXISTS image_url VARCHAR(2048);   -- (+) product photo from the shop
ALTER TABLE shop_items ADD COLUMN IF NOT EXISTS image_hash VARCHAR(32);
ALTER TABLE shop_items ALTER COLUMN image_hash TYPE VARCHAR(32);    -- (+) perceptual hash of the photo
-- (+) a person's decision on a pair of shop items; survives re-matching
CREATE TABLE IF NOT EXISTS match_decisions (
    id         SERIAL PRIMARY KEY,
    item_a     INTEGER NOT NULL REFERENCES shop_items(id),
    item_b     INTEGER NOT NULL REFERENCES shop_items(id),
    decision   VARCHAR(10) NOT NULL CHECK (decision IN ('link', 'reject')),
    decided_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (item_a, item_b)
);
CREATE INDEX IF NOT EXISTS idx_prices_item_time ON prices (shop_item_id, scraped_at DESC);
