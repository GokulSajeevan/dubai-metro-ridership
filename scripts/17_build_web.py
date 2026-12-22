"""Interactive 'Dubai Metro Rewind: 2026 so far' web page -> docs/index.html (GitHub Pages ready).

Fills scripts/templates/rewind.html with data read from output/rewind_2026_numbers.json and data/processed/2026/.
Run from the repo root:  python scripts/17_build_web.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed" / "2026"
N = json.loads((ROOT / "output" / "rewind_2026_numbers.json").read_text(encoding="utf-8"))
O, T = N["official"], N["tap"]
REPO_URL = "github.com/GokulSajeevan/dubai-metro-ridership"
# Tap data still uses older station names; paired by line and volume in scripts/14_august_check.py (not an official list)
NOW = {"Al Khail": "Al Fardan Exchange", "Etisalat": "Etisalat by e&", "GGICO": "Al Garhoud",
       "Jabal Ali": "National Paints", "Mashreq": "Insurance Market", "UAE Exchange": "Life Pharmacy"}
WD, WE = "Weekday (Mon-Fri)", "Weekend (Sat-Sun)"


def shares(df, day_type):
    s = df[df.day_type == day_type].groupby("hour")["checkins"].sum().reindex(range(24), fill_value=0)
    return [round(v, 2) for v in (s / s.sum() * 100)]


hr = pd.read_csv(P / "tap_hourly.csv")
hs = pd.read_csv(P / "tap_hourly_station.csv")
per = pd.read_csv(P / "tap_station_personality.csv")
per = per[per.eligible].sort_values("station")

stations = [{"name": r.station, "now": NOW.get(r.station), "total": int(r.total),
             "before7": float(r.pct_before_7), "after22": float(r.pct_from_22),
             "ratio": float(r.weekend_vs_weekday_per_day), "peak": int(r.wd_peak_hour),
             "peak_pct": float(r.pct_weekday_in_peak_hour), "hourly": shares(hs[hs.station == r.station], WD)}
            for r in per.itertuples()]

AW = [("The Early Bird", "early_bird", "{:.1f}%", "of its check-ins happen before 7 in the morning",
       "#ffcf3f", "#14161a", "#f47230"),
      ("The Night Owl", "night_owl", "{:.1f}%", "of its check-ins happen after 10 at night",
       "#1b1442", "#ffffff", "#6c5ce7"),
      ("The Weekend Warrior", "weekend_warrior", "{:.2f}×", "as busy on a weekend day as on a weekday",
       "#f47230", "#14161a", "#ffd166"),
      ("The 9-to-5", "nine_to_five", "{:.2f}×", "as busy on a weekend day as on a weekday",
       "#006b12", "#ffffff", "#2fbf4a"),
      ("The One-Hour Wonder", "one_hour_wonder", "{:.1f}%", "of weekday check-ins land in a single hour: {h:02d}:00",
       "#c81e2b", "#ffffff", "#ff7a7a")]
awards = []
for title, key, fmt, cap, bg, fg, ac in AW:
    win, run = T[key]
    awards.append({"title": title, "value": win[1], "fmt": fmt[-1], "decimals": 2 if "2f" in fmt else 1,
                   "caption": cap.format(h=win[2]) if key == "one_hour_wonder" else cap,
                   "station": win[0], "now": NOW.get(win[0]),
                   "runner": f"{run[0]} ({fmt.format(run[1])})", "bg": bg, "fg": fg, "accent": ac})

DATA = {
    "official": {"months": O["months"], "ytd": O["ytd_riders"], "yoy": O["yoy_pct"], "red": O["red_pct"],
                 "green": O["green_pct"],
                 "top5": [{"station": s, "riders": int(n), "share": sh} for _, s, n, sh, _ in O["top10"][:5]]},
    "tap": {"days": T["days"], "first": T["first_day"], "last": T["last_day"], "avg_wd": T["avg_weekday"],
            "avg_we": T["avg_weekend_day"], "am": T["am_rush_07_10"],
            "hourly": {"Weekday": shares(hr, WD), "Weekend": shares(hr, WE)}},
    "awards": awards, "stations": stations,
    "dq": {"rows_read": N["dq"][0][1], "kept": N["dq"][-1][1]},
    "repo": REPO_URL,
}
tpl = (ROOT / "scripts" / "templates" / "rewind.html").read_text(encoding="utf-8")
html = tpl.replace("/*DATA*/null", json.dumps(DATA, ensure_ascii=False).replace("Burjuman", "BurJuman").replace("Khalifa/ Dubai", "Khalifa/Dubai"))
out = ROOT / "docs" / "index.html"
out.write_text(html, encoding="utf-8")

# Link-preview image (1200x627) for LinkedIn and other sites: the first four Rewind cards on the page background
from PIL import Image  # noqa: E402
cards = sorted((ROOT / "output" / "rewind_cards").glob("0[1-4]_*.png"))
prev = Image.new("RGB", (1200, 627), "#0d0f14")
w, h, gap = 270, 337, 20
x0 = (1200 - 4 * w - 3 * gap) // 2
for i, c in enumerate(cards):
    x, y = x0 + i * (w + gap), (627 - h) // 2
    prev.paste("#3a4050", (x - 2, y - 2, x + w + 2, y + h + 2))  # thin frame so the cards stand apart
    prev.paste(Image.open(c).convert("RGB").resize((w, h), Image.LANCZOS), (x, y))
prev.save(ROOT / "docs" / "preview.png")
print("wrote docs/preview.png")
print("wrote", out.relative_to(ROOT), f"({len(stations)} stations)")
