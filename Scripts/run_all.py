"""run_all.py - run every bot, dashboard, tests in sequence."""
import subprocess, sys
from pathlib import Path
ROOT = Path(r"C:\RPA_Enterprise_Suite")
SCRIPTS = ROOT / "Scripts"
STEPS = [
    ("P01 Self-Healing Scraper", SCRIPTS / "self_heal_selector.py"),
    ("P06 Ledger Reconciliation", SCRIPTS / "reconcile.py"),
    ("P11 Logistics Tracker", SCRIPTS / "track_shipments.py"),
    ("P16 Regression Tester", SCRIPTS / "run_qa.py"),
    ("Dashboard regeneration", SCRIPTS / "export_dashboard.py"),
    ("Test suite", SCRIPTS / "test_dashboard.py"),
]
def run(name, script):
    if not script.exists(): return name, "SKIP"
    print(f"\n{'='*60}\n  {name}\n{'='*60}")
    cmd = [sys.executable, "-m", "unittest", str(script), "-v"] if script.name.startswith("test_") else [sys.executable, str(script)]
    try:
        r = subprocess.run(cmd, timeout=600)
        return name, "OK" if r.returncode == 0 else f"FAIL(rc={r.returncode})"
    except subprocess.TimeoutExpired:
        return name, "TIMEOUT"
def main():
    results = [run(n, s) for n, s in STEPS]
    print(f"\n{'='*60}\n  SUMMARY\n{'='*60}")
    ok = sum(1 for _, s in results if s == "OK")
    for n, s in results:
        print(f"  [{'OK' if s=='OK' else '--'}] {s:24s} {n}")
    print(f"\n  {ok}/{len(results)} steps passed")
    return 0 if ok == len(results) else 1
if __name__ == "__main__":
    sys.exit(main())
