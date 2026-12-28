"""
log_event.py
Records one bot run in bot_execution_logs. Power Automate Desktop calls it
with "Run PowerShell" or "Run DOS command" (see README).
Usage: python log_event.py <project> <subflow> <status> [message]
"""
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

DB = Path(r"C:\RPA_Enterprise_Suite\Database\rpa_master.db")


def log_run(project: str, subflow: str, status: str, message: str | None = None, db_path: Path = DB) -> None:
    if not db_path.exists():
        sys.exit(f"Database not found: {db_path}")
    with closing(sqlite3.connect(db_path)) as con, con:
        con.execute(
            "INSERT INTO bot_execution_logs (project_name, subflow_name, status, error_message, timestamp) "
            "VALUES (?, ?, ?, ?, ?)",
            (project, subflow, status, message, datetime.now().isoformat(timespec="seconds")),
        )


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit("Usage: python log_event.py <project> <subflow> <status> [message]")
    log_run(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    print("[OK] Run logged")