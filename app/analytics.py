from __future__ import annotations

import math
from typing import Any

from .database import connect, rows_to_dicts


def fetch_all(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    with connect(readonly=True) as conn:
        return rows_to_dicts(conn.execute(sql, params).fetchall())


def overview() -> dict[str, Any]:
    revenue = fetch_all(
        """
        SELECT
            ROUND(SUM(CASE WHEN o.status='paid' THEN oi.quantity * oi.unit_price ELSE 0 END), 2) AS revenue,
            COUNT(DISTINCT CASE WHEN o.status='paid' THEN o.id END) AS paid_orders,
            ROUND(AVG(CASE WHEN o.status='paid' THEN oi.quantity * oi.unit_price END), 2) AS avg_item_value,
            COUNT(DISTINCT c.id) AS customers
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.id
        JOIN customers c ON c.id = o.customer_id
        """
    )[0]
    tickets = fetch_all(
        """
        SELECT
            COUNT(*) AS total_tickets,
            SUM(CASE WHEN sentiment='negative' THEN 1 ELSE 0 END) AS negative_tickets,
            ROUND(AVG(resolved_hours), 1) AS avg_resolution_hours
        FROM support_tickets
        """
    )[0]
    recent = fetch_all(
        """
        SELECT strftime('%Y-%m', order_date) AS month,
               ROUND(SUM(CASE WHEN status='paid' THEN oi.quantity * oi.unit_price ELSE 0 END), 2) AS revenue,
               COUNT(DISTINCT CASE WHEN status='paid' THEN o.id END) AS orders
        FROM orders o JOIN order_items oi ON oi.order_id = o.id
        GROUP BY month
        ORDER BY month DESC
        LIMIT 12
        """
    )
    segment = fetch_all(
        """
        SELECT c.segment,
               ROUND(SUM(CASE WHEN o.status='paid' THEN oi.quantity * oi.unit_price ELSE 0 END), 2) AS revenue
        FROM customers c
        JOIN orders o ON o.customer_id = c.id
        JOIN order_items oi ON oi.order_id = o.id
        GROUP BY c.segment
        ORDER BY revenue DESC
        """
    )
    return {
        "cards": revenue | tickets,
        "monthly_revenue": list(reversed(recent)),
        "segment_revenue": segment,
        "generated_by": "AstraQuery local SQLite intelligence engine",
    }


def top_products(limit: int = 8) -> list[dict[str, Any]]:
    return fetch_all(
        """
        SELECT p.name, p.category,
               SUM(oi.quantity) AS units,
               ROUND(SUM(CASE WHEN o.status='paid' THEN oi.quantity * oi.unit_price ELSE 0 END), 2) AS revenue,
               ROUND(SUM(CASE WHEN o.status='paid' THEN oi.quantity * (oi.unit_price - p.unit_cost) ELSE 0 END), 2) AS gross_margin
        FROM products p
        JOIN order_items oi ON oi.product_id = p.id
        JOIN orders o ON o.id = oi.order_id
        GROUP BY p.id
        ORDER BY revenue DESC
        LIMIT ?
        """,
        (limit,),
    )


def anomalies() -> dict[str, Any]:
    daily = fetch_all(
        """
        SELECT o.order_date AS day,
               ROUND(SUM(CASE WHEN o.status='paid' THEN oi.quantity * oi.unit_price ELSE 0 END), 2) AS revenue,
               COUNT(DISTINCT o.id) AS orders,
               ROUND(100.0 * SUM(CASE WHEN o.status='refunded' THEN 1 ELSE 0 END) / COUNT(*), 2) AS refund_rate
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.id
        GROUP BY o.order_date
        ORDER BY o.order_date
        """
    )
    values = [row["revenue"] or 0 for row in daily]
    mean = sum(values) / max(len(values), 1)
    variance = sum((v - mean) ** 2 for v in values) / max(len(values), 1)
    std = math.sqrt(variance) or 1.0
    revenue_anomalies = []
    for row in daily:
        z = ((row["revenue"] or 0) - mean) / std
        if abs(z) >= 2.15 or (row["refund_rate"] or 0) >= 18:
            direction = "spike" if z > 0 else "drop"
            revenue_anomalies.append({
                **row,
                "z_score": round(z, 2),
                "label": f"Revenue {direction}" if abs(z) >= 2.15 else "Refund pressure",
            })
    churn = fetch_all(
        """
        SELECT c.name, c.segment, r.name AS region,
               c.loyalty_score,
               COUNT(t.id) AS tickets,
               SUM(CASE WHEN t.sentiment='negative' THEN 1 ELSE 0 END) AS negative_tickets,
               ROUND(SUM(CASE WHEN o.status='paid' THEN oi.quantity * oi.unit_price ELSE 0 END), 2) AS lifetime_value,
               ROUND((100 - c.loyalty_score) * 0.45 + SUM(CASE WHEN t.sentiment='negative' THEN 1 ELSE 0 END) * 9 + COUNT(t.id) * 2, 1) AS risk_score
        FROM customers c
        JOIN regions r ON r.id = c.region_id
        LEFT JOIN support_tickets t ON t.customer_id = c.id
        LEFT JOIN orders o ON o.customer_id = c.id
        LEFT JOIN order_items oi ON oi.order_id = o.id
        GROUP BY c.id
        HAVING risk_score > 36 AND lifetime_value > 1800
        ORDER BY risk_score DESC, lifetime_value DESC
        LIMIT 8
        """
    )
    inventory = fetch_all(
        """
        SELECT p.name, p.category,
               SUM(e.quantity) AS estimated_stock,
               SUM(CASE WHEN e.event_type='sale' THEN -e.quantity ELSE 0 END) AS units_sold,
               ROUND(1.0 * SUM(CASE WHEN e.event_type='sale' THEN -e.quantity ELSE 0 END) / 18, 1) AS avg_monthly_units
        FROM products p
        JOIN inventory_events e ON e.product_id = p.id
        GROUP BY p.id
        HAVING estimated_stock < avg_monthly_units * 1.35
        ORDER BY estimated_stock ASC
        LIMIT 8
        """
    )
    return {
        "daily_revenue_anomalies": revenue_anomalies[-12:],
        "churn_risk": churn,
        "inventory_pressure": inventory,
        "method": "z-score scan + SQL aggregation + rule-based local AI ranking",
    }


def samples() -> list[dict[str, str]]:
    return [
        {
            "title": "Monthly revenue trend",
            "sql": """SELECT strftime('%Y-%m', o.order_date) AS month,\n       ROUND(SUM(CASE WHEN o.status='paid' THEN oi.quantity * oi.unit_price ELSE 0 END), 2) AS revenue\nFROM orders o\nJOIN order_items oi ON oi.order_id = o.id\nGROUP BY month\nORDER BY month;""",
        },
        {
            "title": "Top products by margin",
            "sql": """SELECT p.name, p.category,\n       ROUND(SUM(oi.quantity * (oi.unit_price - p.unit_cost)), 2) AS gross_margin\nFROM products p\nJOIN order_items oi ON oi.product_id = p.id\nJOIN orders o ON o.id = oi.order_id\nWHERE o.status='paid'\nGROUP BY p.id\nORDER BY gross_margin DESC\nLIMIT 10;""",
        },
        {
            "title": "High-risk customers",
            "sql": """SELECT c.name, c.segment, c.loyalty_score,\n       COUNT(t.id) AS tickets,\n       SUM(CASE WHEN t.sentiment='negative' THEN 1 ELSE 0 END) AS negative_tickets\nFROM customers c\nLEFT JOIN support_tickets t ON t.customer_id = c.id\nGROUP BY c.id\nHAVING negative_tickets >= 2 OR loyalty_score < 35\nORDER BY negative_tickets DESC, loyalty_score ASC\nLIMIT 12;""",
        },
    ]
