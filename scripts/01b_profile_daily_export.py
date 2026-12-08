"""Profile the newer (2026-12-07) export: which dates are present, and are they complete?

1. Splits every CSV in data/raw/new/ into clean blocks (scripts/00_split_concatenated.py logic)
   -> data/raw/new_split/ (git-ignored).
2. Reads all blocks with DuckDB (malformed lines skipped and counted via store_rejects).
3. Separates old-format rows (load_timestamp ends in 'Z', a re-copy of the July export) from new daily loads.
4. Prints per-date coverage: rows, check-ins, hours present, files and load batches the date spans.

Run from the repo root:  python scripts/01b_profile_daily_export.py
"""
import subprocess
import sys
from pathlib import Path

import duckdb

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
# Optional arg: folder of raw parts (default data/raw/new). Blocks go to <folder>_split.
NEW = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "data" / "raw" / "new"
SPLIT = NEW.parent / (NEW.name + "_split")
SPLIT.mkdir(parents=True, exist_ok=True)

for f in sorted(NEW.glob("metro_ridership_*.csv")):
    if not list(SPLIT.glob(f"{f.stem}_block*.csv")):
        subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "00_split_concatenated.py"), str(f), str(SPLIT)],
                       check=True)

con = duckdb.connect()
con.execute(f"""
CREATE TABLE r AS SELECT *, regexp_extract(filename, '_(\\d{{4}})_block(\\d+)\\.csv$', 1) AS part,
       regexp_extract(filename, '_block(\\d+)\\.csv$', 1) AS block
FROM read_csv('{SPLIT.as_posix()}/metro_ridership_*_block*.csv', header=true, all_varchar=true,
              ignore_errors=true, store_rejects=true, filename=true)""")
rej = con.execute("SELECT COUNT(*) FROM reject_errors").fetchall()[0][0]
print("malformed lines skipped:", rej)
print(con.sql("""SELECT (load_timestamp LIKE '%Z') AS old_format, COUNT(*) AS n_rows,
                        MIN(txn_date) AS min_d, MAX(txn_date) AS max_d FROM r GROUP BY 1"""))
print(con.sql("""
SELECT part, block, load_timestamp, COUNT(*) AS n_rows, MIN(txn_date) AS min_d, MAX(txn_date) AS max_d
FROM r WHERE load_timestamp NOT LIKE '%Z' GROUP BY ALL ORDER BY part, block, load_timestamp""").fetchall())
print(con.sql("""
SELECT txn_date, dayname(CAST(txn_date AS DATE)) AS dow, COUNT(*) AS n_rows,
       COUNT(*) FILTER (WHERE txn_type = 'Check in') AS checkins,
       COUNT(DISTINCT substr(txn_time, 1, 2)) AS hours,
       string_agg(DISTINCT part, ',' ORDER BY part) AS parts,
       COUNT(DISTINCT load_timestamp) AS batches
FROM r WHERE load_timestamp NOT LIKE '%Z' GROUP BY 1, 2 ORDER BY 1""").fetchall())
