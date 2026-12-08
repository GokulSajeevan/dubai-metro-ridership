"""Tap-level check-ins, Aug-Nov 2026, from the weekly export runs -> clean daily/hourly/station tables.

Inputs : split blocks from scripts/00_split_concatenated.py (via 01b_profile_daily_export.py):
         data/raw/new_split/            (run 2026-12-07)
         data/raw/runs/<run>_split/     (runs 2026-08-24, 09-28, 10-26, 11-17)
Outputs: data/processed/2026/tap_*.csv and tap_dq_log.csv
Working DB: data/raw/tap_2026.duckdb (git-ignored)

Cleaning, in order (each step logged):
  1. rows read (malformed lines skipped and counted)
  2. drop old-format rows (load_timestamp ends in 'Z'): a re-copy of the July 2026 export inside every file
  3. keep 'Check in'
  4. drop missing station/line or unparseable/placeholder time
  5. de-duplicate: some chunks repeat across files and some days were loaded twice (two batches).
     For each identical tap (all columns except load_timestamp) keep the largest count seen inside any
     single file+batch. Genuine identical taps (same station, same second) inside one batch survive.
  6. drop partial days: < 50% of the median daily check-ins, or fewer than 18 distinct hours
Run from the repo root:  python scripts/11_tap_build.py
"""
import sys
from pathlib import Path

import duckdb

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "2026"
OUT.mkdir(parents=True, exist_ok=True)
DB = RAW / "tap_2026.duckdb"
MIN_STATION_N = 20_000  # stations need this many clean check-ins to win a personality award

globs = [(RAW / "new_split").as_posix() + "/*_block*.csv"] + \
        [p.as_posix() + "/*_block*.csv" for p in sorted((RAW / "runs").glob("*_split"))]
src = "[" + ", ".join(f"'{g}'" for g in globs) + "]"
print("sources:", *globs, sep="\n  ")

if DB.exists():
    DB.unlink()
con = duckdb.connect(str(DB))
con.execute("SET preserve_insertion_order = false")

# Pass 1: everything, aggregated, for the DQ log
con.execute(f"""
CREATE TABLE stage AS
SELECT txn_date, txn_time, txn_type, end_location, end_zone, line_name, load_timestamp,
       regexp_extract(filename, 'metro_ridership_(\\d{{4}}-\\d{{2}}-\\d{{2}})_', 1) AS run,
       regexp_extract(filename, '_(\\d{{4}})_block', 1) AS part
FROM read_csv({src}, header=true, all_varchar=true, ignore_errors=true, store_rejects=true, filename=true)
""")
rejects = con.execute("SELECT COUNT(*) FROM reject_errors").fetchall()[0][0]
dq = []


def step(name, n, reason):
    prev = dq[-1][1] if dq else None
    dq.append((name, n, None if prev is None else prev - n, reason))
    print(f"{name:<34}{n:>14,}" + ("" if prev is None else f"   dropped {prev - n:,}"))


q = lambda s: con.execute(s).fetchall()[0][0]
step("rows_read", q("SELECT COUNT(*) FROM stage"), f"All rows in the split files ({rejects} malformed lines skipped)")
con.execute("DELETE FROM stage WHERE load_timestamp LIKE '%Z' OR load_timestamp IS NULL")
step("drop_old_july_copy", q("SELECT COUNT(*) FROM stage"), "Old-format block (re-copy of July export) in every file")
con.execute("DELETE FROM stage WHERE txn_type <> 'Check in' OR txn_type IS NULL")
step("keep_check_in", q("SELECT COUNT(*) FROM stage"), "Check-outs removed")
con.execute("""DELETE FROM stage WHERE end_location IS NULL OR end_location LIKE '%"%' OR line_name IS NULL OR txn_time = '00:00:00.000'
               OR try_strptime(txn_date || ' ' || txn_time, '%Y-%m-%d %H:%M:%S.%g') IS NULL""")
step("drop_missing_or_bad", q("SELECT COUNT(*) FROM stage"), "Missing or cut-off station name (byte-chunk fragment), missing line, placeholder or unparseable time")

con.execute("""
CREATE TABLE dedup AS
WITH g AS (SELECT txn_date, txn_time, end_location, end_zone, line_name, part, load_timestamp, COUNT(*) AS n
           FROM stage GROUP BY ALL)
SELECT txn_date, txn_time, end_location, end_zone, line_name, MAX(n) AS n FROM g GROUP BY ALL""")
step("deduplicate", q("SELECT SUM(n) FROM dedup"), "Chunks repeated across files / days loaded twice")

daily = con.sql("""SELECT txn_date, dayname(CAST(txn_date AS DATE)) AS weekday, SUM(n) AS checkins,
                          COUNT(DISTINCT substr(txn_time, 1, 2)) AS hours_present
                   FROM dedup GROUP BY 1, 2 ORDER BY 1""").df()
