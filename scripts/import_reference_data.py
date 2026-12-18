import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "boxion.sqlite3"


def read_csv(name):
    path = ROOT / "database" / name
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def import_reference_data():
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys=ON")
    summary = {"sectors": 0, "categories": 0, "activities": 0, "provinces": 0, "errors": []}

    for row in read_csv("sectors.csv"):
        try:
            cur = con.execute(
                "INSERT OR IGNORE INTO sectors(code,name,industry_group) VALUES(?,?,?)",
                (row["sector_code"].strip(), row["sector_name"].strip(), row["industry_group"].strip()),
            )
            summary["sectors"] += cur.rowcount
        except Exception as exc:
            summary["errors"].append({"file": "sectors.csv", "row": row, "error": str(exc)})

    for row in read_csv("categories.csv"):
        try:
            cur = con.execute(
                "INSERT OR IGNORE INTO categories(id,sector_code,name) VALUES(?,?,?)",
                (row["category_id"].strip(), row["sector_code"].strip(), row["category_name"].strip()),
            )
            summary["categories"] += cur.rowcount
        except Exception as exc:
            summary["errors"].append({"file": "categories.csv", "row": row, "error": str(exc)})

    for row in read_csv("activities.csv"):
        try:
            cur = con.execute(
                "INSERT OR IGNORE INTO activities(id,category_id,name,status,notes) VALUES(?,?,?,?,?)",
                (row["activity_id"].strip(), row["category_id"].strip(), row["activity_name"].strip(), row["status"].strip(), row["notes"].strip()),
            )
            summary["activities"] += cur.rowcount
        except Exception as exc:
            summary["errors"].append({"file": "activities.csv", "row": row, "error": str(exc)})

    for row in read_csv("provinces.csv"):
        try:
            cur = con.execute("INSERT OR IGNORE INTO provinces(name) VALUES(?)", (row["province_name"].strip(),))
            summary["provinces"] += cur.rowcount
        except Exception as exc:
            summary["errors"].append({"file": "provinces.csv", "row": row, "error": str(exc)})

    con.commit()
    con.close()
    print(summary)
    return summary


if __name__ == "__main__":
    import_reference_data()
