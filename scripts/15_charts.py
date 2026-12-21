"""Analysis charts for the README -> output/charts/*.png (dark style, matching the Rewind cards).

Every number is read from data/processed/2026/ or output/rewind_2026_numbers.json.
Colours were checked for colour-blind separation and contrast on the dark background; series are also
labelled directly, so no chart relies on colour alone.
Run from the repo root:  python scripts/15_charts.py
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
P, OUT = ROOT / "data" / "processed" / "2026", ROOT / "output" / "charts"
OUT.mkdir(parents=True, exist_ok=True)
N = json.loads((ROOT / "output" / "rewind_2026_numbers.json").read_text(encoding="utf-8"))
T, O = N["tap"], N["official"]

BG, INK, INK2, GRID = "#0d0f14", "#f0e9dc", "#a8a49c", "#262a33"
BLUE, ORANGE, RED, GREEN, CONTEXT = "#3d7bff", "#d4862a", "#c4303b", "#34b07a", "#7d828c"
FONTS = Path("C:/Windows/Fonts")
HEAD = fm.FontProperties(fname=FONTS / "bahnschrift.ttf") if (FONTS / "bahnschrift.ttf").exists() else None
REPO_URL = "github.com/GokulSajeevan/dubai-metro-ridership"
DISCLAIMER = "Independent analysis. Not affiliated with or endorsed by RTA, DDSE, Digital Dubai or the Dubai Government."
SRC_TAP = (f"Source: RTA Dubai Metro Ridership open data via data.dubai, {T['days']} complete days "
           f"({T['first_day']} to {T['last_day']}), de-duplicated check-ins.")
SRC_OFF = "Source: DDSE monthly Metro ridership by station (data source RTA) via data.dubai."
NOW = {"Al Khail": "Al Fardan Exchange", "GGICO": "Al Garhoud", "Jabal Ali": "National Paints", "UAE Exchange": "Life Pharmacy"}

plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11, "text.color": INK, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": GRID, "figure.facecolor": BG,
                     "axes.facecolor": BG, "legend.labelcolor": INK})

# Display spelling: the source files write "Burjuman" and "Burj Khalifa/ Dubai Mall"
def tidy(s):
    return s.replace("Burjuman", "BurJuman").replace("Khalifa/ Dubai", "Khalifa/Dubai")


def frame(title, subtitle, source, size=(10.8, 6.6)):
    fig, ax = plt.subplots(figsize=size, dpi=150)
    fig.subplots_adjust(left=0.08, right=0.95, top=0.76, bottom=0.17)
    fig.text(0.08, 0.935, "DUBAI METRO REWIND · 2026 SO FAR", fontsize=9, color=BLUE, fontweight="bold")
    fig.text(0.08, 0.865, title.upper(), color=INK, fontproperties=HEAD, size=21, fontweight="bold")
    fig.text(0.08, 0.815, subtitle, fontsize=11, color=INK2)
    fig.text(0.08, 0.075, source, fontsize=8, color=INK2)
    fig.text(0.08, 0.05, DISCLAIMER, fontsize=8, color=INK2)
    fig.text(0.08, 0.022, REPO_URL, fontsize=8, color=INK, fontweight="bold")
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
fig, ax = frame("18:00 is the busiest hour, every day",
                f"Share of each day's check-ins by hour. The morning rush (07:00–09:59) is {am_wd}% of weekday "
                f"check-ins vs {am_we}% at weekends.", SRC_TAP)
ax.axvspan(6.5, 9.5, color="#161a22", zorder=0)
ax.text(8, 0.3, "MORNING RUSH", ha="center", fontsize=8.5, color=INK2)
for col, c, lab in ((WD, BLUE, "Weekday (Mon–Fri)"), (WE, ORANGE, "Weekend (Sat–Sun)")):
    ax.plot(range(24), s[col], color=c, linewidth=2, label=lab)
    pk = s[col].idxmax()
    ax.plot(pk, s[col].max(), "o", color=c, markersize=8, markeredgecolor=BG, markeredgewidth=2)
    if col == WD:
        ax.annotate(f"Weekday {s[col].max():.1f}% at {pk:02d}:00", (pk, s[col].max()), xytext=(10, 2),
                    textcoords="offset points", fontsize=10, color=INK)
    else:
        ax.annotate(f"Weekend {s[col].max():.1f}% at {pk:02d}:00", (pk, s[col].max()), xytext=(19.6, 9.2),
                    fontsize=10, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, linewidth=0.8))
ax.set_xticks(range(0, 24, 2), HOURS[::2])
ax.set_xlabel("Hour of day")
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
ax.legend(frameon=False, loc="upper left")
save(fig, "01_hourly_weekday_weekend.png")

# 2. Monthly trips 2024, 2025, 2026 (numbers only, no cause)
m = pd.read_csv(P / "official_monthly_by_year.csv")
m26 = m.dropna(subset=["y2026"])
fig, ax = frame("2026 started above 2025, then fell below it from March",
                "Dubai Metro boarding trips per month (millions). 2026 data available to August. "
                "Labels: change vs the same month of 2025.", SRC_OFF)
ax.plot(m.month, m.y2024 / 1e6, color=CONTEXT, linewidth=1.6, label="2024")
ax.plot(m.month, m.y2025 / 1e6, color=ORANGE, linewidth=2, label="2025")
ax.plot(m26.month, m26.y2026 / 1e6, color=BLUE, linewidth=2.4, marker="o", markersize=7, markeredgecolor=BG, label="2026")
for _, row in m26.iterrows():
    ax.annotate(f"{row.pct_2026_vs_2025:+.1f}%", (row.month, row.y2026 / 1e6), xytext=(0, 11 if row.month in (1, 2, 4) else -19),
                textcoords="offset points", ha="center", fontsize=9, color=INK)
ax.set_xticks(m.month, [n[:3] for n in m.month_name])
ax.set_ylim(15, 30)
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}M")
ax.legend(frameon=False, loc="upper right", ncol=3)
save(fig, "02_monthly_2024_2025_2026.png")

# 3. Top 10 stations
st = pd.read_csv(P / "official_station_ytd_2026.csv").head(10).iloc[::-1]
fig, ax = frame(f"{tidy(st.station.iloc[-1])} is the busiest station of 2026",
                "Boarding trips, Jan–Aug 2026, both lines combined (millions).", SRC_OFF)
ax.grid(axis="y", visible=False)
ax.grid(axis="x", color=GRID, linewidth=0.8)
fig.subplots_adjust(left=0.25)
bars = ax.barh(st.station.map(tidy), st.ytd_2026 / 1e6, color=BLUE, height=0.62)
ax.bar_label(bars, labels=[f"{v / 1e6:.1f}M" for v in st.ytd_2026], padding=5, fontsize=10, color=INK)
ax.tick_params(axis="y", colors=INK, labelsize=11)
ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}M")
save(fig, "03_top10_stations.png")

# 4. Red vs Green weekday profile
hl = pd.read_csv(P / "tap_hourly_line.csv")
fig, ax = frame("Both lines peak at 18:00; the Red Line's peak is sharper",
                "Share of weekday check-ins by hour, per line.", SRC_TAP)
for ln, c, ls in (("Red Line", RED, "-"), ("Green Line", GREEN, "--")):
    sl = shares(hl[hl.line == ln])[WD]
    ax.plot(range(24), sl, color=c, linewidth=2.2, linestyle=ls, label=f"{ln} ({T['line_split_pct'][ln]}% of check-ins)")
    ax.annotate(f"{ln} {sl.max():.1f}%", (sl.idxmax(), sl.max()), xytext=(10, 0) if ln == "Red Line" else (-12, -6),
                textcoords="offset points", fontsize=10, color=INK, ha="left" if ln == "Red Line" else "right")
ax.set_xticks(range(0, 24, 2), HOURS[::2])
ax.set_xlabel("Hour of day")
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
ax.legend(frameon=False, loc="upper left")
save(fig, "04_red_vs_green_weekday.png")

# 5. Station personalities: each winner vs the network
hs = pd.read_csv(P / "tap_hourly_station.csv")
pers = pd.read_csv(P / "tap_station_personality.csv").set_index("station")


def hourly(df, wd=False):
    if wd:
        df = df[df.day_type.str.startswith("Weekday")]
    h = df.groupby("hour").checkins.sum().reindex(range(24), fill_value=0)
    return h / h.sum() * 100


NET, NET_WD = hourly(hs), hourly(hs, wd=True)
net_ratio = T["avg_weekend_day"] / T["avg_weekday"]
rows = []
w = T["early_bird"][0]
rows.append(("Early Bird", w[0], w[1] / NET[:7].sum(), f"{w[1]}% before 07:00 vs {NET[:7].sum():.1f}%"))
w = T["night_owl"][0]
rows.append(("Night Owl", w[0], w[1] / NET[22:].sum(), f"{w[1]}% from 22:00 vs {NET[22:].sum():.1f}%"))
w = T["weekend_warrior"][0]
rows.append(("Weekend Warrior", w[0], w[1] / net_ratio, f"weekend ÷ weekday {w[1]:.2f}× vs {net_ratio:.2f}×"))
w = T["nine_to_five"][0]
rows.append(("9-to-5", w[0], w[1] / net_ratio, f"weekend ÷ weekday {w[1]:.2f}× vs {net_ratio:.2f}×"))
w = T["one_hour_wonder"][0]
rows.append(("One-Hour Wonder", w[0], w[1] / NET_WD.max(), f"{w[1]}% of weekday check-ins in one hour vs {NET_WD.max():.1f}%"))
rows = rows[::-1]
fig, ax = frame("How far each station award winner is from the network",
                "Winner's value divided by the whole network's value. 1× = same as the network.", SRC_TAP)
ax.grid(axis="y", visible=False)
ax.grid(axis="x", color=GRID, linewidth=0.8)
fig.subplots_adjust(left=0.30, right=0.92)
labels = [f"{a}\n{tidy(b)}{'*' if b in NOW else ''}" for a, b, _, _ in rows]
vals = [r[2] for r in rows]
bars = ax.barh(labels, vals, color=[BLUE if v >= 1 else ORANGE for v in vals], height=0.6)
ax.axvline(1, color=INK, linewidth=1.2)
ax.text(1, len(rows) - 0.35, " network = 1×", fontsize=9, color=INK, va="bottom")
for b, (_, _, v, txt) in zip(bars, rows):
    ax.text(max(b.get_width(), 1) + 0.04, b.get_y() + b.get_height() / 2, f"{v:.1f}×   {txt}", va="center", fontsize=9.5, color=INK)
ax.set_xlim(0, max(vals) + 1.6)
ax.tick_params(axis="y", colors=INK, labelsize=10.5)
ax.xaxis.set_major_formatter(lambda v, _: f"{v:.1f}×")
fig.text(0.30, 0.115, "* Older name in the tap data: Jabal Ali is now National Paints, UAE Exchange is now Life Pharmacy "
         "(matched by line and volume).", fontsize=8, color=INK2)
save(fig, "05_station_awards_vs_network.png")

# 6. Risers and fallers vs 2025
st = pd.read_csv(P / "official_station_ytd_2026.csv")
mv = pd.concat([st.nsmallest(3, "yoy_pct"), st.nlargest(3, "yoy_pct")]).sort_values("yoy_pct")
fig, ax = frame("Biggest movers vs 2025",
                "Change in boarding trips, Jan–Aug 2026 vs the same months of 2025. Three biggest rises and falls.", SRC_OFF)
ax.grid(axis="y", visible=False)
ax.grid(axis="x", color=GRID, linewidth=0.8)
fig.subplots_adjust(left=0.25)
bars = ax.barh(mv.station.map(tidy), mv.yoy_pct, color=[ORANGE if v < 0 else BLUE for v in mv.yoy_pct], height=0.6)
ax.bar_label(bars, labels=[f"{v:+.1f}%" for v in mv.yoy_pct], padding=5, fontsize=10, color=INK)
ax.axvline(0, color=INK2, linewidth=0.8)
ax.set_xlim(mv.yoy_pct.min() - 7, mv.yoy_pct.max() + 7)
ax.tick_params(axis="y", colors=INK, labelsize=11)
ax.xaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%")
save(fig, "06_movers_vs_2025.png")

# 7. Data cleaning: rows left after each step
names = {"rows_read": "Rows read (split files)", "drop_old_july_copy": "Old July re-copy removed",
         "keep_check_in": "Check-outs removed", "drop_missing_or_bad": "Bad / cut-off rows removed",
         "deduplicate": "Duplicate chunks removed", "drop_partial_days": "Partial days removed"}
dq = N["dq"][::-1]
fig, ax = frame(f"{dq[-1][1] / 1e6:.0f}M raw tap rows in, {dq[0][1] / 1e6:.1f}M clean check-ins out",
                "Rows left after each cleaning step (millions). Details in DATA_QUALITY.md.", SRC_TAP)
ax.grid(axis="y", visible=False)
ax.grid(axis="x", color=GRID, linewidth=0.8)
fig.subplots_adjust(left=0.27)
labels = [names[r[0]] for r in dq]
bars = ax.barh(labels, [r[1] / 1e6 for r in dq], color=[BLUE] + [CONTEXT] * (len(dq) - 2) + [CONTEXT], height=0.6)
for b, r in zip(bars, dq):
    drop = f"   −{int(r[2]):,}" if r[2] not in ("", None) and r[2] == r[2] else ""
    ax.text(b.get_width() + 1.2, b.get_y() + b.get_height() / 2, f"{r[1]:,}{drop}", va="center", fontsize=9.5, color=INK)
ax.set_xlim(0, dq[-1][1] / 1e6 * 1.35)
ax.tick_params(axis="y", colors=INK, labelsize=10.5)
ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}M")
save(fig, "07_data_cleaning_steps.png")
