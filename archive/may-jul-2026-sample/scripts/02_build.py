"""Load raw Dubai Pulse metro ridership parts into DuckDB, clean, and aggregate.

Outputs (data/processed/):
  dq_log.csv              rows in, rows dropped per rule, rows out (hourly analysis)
  daily_checkins.csv      timed check-ins per date in the analysis window (partial-day check)
  hourly_station.csv      check-ins by station x line x day type x hour (May-Jul 2026)
  hourly_line.csv         check-ins by line x day type x hour
  station_h1_2026.csv     check-ins by station, Jan-Jun 2026 (all rows, time not needed)
  part_consistency.csv    top-station shares per raw part (sampling sanity check)

Run from the repo root:  python scripts/02_build.py
"""
import sys
from pathlib import Path

import duckdb
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
RAW = (ROOT / "data" / "raw").as_posix()
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

WIN_START, WIN_END = "2026-05-01", "2026-07-11"  # only recent period with real timestamps
PARTIAL_DAY_SHARE = 0.5  # drop days with < 50% of the median daily timed check-ins

con = duckdb.connect()
con.execute(f"""
CREATE TABLE raw AS
SELECT *, regexp_extract(filename, '_(\\d{{4}})\\.csv$', 1) AS part
FROM read_csv('{RAW}/metro_ridership_*.csv', header=true, all_varchar=true, filename=true)
""")

dq = []  # (step, rows_remaining, rows_dropped, reason)


def log(step, table, reason, prev=None):
    n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchall()[0][0]
    dq.append((step, n, None if prev is None else prev - n, reason))
    print(f"{step:<34}{n:>12,}" + ("" if prev is None else f"   dropped {prev - n:,}"))
    return n


n = log("rows_in", "raw", "All rows in the downloaded parts")
parts = con.execute("SELECT string_agg(DISTINCT part, ',' ORDER BY part) FROM raw").fetchall()[0][0]
print("parts:", parts)

con.execute("CREATE TABLE s1 AS SELECT * FROM raw WHERE txn_type = 'Check in'")
n = log("keep_check_in", "s1", "Check-outs removed: question is about entries", n)

con.execute("""CREATE TABLE s2 AS SELECT * FROM s1
               WHERE end_location IS NOT NULL AND line_name IS NOT NULL""")
n = log("drop_missing_station_or_line", "s2", "Station (end_location) or line_name is null", n)

# Rows reused for the H1 2026 station ranking (no time needed)
con.execute("""CREATE TABLE stations_h1 AS
SELECT end_location AS station, COUNT(*) AS checkins
FROM s2 WHERE txn_date BETWEEN '2026-01-01' AND '2026-06-30' GROUP BY 1""")

con.execute(f"""CREATE TABLE s3 AS SELECT * FROM s2
                WHERE txn_date BETWEEN '{WIN_START}' AND '{WIN_END}'""")
n = log("keep_window_2026-05-01_to_07-11", "s3",
        "Outside window: earlier periods mostly lack times (00:00:00.000)", n)

con.execute("""CREATE TABLE s4 AS SELECT * FROM s3
               WHERE txn_time <> '00:00:00.000'
                 AND try_strptime(txn_date || ' ' || txn_time, '%Y-%m-%d %H:%M:%S.%g') IS NOT NULL""")
n = log("drop_placeholder_or_bad_time", "s4", "Time is exactly 00:00:00.000 (placeholder) or unparseable", n)

daily = con.sql("SELECT txn_date, COUNT(*) AS checkins FROM s4 GROUP BY 1 ORDER BY 1").df()
median = daily["checkins"].median()
partial = daily.loc[daily["checkins"] < PARTIAL_DAY_SHARE * median, "txn_date"].tolist()
daily["excluded_partial_day"] = daily["txn_date"].isin(partial)
daily.to_csv(OUT / "daily_checkins.csv", index=False)
print(f"median timed check-ins/day {median:,.0f}; partial days excluded: {partial}")

con.register("partial_days", daily.loc[daily["excluded_partial_day"], ["txn_date"]])
con.execute("CREATE TABLE clean AS SELECT * FROM s4 WHERE txn_date NOT IN (SELECT txn_date FROM partial_days)")
n = log("drop_partial_days", "clean", f"Days with < {PARTIAL_DAY_SHARE:.0%} of median daily check-ins", n)

con.execute("""CREATE OR REPLACE TABLE clean AS
SELECT *, CAST(substr(txn_time, 1, 2) AS INT) AS hour,
       CASE WHEN dayofweek(CAST(txn_date AS DATE)) IN (0, 6) THEN 'Weekend (Sat-Sun)'
            ELSE 'Weekday (Mon-Fri)' END AS day_type
FROM clean""")

h1 = con.execute("SELECT SUM(checkins) FROM stations_h1").fetchall()[0][0]
dq.append(("side_table_h1_2026_station_totals", h1, None,
           "Separate branch after drop_missing_station_or_line: Jan-Jun 2026 check-ins, any time"))

dq_df = pd.DataFrame(dq, columns=["step", "rows_remaining", "rows_dropped", "reason"])
dq_df["rows_dropped"] = dq_df["rows_dropped"].astype("Int64")
dq_df.to_csv(OUT / "dq_log.csv", index=False)

con.sql("""SELECT end_location AS station, line_name AS line, day_type, hour, COUNT(*) AS checkins
           FROM clean GROUP BY ALL ORDER BY ALL""").df().to_csv(OUT / "hourly_station.csv", index=False)
con.sql("""SELECT line_name AS line, day_type, hour, COUNT(*) AS checkins
           FROM clean GROUP BY ALL ORDER BY ALL""").df().to_csv(OUT / "hourly_line.csv", index=False)
con.sql("""SELECT day_type, COUNT(DISTINCT txn_date) AS n_days, COUNT(*) AS checkins
           FROM clean GROUP BY 1 ORDER BY 1""").df().to_csv(OUT / "day_type_summary.csv", index=False)
con.sql("""SELECT station, checkins, ROUND(100.0 * checkins / SUM(checkins) OVER (), 2) AS pct_share,
                  RANK() OVER (ORDER BY checkins DESC) AS rnk
           FROM stations_h1 ORDER BY checkins DESC""").df().to_csv(OUT / "station_h1_2026.csv", index=False)

con.sql("""SELECT end_zone AS zone, COUNT(*) AS checkins FROM clean GROUP BY 1 ORDER BY 2 DESC"""
        ).df().to_csv(OUT / "zone_checkins.csv", index=False)
con.sql("""SELECT dayname(CAST(txn_date AS DATE)) AS weekday, COUNT(DISTINCT txn_date) AS n_days,
                  COUNT(*) AS checkins, ROUND(COUNT(*) / COUNT(DISTINCT txn_date), 1) AS per_day
           FROM clean GROUP BY 1 ORDER BY per_day DESC""").df().to_csv(OUT / "weekday_checkins.csv", index=False)

# Sampling sanity check: does each part give similar station shares?
con.sql("""
WITH t AS (SELECT part, end_location AS station, COUNT(*) AS n FROM clean GROUP BY ALL)
SELECT part, station, n, ROUND(100.0 * n / SUM(n) OVER (PARTITION BY part), 2) AS pct_of_part
FROM t QUALIFY RANK() OVER (PARTITION BY part ORDER BY n DESC) <= 8 ORDER BY part, n DESC
""").df().to_csv(OUT / "part_consistency.csv", index=False)

print(con.sql("SELECT * FROM read_csv('" + (OUT / "day_type_summary.csv").as_posix() + "')"))
print("done ->", OUT)
