# AstraQuery AI — Local SQL Intelligence Lab

AstraQuery AI is a professional local-first SQL + AI portfolio project. It behaves like a private data analyst for a realistic commerce database: it generates safe SQL patterns from plain English, runs read-only SQLite queries, detects anomalies, explains trends, and shows polished dashboards without any API keys or paid services.

## What makes it unique

Most SQL projects are only dashboards or query editors. AstraQuery combines both with a local intelligence layer:

- **Natural-language analyst** that maps questions to safe SQL templates.
- **Read-only SQL workbench** with query validation and a SQL Doctor.
- **Anomaly detector** using z-score revenue scans, refund pressure, customer risk, and inventory pressure.
- **Professional visual dashboard** with revenue trends, segment mix, metrics, schema cards, and risk signals.
- **Seeded SQLite database** with orders, products, customers, support tickets, campaigns, inventory events, and attribution.
- **No external frontend libraries** and no cloud AI. Everything runs locally.

## Local AI usage

This project does not call OpenAI, Gemini, Claude, or any paid API. The AI-style layer is local and transparent:

1. It detects intent from natural-language questions.
2. It selects a safe SQL pattern.
3. It executes against SQLite in read-only mode.
4. It explains results using deterministic reasoning.
5. It ranks anomalies and risks using SQL aggregations, z-scores, and business rules.

That makes the project practical for a portfolio because the AI behavior is explainable, reproducible, and offline.

## Features

- Executive dashboard
- Local SQLite database generation
- Business metrics and revenue charts
- Segment revenue visualization
- Natural-language question box
- Safe SQL query runner
- SQL Doctor suggestions
- Revenue anomaly scanner
- Customer churn risk scoring
- Inventory pressure detection
- Campaign ROI queries
- Schema explorer
- Responsive professional UI
- Python standard-library server
- Unit tests included

## Run locally

AstraQuery uses only Python standard library modules.

```bash
python server.py
```

Then open:

```text
http://127.0.0.1:8765
```

Use another port:

```bash
python server.py --port 9000
```

## Run tests

```bash
python -m unittest discover -s tests
```

## Example questions

Try these in the AI Analyst box:

```text
show revenue by month
which products perform best
find churn risk customers
show campaign ROI
show inventory pressure
show unusual anomalies
show database schema
```

## Example SQL

```sql
SELECT strftime('%Y-%m', o.order_date) AS month,
       ROUND(SUM(CASE WHEN o.status='paid' THEN oi.quantity * oi.unit_price ELSE 0 END), 2) AS revenue
FROM orders o
JOIN order_items oi ON oi.order_id = o.id
GROUP BY month
ORDER BY month;
```

## Project structure

```text
astraquery-ai-sql-lab/
├── app/
│   ├── ai_engine.py
│   ├── analytics.py
│   ├── database.py
│   └── sample_data.py
├── data/
│   └── astraquery.db       # created automatically on first run
├── previews/
│   └── preview-home.png
├── tests/
│   └── test_engine.py
├── web/
│   ├── app.js
│   ├── styles.css
│   ├── index.html
│   └── assets/
│       └── logo.svg
├── server.py
└── README.md
```

## Safety design

The app blocks write operations such as `DROP`, `DELETE`, `INSERT`, `UPDATE`, `ALTER`, `CREATE`, `ATTACH`, and `PRAGMA`. The SQL workbench only accepts read-only `SELECT` or `WITH` queries and wraps results with a row limit for safe exploration.

## GitHub description

```text
AstraQuery AI is a local SQL intelligence lab with a seeded SQLite database, natural-language query assistant, SQL workbench, anomaly detection, charts, risk scoring, and offline AI-style explanations. No APIs.
```
