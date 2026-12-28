import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, r"C:\RPA_Enterprise_Suite\Scripts")
import export_dashboard as dash  # noqa: E402
import log_event  # noqa: E402


def make_db(path: Path) -> None:
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE bot_execution_logs (log_id INTEGER PRIMARY KEY, project_name TEXT,
            subflow_name TEXT, status TEXT, error_message TEXT, timestamp TEXT);
        CREATE TABLE price_targets (product_name TEXT, last_known_price REAL, heal_count INTEGER);
        CREATE TABLE shipments (tracking_id TEXT, status TEXT);
        CREATE TABLE qa_test_results (run_id INTEGER PRIMARY KEY, test_case_id TEXT, result TEXT);
        INSERT INTO bot_execution_logs (project_name, subflow_name, status, error_message, timestamp)
            VALUES ('P_Invoice', 'Main', 'SUCCESS', NULL, '2026-12-28T09:00:00'),
                   ('P_Invoice', 'Main', 'SYSTEM_ERROR', '<script>x</script>', '2026-12-28T09:05:00');
        INSERT INTO price_targets VALUES ('Widget', 9.99, 2);
        INSERT INTO shipments VALUES ('T1', 'DELAY_ALERT_SENT');
        INSERT INTO qa_test_results (test_case_id, result) VALUES ('TC1', 'PASS'), ('TC2', 'FAIL');
    """)
    con.commit()
    con.close()


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "rpa_master.db"
        make_db(self.db)
        self.rules = {"amount_tolerance": 0.01}

    def tearDown(self):
        self.tmp.cleanup()

    def test_query_counts_and_projects(self):
        data = dash.query_data(self.db, self.rules)
        self.assertEqual(data["stats"]["total_logs"], 2)
        self.assertEqual(data["stats"]["success_count"], 1)
        self.assertEqual(data["stats"]["exception_count"], 1)
        self.assertEqual(data["stats"]["qa_total"], 2)
        self.assertEqual(data["stats"]["shipments_delayed"], 1)
        self.assertEqual(data["projects"][0]["project_name"], "P_Invoice")
        self.assertEqual(data["projects"][0]["runs"], 2)

    def test_missing_database_exits_with_message(self):
        missing = Path(self.tmp.name) / "nope.db"
        with self.assertRaises(SystemExit):
            dash.query_data(missing, self.rules)

    def test_json_cannot_close_script_tag(self):
        data = dash.query_data(self.db, self.rules)
        html = dash.render_html(data)
        self.assertNotIn("</script>x", html)
        self.assertIn("<\\/script>", html)

    def test_missing_config_exits(self):
        with self.assertRaises(SystemExit):
            dash.load_business_rules(Path(self.tmp.name) / "config.json")

    def test_log_event_writes_row(self):
        log_event.log_run("P_Test", "Main", "SUCCESS", None, db_path=self.db)
        con = sqlite3.connect(self.db)
        count = con.execute("SELECT COUNT(*) FROM bot_execution_logs WHERE project_name='P_Test'").fetchone()[0]
        con.close()
        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)