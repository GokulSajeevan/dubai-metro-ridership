"""Official DDSE monthly ridership (Nol check-ins at fare gates) -> clean 2026 tables.

Inputs : data/raw/official/*Red_Line*.csv, *Green_Line*.csv (station level, by month)
Outputs: data/processed/2026/official_*.csv
Interchange stations appear once per line (e.g. 'Burjuman - Red Line'); station totals add both lines.
Run from the repo root:  python scripts/10_official.py
"""
import sys
from pathlib import Path

import duckdb

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
OFF = (ROOT / "data" / "raw" / "official").as_posix()
OUT = ROOT / "data" / "processed" / "2026"
OUT.mkdir(parents=True, exist_ok=True)

con = duckdb.connect()
con.execute(f"""
CREATE TABLE o AS
SELECT CAST(Year AS INT) AS year, CAST(Month_Number AS INT) AS month, Month AS month_name,
       Title AS title, line, TRY_CAST(Value AS BIGINT) AS riders,  -- 3 rows in 2020 hold the text 'null'
       trim(regexp_replace(regexp_replace(Title, '\\s*-\\s*(Red|Green) Line$', '', 'i'), '\\s*\\*+$', '')) AS station  -- drop source footnote stars
FROM (SELECT *, 'Red' AS line FROM read_csv('{OFF}/*Red_Line*.csv', header=true, all_varchar=true)
      UNION ALL BY NAME
      SELECT *, 'Green' AS line FROM read_csv('{OFF}/*Green_Line*.csv', header=true, all_varchar=true))
""")
last_m = con.execute("SELECT MAX(month) FROM o WHERE year = 2026").fetchall()[0][0]
print("2026 months available: 1 -", last_m)


def save(sql, name):
    df = con.sql(sql).df().convert_dtypes()  # keep whole numbers as integers in the CSVs
    df.to_csv(OUT / name, index=False)
    return df


save(f"""SELECT month, any_value(month_name) AS month_name,
       SUM(riders) FILTER (WHERE line='Red') AS red, SUM(riders) FILTER (WHERE line='Green') AS green,
       SUM(riders) AS total,
       ROUND(SUM(riders) / day(last_day(make_date(2026, month, 1))), 0) AS per_day
     FROM o WHERE year = 2026 GROUP BY month ORDER BY month""", "official_monthly_2026.csv")

# Station YTD 2026 vs same months of 2025 (both lines combined)
st = save(f"""
WITH y26 AS (SELECT station, SUM(riders) AS ytd_2026, string_agg(DISTINCT line, '+' ORDER BY line) AS lines
             FROM o WHERE year = 2026 GROUP BY 1),
     y25 AS (SELECT station, SUM(riders) AS same_months_2025 FROM o WHERE year = 2025 AND month <= {last_m} GROUP BY 1)
SELECT RANK() OVER (ORDER BY ytd_2026 DESC) AS rank, station, lines, ytd_2026,
       ROUND(100.0 * ytd_2026 / SUM(ytd_2026) OVER (), 2) AS pct_share,
       same_months_2025,
       ROUND(100.0 * (ytd_2026 - same_months_2025) / same_months_2025, 1) AS yoy_pct
FROM y26 LEFT JOIN y25 USING (station) ORDER BY rank""", "official_station_ytd_2026.csv")

save(f"""SELECT year, SUM(riders) AS riders_jan_to_m{last_m},
       SUM(riders) FILTER (WHERE line='Red') AS red, SUM(riders) FILTER (WHERE line='Green') AS green
     FROM o WHERE year IN (2025, 2026) AND month <= {last_m} GROUP BY 1 ORDER BY 1""", "official_ytd_vs_2025.csv")

# Monthly totals 2024-2026 side by side, with 2026 vs 2025 change (is the 2026 shape seasonal?)
yoy = save("""
WITH m AS (SELECT month, any_value(month_name) AS month_name,
                  SUM(riders) FILTER (WHERE year = 2024) AS y2024,
                  SUM(riders) FILTER (WHERE year = 2025) AS y2025,
                  SUM(riders) FILTER (WHERE year = 2026) AS y2026
           FROM o WHERE year BETWEEN 2024 AND 2026 GROUP BY month)
SELECT *, ROUND(100.0 * (y2025 - y2024) / y2024, 1) AS pct_2025_vs_2024,
          ROUND(100.0 * (y2026 - y2025) / y2025, 1) AS pct_2026_vs_2025
FROM m ORDER BY month""", "official_monthly_by_year.csv")
print(yoy.to_string(index=False))

# Station x month (for anyone building a heatmap)
save("""SELECT station, month, SUM(riders) AS riders FROM o WHERE year = 2026 GROUP BY ALL ORDER BY station, month""",
     "official_station_month_2026.csv")

unmatched = st[st["same_months_2025"].isna()]["station"].tolist()
print("stations with no 2025 match:", unmatched or "none")
print(st.head(12).to_string(index=False))
print(st.tail(5).to_string(index=False))
