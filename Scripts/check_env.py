"""check_env.py - verify Config, DB, folders."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_dashboard as ed

REQUIRED = ["Data/Input", "Data/Output", "Scripts", "Database", "Config"]

def main() -> int:
    cfg = ed._load_config()
    ed._check_db()
    root = Path(cfg["root_dir"])
    missing = [d for d in REQUIRED if not (root / d).exists()]
    print(f"[OK] Config:   {ed.CFG}")
    print(f"[OK] Database: {ed.DB}")
    print(f"[OK] Projects: {len(cfg.get('projects', []))} defined")
    if missing:
        print(f"[WARN] Missing folders: {missing}")
        return 1
    for d in REQUIRED:
        print(f"[OK] Dir:      {root / d}")
    print("\n[READY] Environment is valid.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
