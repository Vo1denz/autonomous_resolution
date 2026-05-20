from __future__ import annotations

import sqlite3
import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app import app


DB_PATH = PROJECT_ROOT / "data" / "autonomous_resolution.db"


class ProjectSmokeTests(unittest.TestCase):
    def test_seed_database_has_50_tickets(self) -> None:
        with sqlite3.connect(DB_PATH) as connection:
            count = connection.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        self.assertEqual(count, 50)

    def test_health_endpoint(self) -> None:
        client = app.test_client()
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])

    def test_kpi_endpoint(self) -> None:
        client = app.test_client()
        response = client.get("/get_kpis")
        payload = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payload["data"]["total_tickets"], 50)


if __name__ == "__main__":
    unittest.main()
