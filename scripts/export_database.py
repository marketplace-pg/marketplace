import sqlite3,csv,sys
from pathlib import Path
db=Path(sys.argv[1] if len(sys.argv)>1 else "boxion.sqlite3")
out=Path(sys.argv[2] if len(sys.argv)>2 else "database_export")
out.mkdir(exist_ok=True)
con=sqlite3.connect(db)
for table in ["sectors","categories","activities","provinces","businesses","users","listings"]:
    try:
        cur=con.execute(f"SELECT * FROM {table}")
        cols=[x[0] for x in cur.description]
        with (out/f"{table}.csv").open("w",newline="",encoding="utf-8-sig") as f:
            w=csv.writer(f);w.writerow(cols);w.writerows(cur.fetchall())
        print("Exported",table)
    except sqlite3.Error as e: print("Skipped",table,e)
con.close()
