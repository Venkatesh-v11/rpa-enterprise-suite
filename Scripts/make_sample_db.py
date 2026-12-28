"""
make_sample_db.py
Creates Database/rpa_master.db with fake rows so the dashboard can run.
Refuses to overwrite an existing database.
Run: python Scripts/make_sample_db.py
"""
import sqlite3
import sys
from pathlib import Path

DB = Path(__file__).resolve().parents[1] / "Database" / "rpa_master.db"

SQL = """
CREATE TABLE bot_execution_logs (log_id INTEGER PRIMARY KEY, project_name TEXT,
    subflow_name TEXT, status TEXT, error_message TEXT, timestamp TEXT);
CREATE TABLE price_targets (product_name TEXT, last_known_price REAL, heal_count INTEGER);
CREATE TABLE shipments (tracking_id TEXT, status TEXT);
CREATE TABLE qa_test_results (run_id INTEGER PRIMARY KEY, test_case_id TEXT, result TEXT);
INSERT INTO bot_execution_logs (project_name, subflow_name, status, error_message, timestamp) VALUES
    ('P_Invoice', 'Main', 'SUCCESS', NULL, '2026-12-28T09:00:00'),
    ('P_Invoice', 'Main', 'SUCCESS', NULL, '2026-12-28T10:00:00'),
    ('P_Invoice', 'Validate', 'BUSINESS_EXCEPTION', 'Missing invoice number', '2026-12-28T10:30:00'),
    ('P_Onboarding', 'CreateAccount', 'SUCCESS', NULL, '2026-12-28T11:00:00'),
    ('P_Onboarding', 'SendEmail', 'SYSTEM_ERROR', 'SMTP timeout', '2026-12-28T11:15:00');
INSERT INTO price_targets VALUES ('Widget A', 9.99, 2), ('Widget B', 14.50, 0);
INSERT INTO shipments VALUES ('TRK001', 'IN_TRANSIT'), ('TRK002', 'DELAY_ALERT_SENT');
INSERT INTO qa_test_results (test_case_id, result) VALUES
    ('TC01', 'PASS'), ('TC02', 'PASS'), ('TC03', 'FAIL');
"""


def main() -> None:
    if DB.exists():
        sys.exit(f"Refusing to overwrite existing database: {DB}")
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.executescript(SQL)
    con.commit()
    con.close()
    print(f"[OK] Sample database created: {DB}")


if __name__ == "__main__":
    main()