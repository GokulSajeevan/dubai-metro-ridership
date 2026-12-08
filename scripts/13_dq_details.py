"""Extra data-quality detail from the working DB built by 11_tap_build.py.

Output: data/processed/2026/tap_dedup_by_day.csv (check-ins per date before/after de-duplication, batches, files)
Run from the repo root after 11_tap_build.py:  python scripts/13_dq_details.py
"""
import sys
from pathlib import Path

import duckdb

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "2026"
con = duckdb.connect(str(ROOT / "data" / "raw" / "tap_2026.duckdb"), read_only=True)
df = con.sql("""
WITH s AS (SELECT txn_date, COUNT(*) AS before_dedup, COUNT(DISTINCT load_timestamp) AS load_batches,
                  COUNT(DISTINCT part) AS files, any_value(run) AS run FROM stage GROUP BY 1),
     d AS (SELECT txn_date, SUM(n) AS after_dedup FROM dedup GROUP BY 1)
SELECT txn_date, dayname(CAST(txn_date AS DATE)) AS weekday, run, files, load_batches, before_dedup, after_dedup,
       before_dedup - after_dedup AS removed, ROUND(100.0 * (before_dedup - after_dedup) / before_dedup, 1) AS pct_removed
FROM s JOIN d USING (txn_date) ORDER BY txn_date""").df().convert_dtypes()
df.to_csv(OUT / "tap_dedup_by_day.csv", index=False)
print(df.to_string(index=False))
print("total removed:", int(df["removed"].sum()))
