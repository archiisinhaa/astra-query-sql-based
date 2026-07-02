from __future__ import annotations

import unittest

from app.ai_engine import ask, execute_sql, sql_doctor
from app.analytics import anomalies, overview
from app.database import initialize_database, schema_summary


class AstraQueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        initialize_database(force=True)

    def test_schema_has_core_tables(self):
        schema = schema_summary()
        tables = {item["table"] for item in schema["tables"]}
        self.assertIn("orders", tables)
        self.assertIn("order_items", tables)
        self.assertIn("support_tickets", tables)

    def test_overview_has_revenue(self):
        data = overview()
        self.assertGreater(data["cards"]["revenue"], 0)
        self.assertGreater(len(data["monthly_revenue"]), 3)

    def test_ai_revenue_question_returns_rows(self):
        answer = ask("show revenue by month")
        self.assertTrue(answer["ok"])
        self.assertGreater(len(answer["rows"]), 3)
        self.assertIn("revenue", answer["columns"])

    def test_rejects_write_sql(self):
        bad = execute_sql("DROP TABLE orders")
        self.assertFalse(bad["ok"])
        doc = sql_doctor("SELECT * FROM orders")
        self.assertTrue(doc["safe"])
        self.assertTrue(doc["suggestions"])

    def test_anomalies_shape(self):
        data = anomalies()
        self.assertIn("daily_revenue_anomalies", data)
        self.assertIn("churn_risk", data)


if __name__ == "__main__":
    unittest.main()
