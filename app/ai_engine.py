from __future__ import annotations

import re
from typing import Any

from .analytics import anomalies, fetch_all, overview, samples, top_products
from .database import schema_summary

DANGEROUS = re.compile(r"\b(insert|update|delete|drop|alter|create|replace|truncate|attach|detach|pragma|vacuum|reindex)\b", re.I)


def safe_select_sql(sql: str) -> tuple[bool, str]:
    cleaned = sql.strip()
    if not cleaned:
        return False, "SQL is empty."
    no_comments = re.sub(r"--.*?$|/\*.*?\*/", "", cleaned, flags=re.S | re.M).strip()
    if DANGEROUS.search(no_comments):
        return False, "Only read-only SELECT/WITH queries are allowed in this local lab."
    statement = no_comments.rstrip(";").strip()
    if ";" in statement:
        return False, "Run one SELECT statement at a time."
    if not re.match(r"^(select|with)\b", statement, flags=re.I):
        return False, "Query must start with SELECT or WITH."
    return True, statement


def execute_sql(sql: str, limit: int = 120) -> dict[str, Any]:
    ok, message = safe_select_sql(sql)
    if not ok:
        return {"ok": False, "error": message, "rows": [], "columns": []}
    try:
        wrapped = f"SELECT * FROM ({message}) LIMIT {int(limit)}"
        rows = fetch_all(wrapped)
        columns = list(rows[0].keys()) if rows else []
        return {"ok": True, "sql": message, "rows": rows, "columns": columns, "row_count": len(rows)}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "rows": [], "columns": []}


