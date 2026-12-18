import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["BOXION_DB"] = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "boxion.sqlite3")

from backend.main import init_db

init_db()
print("Database initialized:", os.environ["BOXION_DB"])