med = daily["checkins"].median()
daily["kept"] = (daily["checkins"] >= 0.5 * med) & (daily["hours_present"] >= 18)
daily.to_csv(OUT / "tap_daily.csv", index=False)
con.register("keep_days", daily.loc[daily["kept"], ["txn_date"]])
con.execute("""
CREATE TABLE clean AS
SELECT d.*, CAST(substr(txn_time, 1, 2) AS INT) AS hour,
       CASE WHEN dayofweek(CAST(txn_date AS DATE)) IN (0, 6) THEN 'Weekend (Sat-Sun)' ELSE 'Weekday (Mon-Fri)' END AS day_type,
       trim(regexp_replace(regexp_replace(end_location, '\\s*Metro Station$', ''), '\\s+', ' ', 'g')) AS station,
       replace(line_name, ' Metro', '') AS line
FROM dedup d WHERE txn_date IN (SELECT txn_date FROM keep_days)""")
step("drop_partial_days", q("SELECT SUM(n) FROM clean"),
     f"Days with < 50% of median ({med:,.0f}) or < 18 hours: " + ", ".join(daily.loc[~daily['kept'], 'txn_date']))

import pandas as pd  # noqa: E402
d = pd.DataFrame(dq, columns=["step", "rows_remaining", "rows_dropped", "reason"]).convert_dtypes()
d.to_csv(OUT / "tap_dq_log.csv", index=False)


def save(sql, name):
    con.sql(sql).df().convert_dtypes().to_csv(OUT / name, index=False)


save("""SELECT day_type, COUNT(DISTINCT txn_date) AS n_days, SUM(n) AS checkins,
        ROUND(SUM(n) / COUNT(DISTINCT txn_date)) AS per_day FROM clean GROUP BY 1 ORDER BY 1""", "tap_day_type.csv")
save("""SELECT day_type, hour, SUM(n) AS checkins FROM clean GROUP BY ALL ORDER BY ALL""", "tap_hourly.csv")
save("""SELECT line, day_type, hour, SUM(n) AS checkins FROM clean GROUP BY ALL ORDER BY ALL""", "tap_hourly_line.csv")
save("""SELECT station, day_type, hour, SUM(n) AS checkins FROM clean GROUP BY ALL ORDER BY ALL""", "tap_hourly_station.csv")
save("""SELECT weekday, COUNT(*) AS n_days, SUM(checkins) AS checkins, ROUND(AVG(checkins)) AS avg_per_day
        FROM (SELECT txn_date, dayname(CAST(txn_date AS DATE)) AS weekday, SUM(n) AS checkins FROM clean GROUP BY 1, 2)
        GROUP BY 1 ORDER BY avg_per_day DESC""", "tap_weekday.csv")
save("""SELECT end_zone AS zone, SUM(n) AS checkins, ROUND(100.0 * SUM(n) / SUM(SUM(n)) OVER (), 1) AS pct
        FROM clean GROUP BY 1 ORDER BY 2 DESC""", "tap_zone.csv")
save("""SELECT txn_date, SUM(n) AS checkins FROM clean GROUP BY 1 ORDER BY 1""", "tap_daily_clean.csv")

# Station personalities (stations with enough check-ins)
save(f"""
WITH s AS (SELECT station, day_type, hour, SUM(n) AS c FROM clean GROUP BY ALL),
t AS (SELECT station, SUM(c) AS total,
             SUM(c) FILTER (WHERE hour < 7) AS before_7, SUM(c) FILTER (WHERE hour >= 22) AS after_22,
             SUM(c) FILTER (WHERE day_type LIKE 'Weekday%') AS wd, SUM(c) FILTER (WHERE day_type LIKE 'Weekend%') AS we
      FROM s GROUP BY 1),
pk AS (SELECT station, arg_max(hour, c) AS wd_peak_hour, MAX(c) AS wd_peak_c
       FROM s WHERE day_type LIKE 'Weekday%' GROUP BY 1)
SELECT station, total,
       ROUND(100.0 * before_7 / total, 1) AS pct_before_7,
       ROUND(100.0 * after_22 / total, 1) AS pct_from_22,
       ROUND((we / (SELECT n_days FROM read_csv('{(OUT / 'tap_day_type.csv').as_posix()}') WHERE day_type LIKE 'Weekend%'))
           / (wd / (SELECT n_days FROM read_csv('{(OUT / 'tap_day_type.csv').as_posix()}') WHERE day_type LIKE 'Weekday%')), 2)
           AS weekend_vs_weekday_per_day,
       wd_peak_hour, ROUND(100.0 * wd_peak_c / wd, 1) AS pct_weekday_in_peak_hour,
       total >= {MIN_STATION_N} AS eligible
FROM t JOIN pk USING (station) ORDER BY total DESC""", "tap_station_personality.csv")

print(d.to_string(index=False))
print(con.sql("SELECT * FROM read_csv('" + (OUT / "tap_day_type.csv").as_posix() + "')"))
con.close()
