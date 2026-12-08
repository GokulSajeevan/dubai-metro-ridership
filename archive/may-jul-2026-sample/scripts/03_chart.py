"""Small multiples of hourly check-in profiles for the 8 busiest stations, plus Red vs Green.

Profiles are shares (% of that station's check-ins in that day type falling in each hour),
because each raw part is a thin slice of every day: absolute counts are not daily totals.

Run from the repo root:  python scripts/03_chart.py
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
PROC, OUT = ROOT / "data" / "processed", ROOT / "output"
OUT.mkdir(exist_ok=True)

INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
DAY_STYLE = {"Weekday (Mon-Fri)": ("#257de0", "-"), "Weekend (Sat-Sun)": ("#f47230", "--")}
LINE_STYLE = {"Red Metro Line": ("#ec4647", "-"), "Green Metro Line": ("#008a17", "--")}
HOURS = range(24)

plt.rcParams.update({"font.family": "Segoe UI", "font.size": 9, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})

hs = pd.read_csv(PROC / "hourly_station.csv")
hs["station"] = hs["station"].str.replace(r"\s*Metro Station$", "", regex=True).str.strip()
st = hs.groupby(["station", "day_type", "hour"], as_index=False)["checkins"].sum()
totals = st.groupby("station")["checkins"].sum().sort_values(ascending=False)
top8 = totals.head(8).index.tolist()


def profile(df, keys):
    """% of check-ins per hour within each group, on a full 0-23 hour grid."""
    full = (df.set_index(keys + ["hour"])["checkins"]
              .unstack("hour").reindex(columns=HOURS, fill_value=0).fillna(0))
    return full.div(full.sum(axis=1), axis=0) * 100


prof = profile(st[st["station"].isin(top8)], ["station", "day_type"])
allst = profile(st.groupby(["day_type", "hour"], as_index=False)["checkins"].sum(), ["day_type"])
wd, we = allst.loc["Weekday (Mon-Fri)"], allst.loc["Weekend (Sat-Sun)"]

# ---- key numbers (every figure quoted in the README comes from here) ----
lines = [f"Top 8 stations by timed check-ins in window: " + "; ".join(f"{s} {totals[s]:,}" for s in top8)]
lines.append(f"All stations weekday peak hour: {wd.idxmax():02d}:00 ({wd.max():.1f}% of weekday check-ins)")
lines.append(f"All stations weekend peak hour: {we.idxmax():02d}:00 ({we.max():.1f}% of weekend check-ins)")
lines.append(f"Weekday 07:00-09:59 share: {wd[7:10].sum():.1f}% vs weekend {we[7:10].sum():.1f}%")
lines.append(f"Weekday 17:00-19:59 share: {wd[17:20].sum():.1f}% vs weekend {we[17:20].sum():.1f}%")
for s in top8:
    for d in DAY_STYLE:
        if (s, d) in prof.index:
            p = prof.loc[(s, d)]
            lines.append(f"{s} | {d}: peak {p.idxmax():02d}:00 ({p.max():.1f}%), n={st[(st.station==s)&(st.day_type==d)].checkins.sum():,}")
hl = pd.read_csv(PROC / "hourly_line.csv")
lp = profile(hl, ["line", "day_type"])
for (ln, d), p in lp.iterrows():
    lines.append(f"{ln} | {d}: peak {p.idxmax():02d}:00 ({p.max():.1f}%), n={hl[(hl.line==ln)&(hl.day_type==d)].checkins.sum():,}")
h1 = pd.read_csv(PROC / "station_h1_2026.csv")
h1["station"] = h1["station"].str.replace(r"\s*Metro Station$", "", regex=True).str.strip()
h1i = h1.set_index("station")
bj, un = h1i.loc["BurJuman", "checkins"], h1i.loc["Union", "checkins"]
lines.append(f"H1 2026 sample check-ins (all stations): {h1['checkins'].sum():,}")
lines.append(f"H1 2026 rank: BurJuman #{h1i.loc['BurJuman','rnk']} ({bj:,}, {h1i.loc['BurJuman','pct_share']}%), "
             f"Union #{h1i.loc['Union','rnk']} ({un:,}, {h1i.loc['Union','pct_share']}%)")
lines.append(f"BurJuman/Union ratio: sample {bj/un:.2f} vs published 8.4M/6.5M = {8.4/6.5:.2f}")
dly = pd.read_csv(PROC / "daily_checkins.csv")
lines.append(f"Window dates present: {len(dly)} of 72; excluded partial days: {int(dly.excluded_partial_day.sum())}; "
             f"used: {int((~dly.excluded_partial_day).sum())}")
(OUT / "key_numbers.txt").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))

# ---- figure 1: small multiples ----
peaks = (f"both peak at {wd.idxmax():02d}:00" if wd.idxmax() == we.idxmax()
         else f"peaks at {wd.idxmax():02d}:00 on weekdays, {we.idxmax():02d}:00 at weekends")
headline = (f"The morning rush is a weekday thing: 07:00-09:59 holds {wd[7:10].sum():.0f}% of "
            f"weekday check-ins vs {we[7:10].sum():.0f}% at weekends")
subhead = f"All stations: {peaks}. "
fig, axes = plt.subplots(2, 4, figsize=(13, 6.4), sharex=True, sharey=True)
ymax = prof.max().max() * 1.15
for ax, s in zip(axes.flat, top8):
    for d, (c, ls) in DAY_STYLE.items():
        if (s, d) in prof.index:
            ax.plot(list(HOURS), prof.loc[(s, d)].values, color=c, ls=ls, lw=2)
    ax.set_title(s, loc="left", color=INK, fontsize=10, fontweight="bold")
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xticks([0, 6, 12, 18, 23]); ax.set_xticklabels(["00", "06", "12", "18", "23"])
    ax.set_ylim(0, ymax)
for ax in axes[:, 0]:
    ax.set_ylabel("% of day's check-ins")
for ax in axes[-1]:
    ax.set_xlabel("Hour of check-in")
handles = [plt.Line2D([], [], color=c, ls=ls, lw=2) for c, ls in DAY_STYLE.values()]
fig.legend(handles, DAY_STYLE.keys(), loc="upper right", ncol=2, frameon=False, bbox_to_anchor=(0.99, 0.94))
fig.suptitle(headline, x=0.01, ha="left", fontsize=14, fontweight="bold", color=INK)
fig.text(0.01, 0.905, subhead + "Panels: 8 busiest stations, share of each station's check-ins by hour, "
         "1 May - 11 Jul 2026 (sampled export parts).", ha="left", color=INK2, fontsize=9)
fig.text(0.01, 0.01, "Source: RTA metro ridership open data via Dubai Pulse (Dubai Open Data Licence). "
         "Independent analysis; not affiliated with or endorsed by RTA or Dubai Pulse.", ha="left", color=INK2, fontsize=8)
fig.tight_layout(rect=(0, 0.03, 1, 0.9))
fig.savefig(OUT / "peak_hours_top8.png", dpi=200)

# ---- figure 2: Red vs Green line ----
fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
for ax, d in zip(axes, DAY_STYLE):
    for ln, (c, ls) in LINE_STYLE.items():
        if (ln, d) in lp.index:
            y = lp.loc[(ln, d)]
            ax.plot(list(HOURS), y.values, color=c, ls=ls, lw=2)
            if d == "Weekday (Mon-Fri)":  # weekend peaks coincide; legend covers it
                ax.annotate(ln.replace(" Metro", ""), (y.idxmax(), y.max()), xytext=(4, 4),
                        textcoords="offset points", color=INK, fontsize=8)
    ax.set_title(d, loc="left", color=INK, fontweight="bold")
    ax.grid(axis="y", color=GRID, lw=0.8); ax.spines[["top", "right"]].set_visible(False)
    ax.set_xticks([0, 6, 12, 18, 23]); ax.set_xlabel("Hour of check-in")
axes[0].set_ylabel("% of line's check-ins")
handles = [plt.Line2D([], [], color=c, ls=ls, lw=2) for c, ls in LINE_STYLE.values()]
fig.legend(handles, [k.replace(" Metro", "") for k in LINE_STYLE], loc="upper right", ncol=2, frameon=False)
fig.suptitle("Red vs Green Line: hourly check-in profile, 1 May - 11 Jul 2026", x=0.01, ha="left",
             fontweight="bold", color=INK)
fig.tight_layout(rect=(0, 0, 1, 0.9))
fig.savefig(OUT / "red_vs_green.png", dpi=200)
print("saved ->", OUT)
