"""Compute 'Dubai Metro Rewind 2026' card stats from the processed tables.

Writes output/rewind_stats.json and docs/rewind_data.js (same data, for the HTML story).
Run from the repo root:  python scripts/04_rewind_stats.py
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
PROC, OUT, DOCS = ROOT / "data" / "processed", ROOT / "output", ROOT / "docs"
DOCS.mkdir(exist_ok=True)
MIN_N = 500  # stations need >= 500 timed check-ins in the window to win a "personality" card
WD, WE = "Weekday (Mon-Fri)", "Weekend (Sat-Sun)"


def short(s):
    return s.str.replace(r"\s*Metro Station$", "", regex=True).str.replace(r"\s+", " ", regex=True).str.strip()


h1 = pd.read_csv(PROC / "station_h1_2026.csv"); h1["station"] = short(h1["station"])
hs = pd.read_csv(PROC / "hourly_station.csv"); hs["station"] = short(hs["station"])
hl = pd.read_csv(PROC / "hourly_line.csv")
days = pd.read_csv(PROC / "day_type_summary.csv").set_index("day_type")["n_days"]
zones = pd.read_csv(PROC / "zone_checkins.csv")
wk = pd.read_csv(PROC / "weekday_checkins.csv")

st = hs.groupby(["station", "day_type", "hour"], as_index=False)["checkins"].sum()
tot = st.groupby("station")["checkins"].sum()
ok = tot[tot >= MIN_N].index
total = int(hs["checkins"].sum())


def share(mask):
    num = st[mask].groupby("station")["checkins"].sum().reindex(ok, fill_value=0)
    return (num / tot[ok] * 100).sort_values(ascending=False)


early = share(st["hour"] < 7)
night = share(st["hour"] >= 22)
per_day = st.groupby(["station", "day_type"])["checkins"].sum().unstack().reindex(ok)
we_index = ((per_day[WE] / days[WE]) / (per_day[WD] / days[WD])).sort_values(ascending=False)
wd_prof = st[st.day_type == WD].pivot_table(index="station", columns="hour", values="checkins", fill_value=0).reindex(ok)
wd_prof = wd_prof.div(wd_prof.sum(axis=1), axis=0) * 100
spike = wd_prof.max(axis=1).sort_values(ascending=False)
hour_tot = hs.groupby("hour")["checkins"].sum()
line_tot = hl.groupby("line")["checkins"].sum()

stats = {
    "meta": {
        "title": "Dubai Metro Rewind 2026",
        "window": "1 May - 11 Jul 2026", "h1": "Jan - Jun 2026",
        "timed_checkins": total, "days_used": int(days.sum()),
        "h1_checkins": int(h1["checkins"].sum()), "n_stations": int(len(h1)),
        "min_n": MIN_N, "n_eligible": int(len(ok)),
        "source": "RTA metro ridership open data via Dubai Pulse (Dubai Open Data Licence). "
                  "Independent analysis; not affiliated with or endorsed by RTA or Dubai Pulse.",
    },
    "top10": [{"rank": int(r.rnk), "station": r.station, "pct": float(r.pct_share)}
              for r in h1.head(10).itertuples()],
    "bottom10": [{"rank": int(r.rnk), "station": r.station, "pct": float(r.pct_share)}
                 for r in h1.tail(10).iloc[::-1].itertuples()],
    "top_line": {"line": line_tot.idxmax().replace(" Metro", ""),
                 "pct": round(line_tot.max() / line_tot.sum() * 100, 1),
                 "other_pct": round(line_tot.min() / line_tot.sum() * 100, 1)},
    "top_hour": {"hour": int(hour_tot.idxmax()), "pct": round(hour_tot.max() / hour_tot.sum() * 100, 1)},
    "early_bird": {"n": int(tot[early.index[0]]), "station": early.index[0], "pct": round(early.iloc[0], 1), "label": "of check-ins before 07:00",
                   "runner_up": early.index[1], "runner_up_pct": round(early.iloc[1], 1)},
    "night_owl": {"n": int(tot[night.index[0]]), "station": night.index[0], "pct": round(night.iloc[0], 1), "label": "of check-ins from 22:00",
                  "runner_up": night.index[1], "runner_up_pct": round(night.iloc[1], 1)},
    "weekend_warrior": {"n": int(tot[we_index.index[0]]), "station": we_index.index[0], "index": round(we_index.iloc[0], 2),
                        "label": "weekend check-ins per day vs weekday",
                        "runner_up": we_index.index[1], "runner_up_index": round(we_index.iloc[1], 2)},
    "nine_to_five": {"n": int(per_day.loc[spike.index[0], WD]), "station": spike.index[0], "pct": round(spike.iloc[0], 1),
                     "hour": int(wd_prof.loc[spike.index[0]].idxmax()),
                     "label": "of its weekday check-ins in one hour"},
    "top_weekday": {"day": wk.iloc[0]["weekday"], "per_day": float(wk.iloc[0]["per_day"]),
                    "n_days": int(wk.iloc[0]["n_days"]), "lowest_day": wk.iloc[-1]["weekday"],
                    "lowest_per_day": float(wk.iloc[-1]["per_day"]),
                    "pct_above_lowest": round((wk.iloc[0]["per_day"] / wk.iloc[-1]["per_day"] - 1) * 100, 0)},
    "top_zone": {"zone": zones.iloc[0]["zone"], "pct": round(zones.iloc[0]["checkins"] / zones["checkins"].sum() * 100, 1)},
    "rush": {"wd_am": round(hl[(hl.day_type == WD) & hl.hour.between(7, 9)].checkins.sum()
                            / hl[hl.day_type == WD].checkins.sum() * 100, 1),
             "we_am": round(hl[(hl.day_type == WE) & hl.hour.between(7, 9)].checkins.sum()
                            / hl[hl.day_type == WE].checkins.sum() * 100, 1)},
}

txt = json.dumps(stats, indent=2, ensure_ascii=False)
(OUT / "rewind_stats.json").write_text(txt, encoding="utf-8")
page = DOCS / "rewind.html"  # inject data inline so the page is one self-contained file
html = page.read_text(encoding="utf-8")
html = re.sub(r"/\*DATA-START\*/.*?/\*DATA-END\*/", lambda _: "/*DATA-START*/" + txt + "/*DATA-END*/", html, flags=re.S)
page.write_text(html, encoding="utf-8")
print(txt)