def _narrate_rows(intent: str, rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "I ran the query safely, but it returned no rows. Try a wider date range or a less strict filter."
    first = rows[0]
    if intent == "monthly_revenue":
        best = max(rows, key=lambda r: r.get("revenue") or 0)
        return f"Revenue is grouped by month. The strongest month is {best.get('month')} with ₹{best.get('revenue'):,}. Use this to compare seasonality and campaign timing."
    if intent == "top_products":
        return f"The highest-ranked product is {first.get('name')} in {first.get('category')}, with ₹{first.get('revenue'):,} revenue. The next step is checking margin, not only sales volume."
    if intent == "churn_risk":
        return f"The risk list prioritizes high-value customers with weak loyalty or negative support history. Start with {first.get('name')} because the risk score is {first.get('risk_score')}."
    if intent == "campaign_roi":
        return f"Campaign ROI is estimated from attributed revenue divided by spend. {first.get('name')} is currently the best performer in this dataset."
    if intent == "inventory":
        return f"Inventory pressure is sorted by estimated stock versus monthly demand. {first.get('name')} is the first item to review."
    return "I matched your question to a safe SQL pattern and generated a short explanation from the returned rows."


def ask(question: str) -> dict[str, Any]:
    q = (question or "").lower().strip()
    if not q:
        q = "show overall business health"

    if "schema" in q or "tables" in q:
        return {
            "type": "schema",
            "title": "Database map",
            "answer": "This is the local SQLite schema. The AI agent uses it to choose safe joins and explain the data model.",
            "schema": schema_summary(),
            "suggestions": ["revenue by month", "top products", "customers with churn risk"],
        }

    if ("revenue" in q or "sales" in q) and ("month" in q or "trend" in q or "time" in q):
        sql = """
        SELECT strftime('%Y-%m', o.order_date) AS month,
               ROUND(SUM(CASE WHEN o.status='paid' THEN oi.quantity * oi.unit_price ELSE 0 END), 2) AS revenue,
               COUNT(DISTINCT CASE WHEN o.status='paid' THEN o.id END) AS paid_orders
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.id
        GROUP BY month
        ORDER BY month;
        """
        res = execute_sql(sql)
        return {"type": "sql_answer", "intent": "monthly_revenue", "title": "Monthly revenue trend", "answer": _narrate_rows("monthly_revenue", res["rows"]), **res}

    if "product" in q or "sku" in q or "best seller" in q:
        rows = top_products(10)
        return {
            "type": "direct_answer",
            "intent": "top_products",
            "title": "Top product intelligence",
            "answer": _narrate_rows("top_products", rows),
            "rows": rows,
            "columns": list(rows[0].keys()) if rows else [],
            "sql": "Generated from the top_products() analytics query in app/analytics.py",
            "ok": True,
        }

    if "churn" in q or "risk" in q or "customer" in q and "bad" in q:
        sql = """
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
        LIMIT 10;
        """
        res = execute_sql(sql)
        return {"type": "sql_answer", "intent": "churn_risk", "title": "Customer risk ranking", "answer": _narrate_rows("churn_risk", res["rows"]), **res}

    if "campaign" in q or "roi" in q or "marketing" in q:
        sql = """
        SELECT ca.name, ca.channel,
               ca.spend,
               ROUND(SUM(a.attributed_revenue), 2) AS attributed_revenue,
               ROUND((SUM(a.attributed_revenue) - ca.spend) / ca.spend, 2) AS roi_ratio
        FROM campaigns ca
        LEFT JOIN campaign_attribution a ON a.campaign_id = ca.id
        GROUP BY ca.id
        ORDER BY roi_ratio DESC;
        """
        res = execute_sql(sql)
        return {"type": "sql_answer", "intent": "campaign_roi", "title": "Campaign ROI map", "answer": _narrate_rows("campaign_roi", res["rows"]), **res}

    if "inventory" in q or "stock" in q or "restock" in q:
        sql = """
        SELECT p.name, p.category,
               SUM(e.quantity) AS estimated_stock,
               SUM(CASE WHEN e.event_type='sale' THEN -e.quantity ELSE 0 END) AS units_sold,
               ROUND(1.0 * SUM(CASE WHEN e.event_type='sale' THEN -e.quantity ELSE 0 END) / 18, 1) AS avg_monthly_units
        FROM products p
        JOIN inventory_events e ON e.product_id = p.id
        GROUP BY p.id
        ORDER BY estimated_stock ASC
        LIMIT 10;
        """
        res = execute_sql(sql)
        return {"type": "sql_answer", "intent": "inventory", "title": "Inventory pressure scan", "answer": _narrate_rows("inventory", res["rows"]), **res}

    if "anomaly" in q or "unusual" in q or "problem" in q:
        data = anomalies()
        rows = data["daily_revenue_anomalies"]
        answer = "I scanned daily revenue using z-scores and refund pressure. The latest anomalies are listed with a label so you can investigate dates quickly."
        return {"type": "anomaly_answer", "intent": "anomaly_scan", "title": "Revenue anomaly scan", "answer": answer, "rows": rows, "columns": list(rows[0].keys()) if rows else [], "ok": True}

    data = overview()
    return {
        "type": "overview_answer",
        "intent": "business_health",
        "title": "Business health brief",
        "answer": "I built a local executive brief from SQL aggregates: revenue, orders, support pressure, segment mix and recent monthly trend. Ask a sharper question to generate targeted SQL.",
        "overview": data,
        "samples": samples(),
        "ok": True,
        "suggestions": ["Show revenue by month", "Find churn risk customers", "Which products have the best margin?", "Show campaign ROI", "Find inventory pressure"],
    }


def sql_doctor(sql: str) -> dict[str, Any]:
    ok, message = safe_select_sql(sql)
    suggestions = []
    low = sql.lower()
    if "select *" in low:
        suggestions.append("Avoid SELECT * in portfolio queries. Pick only columns you need.")
    if " join " in low and " on " not in low:
        suggestions.append("A JOIN without ON can create accidental row multiplication.")
    if "group by" in low and "order by" not in low:
        suggestions.append("Add ORDER BY to make aggregated results easier to read.")
    if "limit" not in low:
        suggestions.append("Add LIMIT while exploring, then remove it when building final reports.")
    if not suggestions:
        suggestions.append("This query looks clean for a local read-only dashboard.")
    return {"safe": ok, "message": message if not ok else "Read-only query accepted.", "suggestions": suggestions}
