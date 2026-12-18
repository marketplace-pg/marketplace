"""Reference-data import helper. Review CSVs before importing into production."""
import csv,sqlite3,sys
from pathlib import Path
db=sqlite3.connect(sys.argv[1] if len(sys.argv)>1 else "boxion.sqlite3")
base=Path(sys.argv[2] if len(sys.argv)>2 else "database")
with (base/"sectors.csv").open(encoding="utf-8-sig") as f:
    db.executemany("INSERT OR REPLACE INTO sectors VALUES(?,?,?)",[(r["sector_code"],r["sector_name"],r["industry_group"]) for r in csv.DictReader(f)])
with (base/"categories.csv").open(encoding="utf-8-sig") as f:
    db.executemany("INSERT OR REPLACE INTO categories VALUES(?,?,?)",[(r["category_id"],r["sector_code"],r["category_name"]) for r in csv.DictReader(f)])
with (base/"activities.csv").open(encoding="utf-8-sig") as f:
    db.executemany("INSERT OR REPLACE INTO activities VALUES(?,?,?,?,?)",[(r["activity_id"],r["category_id"],r["activity_name"],r["status"],r["notes"]) for r in csv.DictReader(f)])
db.commit();db.close();print("Reference data imported.")
