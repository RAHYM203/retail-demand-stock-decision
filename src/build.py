"""Run the SQL steps in order and save the weekly table."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    import os
    os.chdir(ROOT)
    Path("data/build").mkdir(parents=True, exist_ok=True)
    Path("results").mkdir(exist_ok=True)
    con = duckdb.connect("data/build/m5.duckdb")
    con.execute("SET enable_progress_bar = false")
    for step in sorted(Path("sql").glob("*.sql")):
        con.execute(step.read_text(encoding="utf-8"))
        print("ran", step)
    con.execute("COPY (SELECT * FROM weekly ORDER BY item_id, store_id, week_no) TO 'data/build/weekly.parquet'")
    con.execute("COPY (SELECT * FROM weeks ORDER BY week_no) TO 'data/build/weeks.parquet'")
