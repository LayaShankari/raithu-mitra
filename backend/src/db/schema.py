"""
src/db/schema.py
-----------------
SQLite schema for Raithu Mitra.
All tables, indexes, and the DDL string used by setup_db.py / store.py.
"""

DDL = """
-- -----------------------------------------------------------------------
-- Farmers
-- -----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS farmers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    phone       TEXT,
    village     TEXT,
    created_at  TEXT    DEFAULT (DATE('now'))
);

-- -----------------------------------------------------------------------
-- Farms
-- -----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS farms (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id   INTEGER NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    name        TEXT,
    area_acres  REAL,
    location    TEXT
);

-- -----------------------------------------------------------------------
-- Crops  (one per season/farm cycle)
-- -----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS crops (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    farm_id     INTEGER REFERENCES farms(id) ON DELETE SET NULL,
    name        TEXT    NOT NULL,
    season      TEXT,
    sow_date    TEXT,
    harvest_date TEXT
);

-- -----------------------------------------------------------------------
-- Activities  (sowing | irrigation | spraying | harvesting | other)
-- -----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS activities (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    crop_id     INTEGER REFERENCES crops(id) ON DELETE SET NULL,
    record_type TEXT    NOT NULL CHECK(record_type IN ('expense','sowing','irrigation','yield','other')),
    item        TEXT,
    quantity    REAL,
    unit        TEXT,
    activity_date TEXT  NOT NULL DEFAULT (DATE('now')),
    notes       TEXT,
    created_at  TEXT    DEFAULT (DATETIME('now'))
);

-- -----------------------------------------------------------------------
-- Expenses
-- -----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS expenses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    activity_id INTEGER REFERENCES activities(id) ON DELETE CASCADE,
    crop        TEXT,
    item        TEXT,
    amount      REAL    NOT NULL DEFAULT 0,
    expense_date TEXT   NOT NULL DEFAULT (DATE('now')),
    bill_hash   TEXT,       -- SHA-256 of source image/PDF for dedup
    created_at  TEXT    DEFAULT (DATETIME('now'))
);

CREATE INDEX IF NOT EXISTS idx_expenses_crop   ON expenses(crop);
CREATE INDEX IF NOT EXISTS idx_expenses_date   ON expenses(expense_date);
CREATE UNIQUE INDEX IF NOT EXISTS idx_expenses_bill_hash ON expenses(bill_hash)
    WHERE bill_hash IS NOT NULL;

-- -----------------------------------------------------------------------
-- Yield
-- -----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS yields (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    activity_id INTEGER REFERENCES activities(id) ON DELETE CASCADE,
    crop        TEXT    NOT NULL,
    quantity_kg REAL,
    price_per_kg REAL,
    total_income REAL,
    yield_date  TEXT    NOT NULL DEFAULT (DATE('now')),
    created_at  TEXT    DEFAULT (DATETIME('now'))
);

-- -----------------------------------------------------------------------
-- Processing queue  (failed OCR / audio for retry)
-- -----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS processing_queue (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    file_path   TEXT    NOT NULL,
    media_type  TEXT    NOT NULL CHECK(media_type IN ('image','audio','pdf')),
    lang        TEXT    DEFAULT 'te',
    attempts    INTEGER DEFAULT 0,
    last_error  TEXT,
    status      TEXT    NOT NULL DEFAULT 'pending'
                    CHECK(status IN ('pending','processing','done','failed')),
    created_at  TEXT    DEFAULT (DATETIME('now')),
    updated_at  TEXT    DEFAULT (DATETIME('now'))
);
"""
