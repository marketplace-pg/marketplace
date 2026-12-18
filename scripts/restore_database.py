import shutil
import sys
from pathlib import Path

if len(sys.argv) != 3:
    raise SystemExit("Usage: python scripts/restore_database.py <backup.sqlite3> <destination.sqlite3>")

backup = Path(sys.argv[1])
destination = Path(sys.argv[2])
if not backup.is_file():
    raise SystemExit("Backup not found: " + str(backup))
destination.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(backup, destination)
print("Restored", destination)
