"""rpa_common.py - Shared helpers for all four bots."""
from __future__ import annotations
import json, time
from pathlib import Path
from typing import Any, Callable

ROOT = Path(r"C:\RPA_Enterprise_Suite")
CONFIG_PATH = ROOT / "Config" / "config.json"

def get_config() -> dict[str, Any]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))

def resolve(rel_path: str) -> Path:
    p = Path(rel_path)
    return p if p.is_absolute() else ROOT / p

def retry_call(fn: Callable[[], Any], max_attempts=None, delays=None) -> Any:
    cfg = get_config()["retry"]
    attempts = max_attempts or cfg["max_attempts"]
    wait = delays or cfg["delay_seconds"]
    last_exc = None
    for i in range(attempts):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            if i < attempts - 1:
                time.sleep(wait[min(i, len(wait) - 1)])
    raise RuntimeError(f"Retry exhausted after {attempts} attempts") from last_exc
