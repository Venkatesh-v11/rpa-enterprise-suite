"""self_heal_selector.py - Self-healing CSS selector resolution (Project #1)."""
from __future__ import annotations
import re, sqlite3, sys
from pathlib import Path
import requests
from bs4 import BeautifulSoup
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rpa_common import get_config, resolve, retry_call

FALLBACKS = ["div.product_main p.price_color", "p.price_color",
             "article.product_page .price_color", ".price_color", "div.product_main p"]
PRICE_RE = re.compile(r"(\d+(?:\.\d+)?)")

def parse_price(text):
    m = PRICE_RE.search(text.replace(",", ""))
    return float(m.group(1)) if m else None

def try_selector(html, selector):
    node = BeautifulSoup(html, "lxml").select_one(selector)
    return parse_price(node.get_text(strip=True)) if node else None

def scrape_target(row):
    target_id, name, url, selector, last_price, heal_count = row
    html = retry_call(lambda: requests.get(url, timeout=20).text)
    price = try_selector(html, selector)
    healed = False
    if price is None:
        for fb in FALLBACKS:
            price = try_selector(html, fb)
            if price is not None:
                selector = fb; heal_count += 1; healed = True; break
    if price is None:
        raise LookupError(f"No selector matched for {name} ({url})")
    return {"target_id": target_id, "product_name": name, "price": price,
            "selector": selector, "heal_count": heal_count, "healed": healed}

def run():
    db = resolve(get_config()["database"]["path"])
    with sqlite3.connect(db) as con:
        rows = con.execute("SELECT target_id, product_name, url, primary_css_selector, last_known_price, heal_count FROM price_targets").fetchall()
        for row in rows:
            try:
                r = scrape_target(row)
            except Exception as exc:
                con.execute("INSERT INTO bot_execution_logs (project_name, subflow_name, status, error_message) VALUES (?,?,?,?)",
                            ("P01_SelfHealingScraper", "Process", "BUSINESS_EXCEPTION", str(exc)))
                print(f"[WARN] {row[1]}: {exc}"); continue
            con.execute("UPDATE price_targets SET primary_css_selector=?, last_known_price=?, heal_count=? WHERE target_id=?",
                        (r["selector"], r["price"], r["heal_count"], r["target_id"]))
            tag = "HEALED" if r["healed"] else "OK"
            print(f"[{tag}] {r['product_name']} -> {r['price']} (selector: {r['selector']})")
        con.commit()
    print("[DONE] Self-healing scrape complete.")

if __name__ == "__main__":
    run()
