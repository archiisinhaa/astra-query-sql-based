from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

from .sample_data import build_seed_payload

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "astraquery.db"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS regions (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    tier TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    segment TEXT NOT NULL,
    region_id INTEGER NOT NULL REFERENCES regions(id),
    signup_date TEXT NOT NULL,
    loyalty_score INTEGER NOT NULL CHECK(loyalty_score BETWEEN 0 AND 100)
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    unit_cost REAL NOT NULL,
    list_price REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_date TEXT NOT NULL,
    channel TEXT NOT NULL,
    status TEXT NOT NULL,
    discount_rate REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS support_tickets (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    created_at TEXT NOT NULL,
    category TEXT NOT NULL,
    sentiment TEXT NOT NULL,
    severity INTEGER NOT NULL,
    resolved_hours REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS campaigns (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    channel TEXT NOT NULL,
    start_date TEXT NOT NULL,
    spend REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS campaign_attribution (
    id INTEGER PRIMARY KEY,
    campaign_id INTEGER NOT NULL REFERENCES campaigns(id),
    order_id INTEGER NOT NULL REFERENCES orders(id),
    attributed_revenue REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS inventory_events (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    event_date TEXT NOT NULL,
    event_type TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    note TEXT
);

CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_items_order ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_items_product ON order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_tickets_customer ON support_tickets(customer_id);
CREATE INDEX IF NOT EXISTS idx_inventory_product ON inventory_events(product_id);
"""

INSERT_SQL = {
    "regions": "INSERT INTO regions VALUES (?, ?, ?)",
    "products": "INSERT INTO products VALUES (?, ?, ?, ?, ?)",
    "customers": "INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?)",
    "orders": "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)",
    "order_items": "INSERT INTO order_items VALUES (?, ?, ?, ?, ?)",
    "support_tickets": "INSERT INTO support_tickets VALUES (?, ?, ?, ?, ?, ?, ?)",
    "campaigns": "INSERT INTO campaigns VALUES (?, ?, ?, ?, ?)",
    "campaign_attribution": "INSERT INTO campaign_attribution VALUES (?, ?, ?, ?)",
    "inventory_events": "INSERT INTO inventory_events VALUES (?, ?, ?, ?, ?, ?)",
}

TABLES = [
    "campaign_attribution",
    "inventory_events",
    "support_tickets",
    "order_items",
    "orders",
    "campaigns",
    "products",
    "customers",
    "regions",
]


def connect(readonly: bool = False) -> sqlite3.Connection:
    DATA_DIR.mkdir(exist_ok=True)
    if readonly:
        uri = f"file:{DB_PATH}?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
    else:
        conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database(force: bool = False) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    if force and DB_PATH.exists():
        DB_PATH.unlink()
    with connect() as conn:
        conn.executescript(SCHEMA_SQL)
        row = conn.execute("SELECT COUNT(*) AS c FROM orders").fetchone()
        if row and row["c"] > 0 and not force:
            return
        for table in TABLES:
            conn.execute(f"DELETE FROM {table}")
        payload = build_seed_payload()
        for table, rows in payload.items():
            conn.executemany(INSERT_SQL[table], rows)
        conn.commit()


def rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def schema_summary() -> dict[str, Any]:
    with connect(readonly=True) as conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        result = []
        for row in tables:
            name = row["name"]
            cols = conn.execute(f"PRAGMA table_info({name})").fetchall()
            count = conn.execute(f"SELECT COUNT(*) AS c FROM {name}").fetchone()["c"]
            result.append({
                "table": name,
                "rows": count,
                "columns": [{"name": c["name"], "type": c["type"]} for c in cols],
            })
        return {"database": os.fspath(DB_PATH), "tables": result}
