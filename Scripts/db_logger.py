"""db_logger.py - CLI telemetry writer for PAD On Block Error."""
from __future__ import annotations
import argparse, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rpa_common import get_config, resolve

VALID = {"SUCCESS", "BUSINESS_EXCEPTION", "SYSTEM_EXCEPTION"}

def log(project, subflow, status, error="", screenshot=""):
    if status not in VALID: raise ValueError(f"status must be one of {VALID}")
    db = resolve(get_config()["database"]["path"])
    with sqlite3.connect(db) as con:
        con.execute(
            "INSERT INTO bot_execution_logs (project_name, subflow_name, status, error_message, screenshot_path) VALUES (?,?,?,?,?)",
            (project, subflow, status, error or None, screenshot or None))
        con.commit()

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--subflow", default="Main")
    ap.add_argument("--status", required=True, choices=sorted(VALID))
    ap.add_argument("--error", default="")
    ap.add_argument("--screenshot", default="")
    a = ap.parse_args()
    log(a.project, a.subflow, a.status, a.error, a.screenshot)
    print(f"logged: {a.project}/{a.subflow}/{a.status}")
