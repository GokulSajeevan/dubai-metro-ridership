"""Profile the DDSE official monthly ridership tables (data/raw/official/*.csv).

Checks: years and months covered, station counts, nulls/duplicates, whether the 'by Lines' table
equals Red + Green station tables, and 2026 year-to-date totals.
Run from the repo root:  python scripts/01c_profile_official.py
"""
import sys
from pathlib import Path

import duckdb

sys.stdout.reconfigure(encoding="utf-8")
OFF = (Path(__file__).resolve().parents[1] / "data" / "raw" / "official").as_posix()
con = duckdb.connect()
for name, pat in [("red", "*Red_Line*"), ("green", "*Green_Line*"), ("lines", "*by_Lines*")]:
    con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_csv('{OFF}/{pat}.csv', header=true, all_varchar=true)")

for t in ["red", "green", "lines"]:
    print(f"\n=== {t} ===")
    print(con.sql(f"""SELECT Year, COUNT(*) AS n_rows, COUNT(DISTINCT Title) AS stations,
        COUNT(DISTINCT Month_Number) AS months, MIN(CAST(Month_Number AS INT)) AS first_m,
        MAX(CAST(Month_Number AS INT)) AS last_m, COUNT(*) FILTER (WHERE Value IS NULL OR TRY_CAST(Value AS BIGINT) IS NULL) AS bad_values
        FROM {t} GROUP BY 1 ORDER BY 1""").fetchall())
    print("duplicate station-months:", con.execute(f"""SELECT COUNT(*) FROM (SELECT Year, Month_Number, Title{', Line' if t == 'lines' else ''}, COUNT(*) c
        FROM {t} GROUP BY ALL HAVING c > 1)""").fetchall()[0][0])

print("\nlines table: Line values ->", con.execute("SELECT Line, COUNT(*) FROM lines GROUP BY 1").fetchall())

# Does 'lines' == red + green (2026)?
print("\n2026 monthly totals: red | green | lines(Red) | lines(Green)")
print(con.sql("""
WITH r AS (SELECT CAST(Month_Number AS INT) m, SUM(CAST(Value AS BIGINT)) v FROM red WHERE Year='2026' GROUP BY 1),
     g AS (SELECT CAST(Month_Number AS INT) m, SUM(CAST(Value AS BIGINT)) v FROM green WHERE Year='2026' GROUP BY 1),
     lr AS (SELECT CAST(Month_Number AS INT) m, SUM(CAST(Value AS BIGINT)) v FROM lines WHERE Year='2026' AND Line ILIKE 'Red%' GROUP BY 1),
     lg AS (SELECT CAST(Month_Number AS INT) m, SUM(CAST(Value AS BIGINT)) v FROM lines WHERE Year='2026' AND Line ILIKE 'Green%' GROUP BY 1)
SELECT r.m, r.v AS red, g.v AS green, lr.v AS lines_red, lg.v AS lines_green, r.v + g.v AS total
FROM r LEFT JOIN g USING (m) LEFT JOIN lr USING (m) LEFT JOIN lg USING (m) ORDER BY 1""").fetchall())

# Interchange stations appear on both lines?
print("\nstations in both red and green (2026):", con.execute("""
SELECT string_agg(DISTINCT r.Title, '; ') FROM (SELECT DISTINCT Title FROM red WHERE Year='2026') r
JOIN (SELECT DISTINCT Title FROM green WHERE Year='2026') g USING (Title)""").fetchall()[0][0])

# Khaleej Times check: BurJuman & Union, Jan-Jun 2026, both lines combined
print("\nH1 2026 BurJuman / Union (red + green):", con.sql("""
SELECT Title, SUM(CAST(Value AS BIGINT)) AS h1 FROM (SELECT * FROM red UNION ALL BY NAME SELECT * FROM green)
WHERE Year='2026' AND CAST(Month_Number AS INT) <= 6 AND (Title ILIKE '%BurJuman%' OR Title ILIKE 'Union%')
GROUP BY 1""").fetchall())
