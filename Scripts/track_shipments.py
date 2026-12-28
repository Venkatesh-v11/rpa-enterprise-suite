"""track_shipments.py - Project #11 Logistics Tracker."""
from __future__ import annotations
import sqlite3, sys
from datetime import date
from pathlib import Path
from bs4 import BeautifulSoup
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rpa_common import get_config, resolve

def track():
    cfg = get_config()
    web_path = resolve("MockWeb/tracking_status.html")
    soup = BeautifulSoup(web_path.read_text(encoding="utf-8"), "lxml")

    status_map = {}
    for tr in soup.select("#tracking-table tbody tr"):
        tds = tr.find_all("td")
        if len(tds) >= 3:
            status_map[tds[0].get_text(strip=True)] = tds[2].get_text(strip=True)

    db = resolve(cfg["database"]["path"])
    with sqlite3.connect(db) as con:
        rows = con.execute(
            "SELECT tracking_id, promised_date, estimated_date FROM shipments"
        ).fetchall()
        delay_count = 0
        for tid, promised, estimated in rows:
            page_status = status_map.get(tid, "Unknown")
            promised_d = date.fromisoformat(promised)
            estimated_d = date.fromisoformat(estimated)

            if page_status.lower() == "delivered":
                new_status = "DELIVERED"
            elif estimated_d > promised_d:
                new_status = "DELAY_ALERT_SENT"
                delay_count += 1
            else:
                new_status = "IN_TRANSIT"

            con.execute(
                "UPDATE shipments SET status=? WHERE tracking_id=?",
                (new_status, tid),
            )

        con.execute(
            "INSERT INTO bot_execution_logs (project_name, subflow_name, status, error_message) VALUES (?,?,?,?)",
            ("P11_LogisticsTracker", "Process", "SUCCESS",
             f"tracked={len(rows)} delays_flagged={delay_count}"),
        )
        con.commit()

    print(f"[OK] Tracked {len(rows)} shipments, {delay_count} delays flagged as DELAY_ALERT_SENT")

if __name__ == "__main__":
    track()
