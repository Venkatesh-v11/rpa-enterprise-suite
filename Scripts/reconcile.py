"""reconcile.py - Project #6 Ledger Reconciliation."""
from __future__ import annotations
import sqlite3, sys
from datetime import datetime
from pathlib import Path
import pandas as pd
from fpdf import FPDF
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rpa_common import get_config, resolve

def reconcile():
    cfg = get_config()
    bank = pd.read_csv(resolve(cfg["paths"]["bank_csv"]))
    ledger = pd.read_excel(resolve(cfg["paths"]["ledger_xlsx"]), sheet_name="ledger")
    tol = cfg["business_rules"]["amount_tolerance"]

    merged = bank.merge(
        ledger, on="transaction_id", how="outer",
        suffixes=("_bank", "_ledger"), indicator=True,
    )

    def classify(row):
        if row["_merge"] == "left_only":
            return "BANK_ONLY"
        if row["_merge"] == "right_only":
            return "LEDGER_ONLY"
        ab, al = row["amount_bank"], row["amount_ledger"]
        if pd.isna(ab) or pd.isna(al):
            return "AMOUNT_MISMATCH"
        return "MATCHED" if abs(ab - al) <= tol else "AMOUNT_MISMATCH"

    merged["classification"] = merged.apply(classify, axis=1)
    matched     = merged[merged["classification"] == "MATCHED"]
    mismatches  = merged[merged["classification"] == "AMOUNT_MISMATCH"]
    bank_only   = merged[merged["classification"] == "BANK_ONLY"]
    ledger_only = merged[merged["classification"] == "LEDGER_ONLY"]

    out = resolve(cfg["paths"]["reconciliation_output"])
    out.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        merged.to_excel(xw, index=False, sheet_name="all_transactions")
        matched.to_excel(xw, index=False, sheet_name="matched")
        mismatches.to_excel(xw, index=False, sheet_name="amount_mismatches")
        bank_only.to_excel(xw, index=False, sheet_name="bank_only")
        ledger_only.to_excel(xw, index=False, sheet_name="ledger_only")

    # ---- PDF audit summary (fpdf2) ----
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Ledger Reconciliation Audit Summary", align="C"); pdf.ln(12)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"); pdf.ln(8)
    pdf.cell(0, 8, f"Bank rows: {len(bank)}    Ledger rows: {len(ledger)}"); pdf.ln(10)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Summary"); pdf.ln(8)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Matched: {len(matched)}"); pdf.ln(8)
    pdf.cell(0, 8, f"Amount mismatches: {len(mismatches)}"); pdf.ln(8)
    pdf.cell(0, 8, f"Bank-only (missing in ledger): {len(bank_only)}"); pdf.ln(8)
    pdf.cell(0, 8, f"Ledger-only (missing in bank): {len(ledger_only)}"); pdf.ln(10)

    if len(mismatches):
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Amount Mismatches"); pdf.ln(8)
        pdf.set_font("Helvetica", "", 10)
        for _, r in mismatches.iterrows():
            ab, al = r["amount_bank"], r["amount_ledger"]
            pdf.cell(0, 6, f"  {r['transaction_id']}: bank={ab:.2f} ledger={al:.2f} diff={al-ab:.2f}")
            pdf.ln(6)

    pdf_path = resolve(cfg["paths"]["audit_pdf"])
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(pdf_path))

    db = resolve(cfg["database"]["path"])
    with sqlite3.connect(db) as con:
        con.execute(
            "INSERT INTO bot_execution_logs (project_name, subflow_name, status, error_message) VALUES (?,?,?,?)",
            ("P06_LedgerReconciliation", "Process", "SUCCESS",
             f"matched={len(matched)} mismatches={len(mismatches)} bank_only={len(bank_only)} ledger_only={len(ledger_only)}"),
        )
        con.commit()

    print(f"[OK] Report: {out}")
    print(f"[OK] PDF:    {pdf_path}")
    print(f"[OK] matched={len(matched)} mismatches={len(mismatches)} bank_only={len(bank_only)} ledger_only={len(ledger_only)}")

if __name__ == "__main__":
    reconcile()
