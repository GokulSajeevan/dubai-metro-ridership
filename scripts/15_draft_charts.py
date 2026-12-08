"""Draft graphics for review -> output/drafts/*.png. Every number is read from data/processed/2026/ or the numbers JSON.

Run from the repo root:  python scripts/15_draft_charts.py
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
P, OUT = ROOT / "data" / "processed" / "2026", ROOT / "output" / "drafts"
OUT.mkdir(parents=True, exist_ok=True)
N = json.loads((ROOT / "output" / "rewind_2026_numbers.json").read_text(encoding="utf-8"))
T = N["tap"]

BLUE, ORANGE, RED, GREEN, GREY = "#257de0", "#f47230", "#ec4647", "#008a17", "#9aa0a6"
INK, INK2, GRID, BG = "#1f2328", "#5f6368", "#e8eaed", "#ffffff"
DISCLAIMER = "Independent analysis. Not affiliated with or endorsed by RTA, DDSE, Digital Dubai or the Dubai Government."
SRC_TAP = (f"Source: RTA Dubai Metro Ridership open data via data.dubai, {T['days']} complete days "
           f"({T['first_day']} to {T['last_day']}), de-duplicated check-ins.")
SRC_OFF = "Source: DDSE monthly Metro ridership by station (data source RTA) via data.dubai."
# Tap data still uses older station names; paired by line and volume in scripts/14_august_check.py (not an official list)
NOW = {"Al Khail": "Al Fardan Exchange", "Etisalat": "Etisalat by e&", "GGICO": "Al Garhoud",
       "Jabal Ali": "National Paints", "Mashreq": "Insurance Market", "UAE Exchange": "Life Pharmacy"}

plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11, "text.color": INK, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": GRID, "figure.facecolor": BG})


def frame(title, subtitle, source, size=(10, 6)):
    fig, ax = plt.subplots(figsize=size, dpi=150)
    fig.subplots_adjust(left=0.08, right=0.96, top=0.80, bottom=0.17)
    fig.text(0.08, 0.93, title, fontsize=17, fontweight="bold")
    fig.text(0.08, 0.87, subtitle, fontsize=11.5, color=INK2)
    fig.text(0.08, 0.05, source, fontsize=8, color=INK2)
    fig.text(0.08, 0.02, DISCLAIMER, fontsize=8, color=INK2)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    return fig, ax


def save(fig, name):
    fig.savefig(OUT / name, facecolor=BG)
    plt.close(fig)
    print("wrote", name)


def shares(df):
    return df.pivot_table(index="hour", columns="day_type", values="checkins", aggfunc="sum").fillna(0) \
        .pipe(lambda d: d / d.sum() * 100).reindex(range(24), fill_value=0)


WD, WE = "Weekday (Mon-Fri)", "Weekend (Sat-Sun)"
HOURS = [f"{h:02d}" for h in range(24)]

# 1. Hourly profile, weekday vs weekend
s = shares(pd.read_csv(P / "tap_hourly.csv"))
am_wd, am_we = T["am_rush_07_10"]
fig, ax = frame("18:00 is Dubai Metro's busiest hour, every day",
                f"Share of each day's check-ins by hour. The morning rush (07:00–09:59) is {am_wd}% of weekday "
                f"check-ins vs {am_we}% at weekends.", SRC_TAP)
ax.axvspan(6.5, 9.5, color="#f1f3f4", zorder=0)
for col, c, lab in ((WD, BLUE, "Weekday (Mon–Fri)"), (WE, ORANGE, "Weekend (Sat–Sun)")):
    ax.plot(range(24), s[col], color=c, linewidth=2, label=lab)
    pk = s[col].idxmax()
    ax.plot(pk, s[col].max(), "o", color=c, markersize=8, markeredgecolor=BG, markeredgewidth=2)
    ax.annotate(f"{s[col].max():.1f}% at {pk:02d}:00", (pk, s[col].max()), xytext=(10, 4) if col == WD else (55, 4), ha="left",
                textcoords="offset points", fontsize=10, color=INK)
ax.text(8, ax.get_ylim()[1] * 0.97, "Morning rush", ha="center", va="top", fontsize=9, color=INK2)
ax.set_xticks(range(0, 24, 2), HOURS[::2])
ax.set_xlabel("Hour of day")
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
ax.legend(frameon=False, loc="upper left")
save(fig, "01_hourly_weekday_weekend.png")

# 2. Monthly trips 2025 vs 2026 (numbers only, no cause)
m = pd.read_csv(P / "official_monthly_by_year.csv")
fig, ax = frame("2026 started above 2025, then fell from March",
                "Dubai Metro boarding trips per month (millions). 2026 data available to August.", SRC_OFF)
ax.plot(m.month, m.y2025 / 1e6, color=GREY, linewidth=2, label="2025")
m26 = m.dropna(subset=["y2026"])
ax.plot(m26.month, m26.y2026 / 1e6, color=BLUE, linewidth=2, marker="o", markersize=6, label="2026")
for mm in (1, 3, 8):
    row = m26[m26.month == mm].iloc[0]
    ax.annotate(f"{row.pct_2026_vs_2025:+.1f}%", (mm, row.y2026 / 1e6), xytext=(0, -18 if mm != 1 else 10),
                textcoords="offset points", ha="center", fontsize=10, color=INK)
ax.set_xticks(m.month, [n[:3] for n in m.month_name])
ax.set_ylim(15, 30)
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}M")
ax.legend(frameon=False, loc="upper right", ncol=2)
fig.text(0.08, 0.83, "Labels: change vs the same month of 2025.", fontsize=9.5, color=INK2)
save(fig, "02_monthly_2025_vs_2026.png")

# 3. Top 10 stations
st = pd.read_csv(P / "official_station_ytd_2026.csv").head(10).iloc[::-1]
fig, ax = frame(f"{st.station.iloc[-1]} is the busiest Metro station of 2026",
                f"Boarding trips, {N['official']['months']}, both lines combined (millions).", SRC_OFF, size=(10, 6.5))
ax.grid(axis="y", visible=False)
ax.grid(axis="x", color=GRID, linewidth=0.8)
fig.subplots_adjust(left=0.25)
bars = ax.barh(st.station, st.ytd_2026 / 1e6, color=BLUE, height=0.6)
ax.bar_label(bars, labels=[f"{v / 1e6:.1f}M" for v in st.ytd_2026], padding=4, fontsize=10, color=INK)
ax.spines["left"].set_visible(False)
ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}M")
save(fig, "03_top10_stations.png")

# 4. Red vs Green weekday profile
hl = pd.read_csv(P / "tap_hourly_line.csv")
fig, ax = frame("Both lines peak at 18:00; the Red Line's peak is sharper",
                "Share of weekday check-ins by hour, per line.", SRC_TAP)
for ln, c in (("Red Line", RED), ("Green Line", GREEN)):
    sl = shares(hl[hl.line == ln])[WD]
    ax.plot(range(24), sl, color=c, linewidth=2, label=f"{ln} ({T['line_split_pct'][ln]}% of check-ins)")
    ax.annotate(f"{sl.max():.1f}%", (sl.idxmax(), sl.max()), xytext=(8, 0) if ln == "Red Line" else (-10, -4),
                textcoords="offset points", fontsize=10, color=INK, ha="left" if ln == "Red Line" else "right")
ax.set_xticks(range(0, 24, 2), HOURS[::2])
ax.set_xlabel("Hour of day")
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
ax.legend(frameon=False, loc="upper left")
save(fig, "04_red_vs_green_weekday.png")

# 5. Award cards (square, carousel-ready)
AWARDS = [("Early bird", "early_bird", "{:.1f}% of check-ins before 07:00"),
          ("Night owl", "night_owl", "{:.1f}% of check-ins from 22:00"),
          ("Weekend warrior", "weekend_warrior", "{:.2f}× as many check-ins per weekend day as per weekday"),
          ("9-to-5", "nine_to_five", "only {:.2f}× as busy at weekends as on weekdays"),
          ("One-hour wonder", "one_hour_wonder", "{:.1f}% of weekday check-ins in a single hour")]
renamed = False
for i, (title, key, fmt) in enumerate(AWARDS, start=1):
    win, run = T[key]
    name = win[0] + (f"\n(now {NOW[win[0]]}*)" if win[0] in NOW else "")
    renamed |= win[0] in NOW
    detail = fmt.format(win[1]) + (f" ({win[2]:02d}:00)" if key == "one_hour_wonder" else "")
    fig = plt.figure(figsize=(6, 6), dpi=180)
    fig.text(0.08, 0.90, "DUBAI METRO REWIND 2026", fontsize=10, color=INK2, fontweight="bold")
    fig.text(0.08, 0.80, title, fontsize=26, fontweight="bold", color=BLUE)
    fig.text(0.08, 0.56, name, fontsize=24, fontweight="bold", va="center", linespacing=1.3)
    fig.text(0.08, 0.38, detail, fontsize=13, color=INK, wrap=True)
    fig.text(0.08, 0.28, f"Runner-up: {run[0]} ({fmt.format(run[1]).split(' ')[0]})", fontsize=11, color=INK2)
    note = "* Tap data uses the older name; current name matched by line and volume.\n" if win[0] in NOW else ""
    fig.text(0.08, 0.05, note + f"Open RTA tap data, {T['days']} days, Aug–Nov 2026. Stations with ≥ 20,000 check-ins.\n"
             "Independent analysis, not endorsed by RTA.", fontsize=7.5, color=INK2, linespacing=1.4)
    fig.savefig(OUT / f"05_award_{i}_{key}.png", facecolor=BG)
    plt.close(fig)
    print("wrote", f"05_award_{i}_{key}.png")

# 6. Risers and fallers vs 2025
st = pd.read_csv(P / "official_station_ytd_2026.csv")
mv = pd.concat([st.nsmallest(3, "yoy_pct"), st.nlargest(3, "yoy_pct")]).sort_values("yoy_pct")
fig, ax = frame("Biggest movers vs 2025",
                f"Change in boarding trips, {N['official']['months']} vs the same months of 2025.", SRC_OFF)
ax.grid(axis="y", visible=False)
ax.grid(axis="x", color=GRID, linewidth=0.8)
fig.subplots_adjust(left=0.25)
bars = ax.barh(mv.station, mv.yoy_pct, color=[ORANGE if v < 0 else BLUE for v in mv.yoy_pct], height=0.6)
ax.bar_label(bars, labels=[f"{v:+.1f}%" for v in mv.yoy_pct], padding=4, fontsize=10, color=INK)
ax.axvline(0, color=INK2, linewidth=0.8)
ax.spines["left"].set_visible(False)
ax.set_xlim(mv.yoy_pct.min() - 6, mv.yoy_pct.max() + 6)
ax.xaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%")
save(fig, "06_movers_vs_2025.png")

# 7. Headline card
O = N["official"]
fig = plt.figure(figsize=(6, 6), dpi=180)
fig.text(0.08, 0.90, "DUBAI METRO REWIND 2026", fontsize=10, color=INK2, fontweight="bold")
fig.text(0.08, 0.62, f"{O['ytd_riders']:,}", fontsize=40, fontweight="bold", color=BLUE)
fig.text(0.08, 0.53, f"Metro boarding trips, {O['months']}", fontsize=15)
fig.text(0.08, 0.40, f"{O['yoy_pct']:+}% vs the same months of 2025\nRed Line {O['red_pct']}% · Green Line {O['green_pct']}%",
         fontsize=12.5, color=INK2, linespacing=1.6)
fig.text(0.08, 0.05, "DDSE monthly ridership (data source RTA) via data.dubai.\nIndependent analysis, not endorsed by RTA.",
         fontsize=7.5, color=INK2, linespacing=1.4)
fig.savefig(OUT / "07_headline_card.png", facecolor=BG)
plt.close(fig)
print("wrote 07_headline_card.png")
