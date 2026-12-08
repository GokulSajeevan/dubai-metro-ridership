"""Turn data/processed/2026/*.csv into a plain numbers sheet for 'Dubai Metro Rewind 2026'.

Output: output/rewind_2026_numbers.md (+ output/rewind_2026_numbers.json). Every figure is read from the CSVs.
Run from the repo root:  python scripts/12_rewind_numbers.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
P, OUT = ROOT / "data" / "processed" / "2026", ROOT / "output"
r = lambda n: pd.read_csv(P / n)

mon, st, ytd = r("official_monthly_2026.csv"), r("official_station_ytd_2026.csv"), r("official_ytd_vs_2025.csv")
dt, hr, hl = r("tap_day_type.csv"), r("tap_hourly.csv"), r("tap_hourly_line.csv")
wk, zn, per, dq = r("tap_weekday.csv"), r("tap_zone.csv"), r("tap_station_personality.csv"), r("tap_dq_log.csv")
daily = r("tap_daily_clean.csv")
last_m = int(mon["month"].max()); last_name = mon.loc[mon["month"].idxmax(), "month_name"]

y25, y26 = ytd.set_index("year").loc[2025], ytd.set_index("year").loc[2026]
tot = int(y26.iloc[0]); tot25 = int(y25.iloc[0])
WD, WE = "Weekday (Mon-Fri)", "Weekend (Sat-Sun)"
share = lambda df, dtp: df[df.day_type == dtp].set_index("hour")["checkins"] / df[df.day_type == dtp]["checkins"].sum() * 100
wds, wes = share(hr, WD), share(hr, WE)
allh = hr.groupby("hour")["checkins"].sum(); allh = allh / allh.sum() * 100
el = per[per["eligible"]]
top = lambda col, asc=False: el.sort_values(col, ascending=asc).iloc[:2]
lines = {}
for ln in hl["line"].unique():
    for d in (WD, WE):
        s = share(hl[hl.line == ln], d)
        lines[f"{ln} | {d}"] = (int(s.idxmax()), round(s.max(), 1))
line_tot = hl.groupby("line")["checkins"].sum()

N = {
    "official": {
        "months": f"Jan-{last_name} 2026", "ytd_riders": tot, "same_months_2025": tot25,
        "yoy_pct": round((tot - tot25) / tot25 * 100, 1),
        "red_pct": round(y26["red"] / tot * 100, 1), "green_pct": round(y26["green"] / tot * 100, 1),
        "busiest_month": mon.loc[mon["total"].idxmax(), ["month_name", "total", "per_day"]].tolist(),
        "quietest_month": mon.loc[mon["total"].idxmin(), ["month_name", "total", "per_day"]].tolist(),
        "busiest_month_by_day": mon.loc[mon["per_day"].idxmax(), ["month_name", "per_day"]].tolist(),
        "top10": st.head(10)[["rank", "station", "ytd_2026", "pct_share", "yoy_pct"]].values.tolist(),
        "bottom10": st.tail(10).iloc[::-1][["rank", "station", "ytd_2026", "pct_share", "yoy_pct"]].values.tolist(),
        "glow_up": st.sort_values("yoy_pct", ascending=False).head(3)[["station", "yoy_pct", "ytd_2026"]].values.tolist(),
        "cooling_off": st.sort_values("yoy_pct").head(3)[["station", "yoy_pct", "ytd_2026"]].values.tolist(),
    },
    "tap": {
        "days": int(dt["n_days"].sum()), "weekdays": int(dt.set_index("day_type").loc[WD, "n_days"]),
        "weekend_days": int(dt.set_index("day_type").loc[WE, "n_days"]), "checkins": int(dt["checkins"].sum()),
        "first_day": daily["txn_date"].min(), "last_day": daily["txn_date"].max(),
        "avg_weekday": int(dt.set_index("day_type").loc[WD, "per_day"]), "avg_weekend_day": int(dt.set_index("day_type").loc[WE, "per_day"]),
        "busiest_day": daily.loc[daily["checkins"].idxmax()].tolist(), "quietest_day": daily.loc[daily["checkins"].idxmin()].tolist(),
        "top_hour": [int(allh.idxmax()), round(allh.max(), 1)],
        "weekday_peak": [int(wds.idxmax()), round(wds.max(), 1)], "weekend_peak": [int(wes.idxmax()), round(wes.max(), 1)],
        "am_rush_07_10": [round(wds.loc[7:9].sum(), 1), round(wes.loc[7:9].sum(), 1)],
        "pm_rush_17_20": [round(wds.loc[17:19].sum(), 1), round(wes.loc[17:19].sum(), 1)],
        "line_split_pct": {k: round(v / line_tot.sum() * 100, 1) for k, v in line_tot.items()},
        "line_peaks": lines,
        "busiest_weekday": wk.iloc[0][["weekday", "avg_per_day", "n_days"]].tolist(),
        "quietest_weekday": wk.iloc[-1][["weekday", "avg_per_day", "n_days"]].tolist(),
        "top_zone": zn.iloc[0][["zone", "pct"]].tolist(),
        "min_station_checkins": int(el["total"].min()) if len(el) else None, "eligible_stations": int(len(el)),
        "early_bird": top("pct_before_7")[["station", "pct_before_7", "total"]].values.tolist(),
        "night_owl": top("pct_from_22")[["station", "pct_from_22", "total"]].values.tolist(),
        "weekend_warrior": top("weekend_vs_weekday_per_day")[["station", "weekend_vs_weekday_per_day", "total"]].values.tolist(),
        "nine_to_five": top("weekend_vs_weekday_per_day", asc=True)[["station", "weekend_vs_weekday_per_day", "total"]].values.tolist(),
        "one_hour_wonder": top("pct_weekday_in_peak_hour")[["station", "pct_weekday_in_peak_hour", "wd_peak_hour", "total"]].values.tolist(),
    },
    "dq": dq.fillna("").values.tolist(),
}
# Validation: tap check-ins per day in August vs official August average per day
aug = daily[daily["txn_date"].str.startswith("2026-08")]
off_aug = int(mon.set_index("month").loc[8, "per_day"]) if 8 in set(mon["month"]) else None
N["validation"] = {"aug_tap_days": aug["txn_date"].tolist(), "aug_tap_avg_per_day": round(aug["checkins"].mean()),
                   "aug_official_avg_per_day": off_aug,
                   "gap_pct": round((aug["checkins"].mean() - off_aug) / off_aug * 100, 1) if off_aug else None}
print("VALIDATION", N["validation"])


def default(o):
    return o.item() if hasattr(o, "item") else str(o)


(OUT / "rewind_2026_numbers.json").write_text(json.dumps(N, indent=2, default=default), encoding="utf-8")
O, T = N["official"], N["tap"]
f = lambda x: f"{int(x):,}"
md = [f"# Dubai Metro Rewind 2026: numbers sheet", "",
      "All figures are generated by `scripts/12_rewind_numbers.py` from `data/processed/2026/`. Do not edit by hand.", "",
      f"## A. Official totals ({O['months']}): DDSE monthly ridership (Nol check-ins at fare gates)", "",
      f"- Riders {O['months']}: **{f(O['ytd_riders'])}** vs {f(O['same_months_2025'])} same months 2025 (**{O['yoy_pct']:+}%**)",
      f"- Red Line {O['red_pct']}% · Green Line {O['green_pct']}%",
      f"- Busiest month: **{O['busiest_month'][0]}** ({f(O['busiest_month'][1])}; {f(O['busiest_month'][2])}/day)",
      f"- Quietest month: {O['quietest_month'][0]} ({f(O['quietest_month'][1])}; {f(O['quietest_month'][2])}/day)", "",
      "### Monthly totals", "", "| Month | Red | Green | Total | Per day |", "|---|---:|---:|---:|---:|"]
md += [f"| {m.month_name} | {f(m.red)} | {f(m.green)} | {f(m.total)} | {f(m.per_day)} |" for m in mon.itertuples()]
for title, rows in (("Top 10 busiest stations", O["top10"]), ("Top 10 quietest stations", O["bottom10"])):
    md += ["", f"### {title} ({O['months']}, both lines combined)", "", "| Rank | Station | Riders | Share | vs 2025 |", "|---:|---|---:|---:|---:|"]
    md += [f"| {a} | {b} | {f(c)} | {d}% | {e:+}% |" for a, b, c, d, e in rows]
yr = r("official_monthly_by_year.csv")
md += ["", "### Same month, three years (2026 vs 2025: is the 2026 shape seasonal?)", "",
       "| Month | 2024 | 2025 | 2026 | 2025 vs 2024 | 2026 vs 2025 |", "|---|---:|---:|---:|---:|---:|"]
fo = lambda x: "–" if pd.isna(x) else f(x)
pc = lambda x: "–" if pd.isna(x) else f"{x:+}%"
md += [f"| {m.month_name} | {fo(m.y2024)} | {fo(m.y2025)} | {fo(m.y2026)} | {pc(m.pct_2025_vs_2024)} | {pc(m.pct_2026_vs_2025)} |"
       for m in yr.itertuples()]
md += ["", "### Biggest change vs same months 2025", "", "| | Station | Change | Riders 2026 |", "|---|---|---:|---:|"]
md += [f"| Glow-up | {s} | {y:+}% | {f(n)} |" for s, y, n in O["glow_up"]] + [f"| Cooling off | {s} | {y:+}% | {f(n)} |" for s, y, n in O["cooling_off"]]
md += ["", f"## B. Tap-level patterns ({T['first_day']} to {T['last_day']}): {T['days']} complete days "
       f"({T['weekdays']} weekdays, {T['weekend_days']} weekend days), {f(T['checkins'])} check-ins", "",
       "Open tap data from Dubai Pulse / data.dubai, de-duplicated. Use for patterns and shares, not official totals.", "",
       f"- Average check-ins: weekday **{f(T['avg_weekday'])}**, weekend day **{f(T['avg_weekend_day'])}**",
       f"- Busiest day in the sample: {T['busiest_day'][0]} ({f(T['busiest_day'][1])}); quietest: {T['quietest_day'][0]} ({f(T['quietest_day'][1])})",
       f"- #1 hour overall: **{T['top_hour'][0]:02d}:00** ({T['top_hour'][1]}% of check-ins)",
       f"- Weekday peak {T['weekday_peak'][0]:02d}:00 ({T['weekday_peak'][1]}%); weekend peak {T['weekend_peak'][0]:02d}:00 ({T['weekend_peak'][1]}%)",
       f"- 07:00-09:59 share: weekday **{T['am_rush_07_10'][0]}%** vs weekend **{T['am_rush_07_10'][1]}%**",
       f"- 17:00-19:59 share: weekday {T['pm_rush_17_20'][0]}% vs weekend {T['pm_rush_17_20'][1]}%",
       "- Line split: " + ", ".join(f"{k} {v}%" for k, v in T["line_split_pct"].items()),
       "- Line peaks: " + "; ".join(f"{k}: {h:02d}:00 ({p}%)" for k, (h, p) in T["line_peaks"].items()),
       f"- Busiest day of week: **{T['busiest_weekday'][0]}** ({f(T['busiest_weekday'][1])}/day, {T['busiest_weekday'][2]} days); "
       f"quietest: {T['quietest_weekday'][0]} ({f(T['quietest_weekday'][1])}/day, {T['quietest_weekday'][2]} days)",
       f"- Busiest fare zone: {T['top_zone'][0]} ({T['top_zone'][1]}% of check-ins)", "",
       f"### Station personalities (stations with ≥ 20,000 check-ins in the sample: {T['eligible_stations']})", "",
       "| Award | Winner | Value | Runner-up | Value |", "|---|---|---:|---|---:|"]
aw = [("Early bird (% before 07:00)", T["early_bird"], "%"), ("Night owl (% from 22:00)", T["night_owl"], "%"),
      ("Weekend warrior (weekend/weekday per day)", T["weekend_warrior"], "x"), ("9-to-5 (lowest weekend/weekday)", T["nine_to_five"], "x")]
md += [f"| {a} | {w[0][0]} | {w[0][1]}{u} | {w[1][0]} | {w[1][1]}{u} |" for a, w, u in aw]
oh = T["one_hour_wonder"]
md += [f"| One-hour wonder (% of weekday check-ins in one hour) | {oh[0][0]} | {oh[0][1]}% at {int(oh[0][2]):02d}:00 | {oh[1][0]} | {oh[1][1]}% at {int(oh[1][2]):02d}:00 |",
       "", "## C. Data quality (tap data)", "", "| Step | Rows remaining | Dropped | Why |", "|---|---:|---:|---|"]
md += [f"| {a} | {f(b)} | {f(c) if c != '' else ''} | {d} |" for a, b, c, d in N["dq"]]
V = N["validation"]
md += ["", "## D. Validation", "",
       f"- August tap data ({len(V['aug_tap_days'])} days: {', '.join(V['aug_tap_days'])}) averages {f(V['aug_tap_avg_per_day'])} "
       f"check-ins/day vs official August average {f(V['aug_official_avg_per_day'])}/day: **{V['gap_pct']:+}%**. "
       "Tap figures are therefore used for patterns and shares, not totals."]
(OUT / "rewind_2026_numbers.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
