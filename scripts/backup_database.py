import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
source = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "boxion.sqlite3"
destination_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "backups"

if not source.is_file():
    raise SystemExit("Database not found: " + str(source))

destination_dir.mkdir(parents=True, exist_ok=True)
timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
destination = destination_dir / f"{source.stem}-{timestamp}.sqlite3"
shutil.copy2(source, destination)
print(destination)
