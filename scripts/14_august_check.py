"""August 2026: tap check-ins vs the official DDSE monthly total, overall and per station.

Needs: data/raw/tap_2026.duckdb (from 11_tap_build.py) and data/processed/2026/official_station_month_2026.csv
Outputs: data/processed/2026/august_check_daily.csv, august_check_station.csv
Run from the repo root:  python scripts/14_august_check.py
"""
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "2026"
con = duckdb.connect(str(ROOT / "data" / "raw" / "tap_2026.duckdb"), read_only=True)

# 1. Every August date seen in the tap data (after dedup, before the partial-day filter)
daily = con.execute("""
SELECT txn_date, dayname(CAST(txn_date AS DATE)) AS weekday, SUM(n) AS checkins,
       COUNT(DISTINCT substr(txn_time, 1, 2)) AS hours,
       txn_date IN (SELECT DISTINCT txn_date FROM clean) AS kept
FROM dedup WHERE txn_date LIKE '2026-08-%' GROUP BY 1, 2 ORDER BY 1""").df()
daily["checkins"] = daily["checkins"].astype("int64")
daily.to_csv(OUT / "august_check_daily.csv", index=False)

official_month = pd.read_csv(OUT / "official_station_month_2026.csv")
aug = official_month[official_month.month == 8]
official_total = int(aug.riders.sum())
official_per_day = official_total / 31

kept = daily[daily.kept]
all_days = pd.date_range("2026-08-01", "2026-08-31").strftime("%Y-%m-%d")
missing = sorted(set(all_days) - set(daily.txn_date))
dropped = daily[~daily.kept].txn_date.tolist()

# Monthly estimate: average per weekday x how many of that weekday August has
dow_mean = kept.groupby("weekday").checkins.mean()
dow_count = pd.Series(pd.to_datetime(all_days).day_name()).value_counts()
estimate = int(round((dow_mean.reindex(dow_count.index) * dow_count).sum()))

print(f"Official August 2026 boarding trips : {official_total:,} ({official_per_day:,.0f}/day)")
print(f"Tap clean August days               : {len(kept)}  (missing: {', '.join(missing) or 'none'}; "
      f"dropped as partial: {', '.join(dropped) or 'none'})")
print(f"Tap avg per clean day               : {kept.checkins.mean():,.0f}  "
      f"({kept.checkins.mean() / official_per_day - 1:+.1%} vs official)")
print(f"Tap full-month estimate (weekday mix): {estimate:,}  ({estimate / official_total - 1:+.1%} vs official)")
print(dow_mean.round().astype(int).to_string())


# 2. Per station: tap avg per clean August day vs official August / 31
# Tap data still uses older station names. Paired by line and August volume (each pair is the only
# unmatched station of similar size on the same line); confirm against RTA renaming notices before citing.
TAP_TO_OFFICIAL = {"Al Khail": "Al Fardan Exchange", "Etisalat": "Etisalat by e&", "GGICO": "Al Garhoud",
                   "Jabal Ali": "National Paints", "Mashreq": "Insurance Market", "UAE Exchange": "Life Pharmacy"}


def key(s):
    return re.sub(r"[^a-z0-9]", "", TAP_TO_OFFICIAL.get(s, s).lower())


tap_st = con.execute("""
SELECT station, SUM(n) / COUNT(DISTINCT txn_date) AS tap_per_day
FROM clean WHERE txn_date LIKE '2026-08-%' GROUP BY 1""").df()
off_st = aug.groupby("station", as_index=False).riders.sum()
off_st["official_per_day"] = off_st.riders / 31
tap_st["k"], off_st["k"] = tap_st.station.map(key), off_st.station.map(key)
m = off_st.merge(tap_st, on="k", how="outer", suffixes=("_official", "_tap"))
print("\nUnmatched official:", m[m.tap_per_day.isna()].station_official.tolist())
print("Unmatched tap     :", m[m.official_per_day.isna()].station_tap.tolist())
m = m.dropna(subset=["tap_per_day", "official_per_day"])
m["gap_pct"] = (m.tap_per_day / m.official_per_day - 1) * 100
m = m[["station_official", "station_tap", "official_per_day", "tap_per_day", "gap_pct"]].round(1) \
    .sort_values("gap_pct")
m.to_csv(OUT / "august_check_station.csv", index=False)
print(f"\nMatched stations: {len(m)}; gap median {m.gap_pct.median():+.1f}%, "
      f"middle half {m.gap_pct.quantile(.25):+.1f}% to {m.gap_pct.quantile(.75):+.1f}%")
print(m.head(8).to_string(index=False))
print(m.tail(8).to_string(index=False))
