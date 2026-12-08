"""Render 'Dubai Metro Rewind 2026' as 1080x1350 PNG cards + one PDF (LinkedIn carousel).

Reads output/rewind_stats.json (from 04_rewind_stats.py). Every number on a card comes from that file.
Run from the repo root:  python scripts/05_rewind_cards.py
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "rewind"
OUT.mkdir(parents=True, exist_ok=True)
S = json.loads((ROOT / "output" / "rewind_stats.json").read_text(encoding="utf-8"))
M = S["meta"]

BG = "#0f1226"; INK = "#ffffff"; INK2 = "#b9bdd6"
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, VIOLET = "#338ced", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#9887ef"
plt.rcParams.update({"font.family": "Segoe UI"})
FOOT = f"Sample of RTA open data (Dubai Pulse). Shares & ranks, not totals."


def card(accent, kicker, n=None):
    fig = plt.figure(figsize=(10.8, 13.5), dpi=100, facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0.985), 1, 0.015, color=accent))
    ax.text(0.07, 0.92, kicker.upper(), color=accent, fontsize=26, fontweight="bold")
    foot = FOOT + (f"  n = {n:,} check-ins." if n else "")
    ax.text(0.07, 0.04, foot, color=INK2, fontsize=14)
    ax.text(0.93, 0.04, "#MetroRewind", color=accent, fontsize=14, ha="right", fontweight="bold")
    return fig, ax


def big_stat(accent, kicker, station, value, label, sub, n):
    fig, ax = card(accent, kicker, n)
    ax.text(0.07, 0.70, station, color=INK, fontsize=64 if len(station) < 16 else 46, fontweight="bold", va="center", wrap=True)
    ax.text(0.07, 0.50, value, color=accent, fontsize=150, fontweight="bold", va="center")
    ax.text(0.07, 0.36, label, color=INK, fontsize=32, va="center")
    ax.text(0.07, 0.24, sub, color=INK2, fontsize=24, va="center")
    return fig


def ranked(accent, kicker, title, rows, note):
    fig, ax = card(accent, kicker)
    ax.text(0.07, 0.85, title, color=INK, fontsize=44, fontweight="bold")
    vmax = max(r["pct"] for r in S["top10"])
    for i, r in enumerate(rows):
        y = 0.76 - i * 0.063
        ax.text(0.07, y, f"{r['rank']}", color=accent, fontsize=30, fontweight="bold", va="center")
        ax.text(0.17, y + 0.012, r["station"], color=INK, fontsize=26, va="center")
        ax.add_patch(plt.Rectangle((0.17, y - 0.022), 0.62 * r["pct"] / vmax, 0.012, color=accent))
        ax.text(0.93, y, f"{r['pct']:.2f}%", color=INK, fontsize=24, ha="right", va="center")
    ax.text(0.07, 0.10, note, color=INK2, fontsize=18)
    return fig


cards = []

fig, ax = card(BLUE, "Dubai Metro")
ax.text(0.07, 0.68, "Rewind\n2026", color=INK, fontsize=130, fontweight="bold", va="center", linespacing=0.9)
ax.text(0.07, 0.42, "What 6.29M tap records say\nabout how Dubai rides the Metro",
        color=INK2, fontsize=34, va="center")
ax.text(0.07, 0.25, "Swipe  →", color=BLUE, fontsize=40, fontweight="bold")
ax.text(0.07, 0.10, f"Rows in 6 of the export files. Station ranks: {M['h1']}. Hours: {M['window']}.",
        color=INK2, fontsize=16)
cards.append(("01_cover", fig))

cards.append(("02_top10", ranked(ORANGE, "Your top stations", "Top 10 busiest", S["top10"],
                                 f"Share of all station check-ins, {M['h1']} sample ({M['h1_checkins']:,} check-ins).")))
cards.append(("03_bottom10", ranked(AQUA, "The deep cuts", "Top 10 quietest", S["bottom10"],
                                    f"Same {M['h1']} sample. Bars share the busiest card's scale, so they look tiny.")))

L = S["top_line"]
fig, ax = card(MAGENTA, "Your top genre")
ax.text(0.07, 0.72, L["line"], color=INK, fontsize=96, fontweight="bold", va="center")
ax.text(0.07, 0.52, f"{L['pct']:.0f}%", color=MAGENTA, fontsize=170, fontweight="bold", va="center")
ax.text(0.07, 0.38, "of timed check-ins", color=INK, fontsize=32, va="center")
ax.text(0.07, 0.30, f"Green Line: {L['other_pct']:.0f}%", color=INK2, fontsize=28, va="center")
ax.add_patch(plt.Rectangle((0.07, 0.17), 0.86 * L["pct"] / 100, 0.04, color=MAGENTA))
ax.add_patch(plt.Rectangle((0.07 + 0.86 * L["pct"] / 100 + 0.006, 0.17), 0.86 * L["other_pct"] / 100 - 0.006, 0.04, color=AQUA))
cards.append(("04_top_line", fig))

H, R = S["top_hour"], S["rush"]
fig, ax = card(YELLOW, "Your #1 hour")
ax.text(0.07, 0.68, f"{H['hour']:02d}:00", color=YELLOW, fontsize=190, fontweight="bold", va="center")
ax.text(0.07, 0.52, f"{H['pct']}% of all timed check-ins\nstart in this one hour", color=INK, fontsize=34, va="center")
ax.text(0.07, 0.33, f"But mornings are a weekday thing:\n07:00-09:59 = {R['wd_am']}% of weekday check-ins\nvs {R['we_am']}% at weekends",
        color=INK2, fontsize=28, va="center")
cards.append(("05_top_hour", fig))

E = S["early_bird"]
cards.append(("06_early_bird", big_stat(ORANGE, "The early bird", E["station"], f"{E['pct']}%", E["label"],
                                        f"Runner-up: {E['runner_up']} ({E['runner_up_pct']}%)", E["n"])))
N = S["night_owl"]
cards.append(("07_night_owl", big_stat(VIOLET, "The night owl", N["station"], f"{N['pct']}%", N["label"],
                                       f"Runner-up: {N['runner_up']} ({N['runner_up_pct']}%)", N["n"])))
W = S["weekend_warrior"]
cards.append(("08_weekend_warrior", big_stat(AQUA, "The weekend warrior", W["station"], f"{W['index']:.2f}x", W["label"],
                                             f"Runner-up: {W['runner_up']} ({W['runner_up_index']:.2f}x)", W["n"])))
T = S["nine_to_five"]
cards.append(("09_one_hour_wonder", big_stat(MAGENTA, "The one-hour wonder", T["station"], f"{T['pct']}%",
                                             f"{T['label']} ({T['hour']:02d}:00)", "The sharpest single-hour spike of any station",
                                             T["n"])))

D, Z = S["top_weekday"], S["top_zone"]
fig, ax = card(BLUE, "Bonus tracks")
ax.text(0.07, 0.78, "Busiest day", color=INK2, fontsize=30)
ax.text(0.07, 0.70, f"{D['day']}s", color=INK, fontsize=90, fontweight="bold", va="center")
ax.text(0.07, 0.61, f"{D['pct_above_lowest']:.0f}% more check-ins per day than {D['lowest_day']}s\n(only {D['n_days']} {D['day']}s in the sample, so take it lightly)",
        color=INK2, fontsize=24, va="center")
ax.text(0.07, 0.45, "Busiest fare zone", color=INK2, fontsize=30)
ax.text(0.07, 0.37, Z["zone"], color=INK, fontsize=90, fontweight="bold", va="center")
ax.text(0.07, 0.29, f"{Z['pct']}% of timed check-ins", color=INK2, fontsize=24, va="center")
cards.append(("10_bonus", fig))

fig, ax = card(ORANGE, "How this was made")
lines = [
    "Data: RTA metro ridership open data, Dubai Pulse",
    "6 export files, 6.29M tap records, DuckDB + Python",
    f"Peak-hour cards: {M['timed_checkins']:,} check-ins, {M['days_used']} days,",
    f"   {M['window']} (only recent period with real times)",
    f"Station ranks: {M['h1_checkins']:,} check-ins, {M['h1']}",
    f"Personality cards: stations with ≥ {M['min_n']} check-ins",
    "All figures are sample shares & ranks, not totals",
    "",
    "Independent analysis. Not affiliated with or",
    "endorsed by RTA, Dubai Pulse or the Dubai Government.",
    "",
    "Gokul Sajeevan  ·  full method on GitHub",
]
for i, l in enumerate(lines):
    ax.text(0.07, 0.82 - i * 0.055, l, color=INK if i < 7 else INK2, fontsize=26, va="center")
cards.append(("11_method", fig))

with PdfPages(OUT / "metro_rewind_2026_carousel.pdf") as pdf:
    for name, f in cards:
        f.savefig(OUT / f"{name}.png", facecolor=BG)
        pdf.savefig(f, facecolor=BG)
        plt.close(f)
print(f"{len(cards)} cards ->", OUT)
