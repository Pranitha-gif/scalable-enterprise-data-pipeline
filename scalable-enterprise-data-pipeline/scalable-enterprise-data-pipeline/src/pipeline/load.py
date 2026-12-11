import json
import sqlite3
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS fact_orders (
    order_id      TEXT PRIMARY KEY,
    customer_id   TEXT NOT NULL,
    email         TEXT,
    country       TEXT NOT NULL,
    product       TEXT NOT NULL,
    quantity      INTEGER NOT NULL,
    unit_price    REAL NOT NULL,
    total_amount  REAL NOT NULL,
    order_date    TEXT NOT NULL,
    source_file   TEXT,
    loaded_at     TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS quarantine (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    source_file TEXT,
    raw_record  TEXT,
    reason      TEXT,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS processed_files (
    file_key     TEXT PRIMARY KEY,
    rows_good    INTEGER,
    rows_bad     INTEGER,
    processed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at  TEXT,
    finished_at TEXT,
    files       INTEGER,
    rows_good   INTEGER,
    rows_bad    INTEGER,
    status      TEXT
);
CREATE TABLE IF NOT EXISTS gold_daily_sales (
    order_date    TEXT,
    country       TEXT,
    orders        INTEGER,
    units         INTEGER,
    revenue       REAL,
    PRIMARY KEY (order_date, country)
);
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Warehouse:
    def __init__(self, db_path):
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def is_processed(self, file_key):
        cur = self.conn.execute("SELECT 1 FROM processed_files WHERE file_key=?", (file_key,))
        return cur.fetchone() is not None

    def upsert_orders(self, records, source_file, batch_size=2000):
        """Idempotent batch upsert: re-running the same data never duplicates rows."""
        sql = """
        INSERT INTO fact_orders (order_id, customer_id, email, country, product,
            quantity, unit_price, total_amount, order_date, source_file, loaded_at)
        VALUES (:order_id, :customer_id, :email, :country, :product,
            :quantity, :unit_price, :total_amount, :order_date, :source_file, :loaded_at)
        ON CONFLICT(order_id) DO UPDATE SET
            customer_id=excluded.customer_id, email=excluded.email,
            country=excluded.country, product=excluded.product,
            quantity=excluded.quantity, unit_price=excluded.unit_price,
            total_amount=excluded.total_amount, order_date=excluded.order_date,
            source_file=excluded.source_file, loaded_at=excluded.loaded_at
        """
        ts = now()
        for i in range(0, len(records), batch_size):
            batch = [dict(r, source_file=source_file, loaded_at=ts) for r in records[i:i + batch_size]]
            self.conn.executemany(sql, batch)
        self.conn.commit()

    def quarantine(self, bad_rows, source_file):
        ts = now()
        self.conn.executemany(
            "INSERT INTO quarantine (source_file, raw_record, reason, created_at) VALUES (?,?,?,?)",
            [(source_file, json.dumps(raw), reason, ts) for raw, reason in bad_rows],
        )
        self.conn.commit()

    def mark_processed(self, file_key, good, bad):
        self.conn.execute(
            "INSERT OR REPLACE INTO processed_files VALUES (?,?,?,?)", (file_key, good, bad, now())
        )
        self.conn.commit()

    def build_gold(self):
        """Rebuild the aggregated Gold layer from the fact table."""
        self.conn.execute("DELETE FROM gold_daily_sales")
        self.conn.execute(
            """INSERT INTO gold_daily_sales
               SELECT order_date, country, COUNT(*), SUM(quantity), ROUND(SUM(total_amount), 2)
               FROM fact_orders GROUP BY order_date, country"""
        )
        self.conn.commit()

    def log_run(self, started, files, good, bad, status):
        self.conn.execute(
            "INSERT INTO pipeline_runs (started_at, finished_at, files, rows_good, rows_bad, status) "
            "VALUES (?,?,?,?,?,?)",
            (started, now(), files, good, bad, status),
        )
        self.conn.commit()

    def close(self):
        self.conn.close()
