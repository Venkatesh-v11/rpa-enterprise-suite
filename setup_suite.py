"""
setup_suite.py - Bootstrap for the Enterprise RPA Automation Suite.
Creates folders, SQLite schema, config.json, mock datasets, mock web page.
Idempotent. Use --reset to wipe and rebuild.
"""
from __future__ import annotations
import argparse, datetime as dt, json, random, sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(r"C:\RPA_Enterprise_Suite")

FOLDERS = [
    "Config", "Data/Input", "Data/Output", "Database", "Logs",
    "Screenshots", "MockWeb", "Scripts",
    "Flows/P01_SelfHealingScraper", "Flows/P06_LedgerReconciliation",
    "Flows/P11_LogisticsTracker", "Flows/P16_RegressionTester", "Docs",
]

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS bot_execution_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_name TEXT NOT NULL,
    subflow_name TEXT,
    status TEXT NOT NULL CHECK (status IN ('SUCCESS','BUSINESS_EXCEPTION','SYSTEM_EXCEPTION')),
    error_message TEXT,
    screenshot_path TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS price_targets (
    target_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name TEXT NOT NULL,
    url TEXT NOT NULL,
    primary_css_selector TEXT NOT NULL,
    last_known_price REAL,
    heal_count INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS shipments (
    tracking_id TEXT PRIMARY KEY,
    carrier TEXT,
    customer_email TEXT,
    promised_date DATE,
    estimated_date DATE,
    status TEXT DEFAULT 'IN_TRANSIT' CHECK (status IN ('IN_TRANSIT','DELIVERED','DELAY_ALERT_SENT'))
);
CREATE TABLE IF NOT EXISTS qa_test_results (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_case_id TEXT,
    expected_output TEXT,
    actual_output TEXT,
    result TEXT CHECK (result IN ('PASS','FAIL')),
    executed_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_logs_project_ts ON bot_execution_logs(project_name, timestamp);
CREATE INDEX IF NOT EXISTS idx_qa_case ON qa_test_results(test_case_id);
"""

def build_folders():
    for rel in FOLDERS:
        (ROOT / rel).mkdir(parents=True, exist_ok=True)
    print(f"[OK] Folder tree created under {ROOT}")

def init_database(db_path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    try:
        con.executescript(SCHEMA); con.commit()
    finally:
        con.close()
    print(f"[OK] SQLite schema initialized: {db_path}")

BOOKS = [
    ("A Light in the Attic", "a-light-in-the-attic_1000", 51.77),
    ("Tipping the Velvet", "tipping-the-velvet_999", 53.74),
    ("Soumission", "soumission_998", 50.10),
    ("Sharp Objects", "sharp-objects_997", 47.82),
    ("Sapiens: A Brief History", "sapiens-a-brief-history-of-humankind_996", 54.23),
    ("The Requiem Red", "the-requiem-red_995", 22.65),
]
GOOD_SELECTOR = "div.product_main p.price_color"
BROKEN_SELECTOR = "div.product_main p.pricecolor"

def seed_price_targets(con):
    cur = con.execute("SELECT COUNT(*) FROM price_targets")
    if cur.fetchone()[0]:
        print("[SKIP] price_targets already populated"); return
    rows = []
    for i, (name, slug, price) in enumerate(BOOKS):
        sel = BROKEN_SELECTOR if i == 2 else GOOD_SELECTOR
        rows.append((name, f"https://books.toscrape.com/catalogue/{slug}/index.html", sel, price, 0))
    con.executemany("INSERT INTO price_targets (product_name, url, primary_css_selector, last_known_price, heal_count) VALUES (?,?,?,?,?)", rows)
    con.commit()
    print(f"[OK] price_targets seeded with {len(rows)} rows (1 intentionally broken selector)")

def build_reconciliation_files(in_dir):
    rng = random.Random(42)
    vendors = ["ACME Supplies","Globex Ltd","Initech","Umbrella Co","Soylent Foods","Hooli","Vehement Capital","Wonka Industries"]
    start = dt.date(2025, 1, 1)
    bank = []
    for i in range(50):
        bank.append({"transaction_id": f"TXN{1001+i}", "txn_date": (start+dt.timedelta(days=i)).isoformat(),
                     "description": f"{rng.choice(vendors)} invoice {rng.randint(1000,9999)}",
                     "amount": round(rng.uniform(50,5000), 2)})
    MISMATCH_IDX = {7,21,38}; BANK_ONLY_IDX = {12,44}
    ledger = []
    for i, row in enumerate(bank):
        if i in BANK_ONLY_IDX: continue
        lrow = dict(row)
        if i in MISMATCH_IDX:
            lrow["amount"] = round(lrow["amount"] + rng.choice([-25.50,17.25,100.00]), 2)
        ledger.append(lrow)
    for j in range(2):
        ledger.append({"transaction_id": f"TXN{2001+j}", "txn_date": (start+dt.timedelta(days=60+j)).isoformat(),
                       "description": f"Unrecorded adjustment {j+1}", "amount": round(rng.uniform(100,900), 2)})
    pd.DataFrame(bank).to_csv(in_dir / "bank.csv", index=False)
    with pd.ExcelWriter(in_dir / "ledger.xlsx", engine="openpyxl") as xw:
        pd.DataFrame(ledger).to_excel(xw, index=False, sheet_name="ledger")
    print(f"[OK] Reconciliation data: {len(bank)} bank rows / {len(ledger)} ledger rows")

SHIPMENT_SPEC = [
    ("1Z999AA10123456784","UPS","In Transit",8,4),
    ("1Z999AA10123456785","UPS","In Transit",7,3),
    ("782345678901","FedEx","In Transit",6,5),
    ("782345678902","FedEx","In Transit",5,0),
    ("JD0146000034567891","DHL","In Transit",4,0),
    ("JD0146000034567892","DHL","In Transit",3,0),
    ("9400111899223344556","USPS","In Transit",2,0),
    ("9400111899223344557","USPS","In Transit",1,0),
    ("1Z999AA10123456786","UPS","Delivered",9,-1),
    ("782345678903","FedEx","Delivered",4,1),
]

def seed_shipments(con, web_dir):
    cur = con.execute("SELECT COUNT(*) FROM shipments")
    if cur.fetchone()[0]:
        print("[SKIP] shipments already populated")
    else:
        today = dt.date.today(); rows = []
        for tid, carrier, _status, promised_ago, slip in SHIPMENT_SPEC:
            promised = today - dt.timedelta(days=promised_ago)
            estimated = promised + dt.timedelta(days=slip)
            rows.append((tid, carrier, f"customer_{tid[-4:]}@example.com",
                         promised.isoformat(), estimated.isoformat(), "IN_TRANSIT"))
        con.executemany("INSERT INTO shipments (tracking_id, carrier, customer_email, promised_date, estimated_date, status) VALUES (?,?,?,?,?,?)", rows)
        con.commit()
        print(f"[OK] shipments seeded with {len(rows)} rows (3 past promised_date)")
    table_rows = "\n".join(f"    <tr><td>{tid}</td><td>{carrier}</td><td>{status}</td></tr>"
                           for tid, carrier, status, _a, _s in SHIPMENT_SPEC)
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Mock Carrier Tracking</title></head>
<body><h1>Mock Carrier Tracking Portal</h1>
<table id="tracking-table" border="1" cellpadding="6">
<thead><tr><th>Tracking Number</th><th>Carrier</th><th>Status</th></tr></thead>
<tbody>
{table_rows}
</tbody></table></body></html>"""
    (web_dir / "tracking_status.html").write_text(html, encoding="utf-8")
    print(f"[OK] Mock tracking page written: {web_dir / 'tracking_status.html'}")

QA_CASES = [
    ("TC_001","valid_login","standard_user","secret_sauce","LOGIN_SUCCESS"),
    ("TC_002","valid_checkout","standard_user","secret_sauce","CHECKOUT_COMPLETE"),
    ("TC_003","valid_login","problem_user","secret_sauce","LOGIN_SUCCESS"),
    ("TC_004","valid_login","performance_glitch_user","secret_sauce","LOGIN_SUCCESS"),
    ("TC_005","invalid_credentials","standard_user","wrong_password","LOGIN_ERROR"),
    ("TC_006","locked_out_user","locked_out_user","secret_sauce","LOGIN_ERROR_LOCKED"),
]

def build_qa_workbook(in_dir):
    df = pd.DataFrame(QA_CASES, columns=["test_case_id","scenario","username","password","expected_output"])
    path = in_dir / "qa_test_cases.xlsx"
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        df.to_excel(xw, index=False, sheet_name="test_cases")
    print(f"[OK] QA test workbook written: {path} ({len(df)} cases)")

CONFIG = {
    "project": "Enterprise RPA Automation Suite",
    "root_dir": str(ROOT),
    "database": {"path": "Database/rpa_master.db"},
    "paths": {
        "config": "Config/config.json", "input_dir": "Data/Input", "output_dir": "Data/Output",
        "screenshot_dir": "Screenshots", "log_dir": "Logs",
        "bank_csv": "Data/Input/bank.csv", "ledger_xlsx": "Data/Input/ledger.xlsx",
        "qa_cases_xlsx": "Data/Input/qa_test_cases.xlsx",
        "reconciliation_output": "Data/Output/reconciliation_report.xlsx",
        "audit_pdf": "Data/Output/audit_summary.pdf",
    },
    "urls": {
        "books_home": "https://books.toscrape.com/",
        "mock_tracking_page": "file:///C:/RPA_Enterprise_Suite/MockWeb/tracking_status.html",
        "saucedemo": "https://www.saucedemo.com/",
    },
    "business_rules": {"price_drop_alert_pct": 15.0, "amount_tolerance": 0.01, "delay_alert_enabled": True},
    "email": {"sender": "rpa.bot@example.com", "ops_recipient": "ops@example.com", "delay_recipient": "logistics@example.com"},
    "retry": {"max_attempts": 3, "delay_seconds": [5, 10]},
}

def write_config():
    (ROOT / "Config" / "config.json").write_text(json.dumps(CONFIG, indent=2), encoding="utf-8")
    print(f"[OK] Config written: {ROOT / 'Config' / 'config.json'}")

def write_stubs():
    docs = ROOT / "Docs"
    (docs / "PDD.md").write_text(
        "# Process Design Document (PDD)\n\n## 1. Business Problem\n_TBD_\n\n"
        "## 2. As-Is Manual Steps\n_TBD_\n\n## 3. To-Be Automated Steps\n_TBD_\n\n"
        "## 4. Business Rules\n- Project #1: flag price drop > 15%.\n"
        "- Project #6: flag amount variance > 0.01 and unmatched rows.\n"
        "- Project #11: flag shipments where estimated_date > promised_date.\n"
        "- Project #16: any FAIL marks the regression run red.\n", encoding="utf-8")
    (docs / "SDD.md").write_text(
        "# Solution Design Document (SDD)\n\n## 1. Architecture\n_Insert Draw.io diagram._\n\n"
        "## 2. SQLite Schema\nSee Database/rpa_master.db (4 tables).\n\n"
        "## 3. Subflow Breakdown\nMain -> Init / Process / Exception_Handler / Cleanup.\n\n"
        "## 4. Exception Handling Matrix\n| Exception | Type | Action | Retry |\n|---|---|---|---|\n"
        "| Selector not found | BUSINESS_EXCEPTION | Self-heal from fallback list | No |\n"
        "| Page timeout | SYSTEM_EXCEPTION | Screenshot + log + skip item | 3x, 5-10s |\n"
        "| File locked | SYSTEM_EXCEPTION | Log + abort subflow | 3x, 5s |\n", encoding="utf-8")
    (docs / "CHANGELOG.md").write_text("# Changelog\n\n## [Unreleased]\n- Initial scaffold.\n", encoding="utf-8")
    (ROOT / ".gitignore").write_text("*.db\n*.db-wal\n*.db-shm\nLogs/\nScreenshots/\nData/Output/*\n__pycache__/\n*.pyc\n.env\n", encoding="utf-8")
    print("[OK] Docs stubs + .gitignore written")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--reset", action="store_true")
    args = ap.parse_args()
    if args.reset:
        for p in [ROOT/"Database"/"rpa_master.db", ROOT/"Database"/"rpa_master.db-wal",
                  ROOT/"Database"/"rpa_master.db-shm", ROOT/"Data"/"Input"/"bank.csv",
                  ROOT/"Data"/"Input"/"ledger.xlsx", ROOT/"Data"/"Input"/"qa_test_cases.xlsx"]:
            if p.exists(): p.unlink()
        print("[OK] --reset: prior artifacts removed")
    build_folders()
    db_path = ROOT / "Database" / "rpa_master.db"
    init_database(db_path)
    con = sqlite3.connect(db_path)
    try:
        seed_price_targets(con)
        build_reconciliation_files(ROOT / "Data" / "Input")
        seed_shipments(con, ROOT / "MockWeb")
        build_qa_workbook(ROOT / "Data" / "Input")
    finally:
        con.close()
    write_config(); write_stubs()
    print("\n=== Bootstrap complete ===")
    print(f"Root      : {ROOT}")
    print(f"Database  : {db_path}")

if __name__ == "__main__":
    main()
