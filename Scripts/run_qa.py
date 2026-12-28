"""run_qa.py - Project #16 Regression Tester (SauceDemo)."""
from __future__ import annotations
import sqlite3, sys, time
from pathlib import Path
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rpa_common import get_config, resolve


def get_driver():
    last = None
    for name in ("chrome", "edge"):
        try:
            if name == "chrome":
                from selenium.webdriver.chrome.options import Options
            else:
                from selenium.webdriver.edge.options import Options
            opts = Options()
            opts.add_argument("--headless=new")
            opts.add_argument("--no-sandbox")
            opts.add_argument("--disable-dev-shm-usage")
            opts.add_argument("--disable-gpu")
            opts.add_argument("--disable-blink-features=AutomationControlled")
            opts.add_argument("--window-size=1920,1080")
            driver = webdriver.Chrome(options=opts) if name == "chrome" else webdriver.Edge(options=opts)
            driver.set_page_load_timeout(60)
            return driver
        except Exception as e:
            last = e
            print(f"[WARN] {name} launch failed: {e}")
    raise RuntimeError(f"No browser available: {last}")


def wait_react_hydrated(driver, timeout=30):
    """Block until React has attached its handlers to the login button."""
    WebDriverWait(driver, timeout).until(
        lambda d: d.execute_script(
            "var b = document.getElementById('login-button');"
            "if (!b) return false;"
            "return Object.keys(b).some(function(k){ return k.indexOf('__react') === 0; });"
        )
    )


ERROR_SELECTORS = (
    "[data-test='error']",
    "h3[data-test='error']",
    ".error-message-container",
    ".error-message-container h3",
)


def read_error(driver):
    for sel in ERROR_SELECTORS:
        try:
            els = driver.find_elements(By.CSS_SELECTOR, sel)
        except Exception:
            continue
        for el in els:
            try:
                txt = (el.get_attribute("textContent") or "").strip()
            except Exception:
                continue
            if txt:
                return txt
    return ""


def run_case(driver, url, username, password, scenario):
    username = str(username)
    timeout = 90 if username == "performance_glitch_user" else 30

    driver.get(url)
    WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((By.ID, "user-name"))
    )
    # THE FIX: wait for React to hydrate before touching the form.
    wait_react_hydrated(driver, timeout)

    u = driver.find_element(By.ID, "user-name"); u.clear(); u.send_keys(username)
    p = driver.find_element(By.ID, "password"); p.clear(); p.send_keys(str(password))

    btn = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((By.ID, "login-button"))
    )
    # JS click always fires the React handler; native click can be swallowed
    # before hydration and trigger a full-page POST that wipes the error.
    driver.execute_script("arguments[0].click();", btn)

    deadline = time.time() + timeout
    error_text = ""
    found = None
    while time.time() < deadline:
        try:
            if "inventory.html" in driver.current_url:
                found = "inventory"
                break
            txt = read_error(driver)
            if txt:
                found = "error"
                error_text = txt
                break
        except Exception:
            pass
        time.sleep(0.2)

    if found is None:
        return "TIMEOUT"

    if found == "inventory":
        if scenario == "valid_checkout":
            driver.find_element(By.ID, "add-to-cart-sauce-labs-backpack").click()
            driver.find_element(By.CLASS_NAME, "shopping_cart_link").click()
            WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.ID, "checkout"))
            ).click()
            WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.ID, "first-name"))
            ).send_keys("Test")
            driver.find_element(By.ID, "last-name").send_keys("User")
            driver.find_element(By.ID, "postal-code").send_keys("12345")
            driver.find_element(By.ID, "continue").click()
            WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.ID, "finish"))
            ).click()
            try:
                WebDriverWait(driver, timeout).until(
                    lambda d: "checkout-complete.html" in d.current_url
                )
                return "CHECKOUT_COMPLETE"
            except TimeoutException:
                return "CHECKOUT_FAILED"
        return "LOGIN_SUCCESS"

    if "locked out" in error_text.lower():
        return "LOGIN_ERROR_LOCKED"
    if error_text:
        return "LOGIN_ERROR"
    return "UNKNOWN"


def run_qa():
    cfg = get_config()
    url = cfg["urls"]["saucedemo"]
    cases = pd.read_excel(resolve(cfg["paths"]["qa_cases_xlsx"]), sheet_name="test_cases")

    try:
        driver = get_driver()
    except Exception as e:
        db = resolve(cfg["database"]["path"])
        with sqlite3.connect(db) as con:
            con.execute(
                "INSERT INTO bot_execution_logs (project_name, subflow_name, status, error_message) VALUES (?,?,?,?)",
                ("P16_RegressionTester", "Init", "SYSTEM_EXCEPTION", str(e)),
            )
            con.commit()
        print(f"[FAIL] Could not start browser: {e}")
        return

    results = []
    try:
        for _, c in cases.iterrows():
            tc = c["test_case_id"]
            expected = c["expected_output"]
            try:
                actual = run_case(driver, url, c["username"], c["password"], c["scenario"])
            except Exception as exc:
                actual = f"EXCEPTION:{type(exc).__name__}"
            result = "PASS" if actual == expected else "FAIL"
            results.append((tc, str(expected), actual, result))
            print(f"[{result}] {tc}: expected={expected} actual={actual}")
    finally:
        driver.quit()

    db = resolve(cfg["database"]["path"])
    passed = sum(1 for r in results if r[3] == "PASS")
    with sqlite3.connect(db) as con:
        for tc, expected, actual, result in results:
            con.execute(
                "INSERT INTO qa_test_results (test_case_id, expected_output, actual_output, result) VALUES (?,?,?,?)",
                (tc, expected, actual, result),
            )
        con.execute(
            "INSERT INTO bot_execution_logs (project_name, subflow_name, status, error_message) VALUES (?,?,?,?)",
            ("P16_RegressionTester", "Process", "SUCCESS",
             f"cases={len(results)} passed={passed} failed={len(results)-passed}"),
        )
        con.commit()

    print(f"[DONE] {len(results)} cases executed, {passed} PASS / {len(results)-passed} FAIL")


if __name__ == "__main__":
    run_qa()
