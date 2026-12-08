"""Bold 'Rewind' carousel cards (1080x1350, LinkedIn portrait) -> output/rewind_cards/*.png.

Every number is read from output/rewind_2026_numbers.json (built by 12_rewind_numbers.py).
Run from the repo root:  python scripts/16_rewind_cards.py
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "rewind_cards"
OUT.mkdir(parents=True, exist_ok=True)
N = json.loads((ROOT / "output" / "rewind_2026_numbers.json").read_text(encoding="utf-8"))
O, T = N["official"], N["tap"]

FONTS = Path("C:/Windows/Fonts")
BLACK = fm.FontProperties(fname=FONTS / "seguibl.ttf")   # Segoe UI Black
BOLD = fm.FontProperties(fname=FONTS / "segoeuib.ttf")
REG = fm.FontProperties(fname=FONTS / "segoeui.ttf")
W, H, DPI = 1080, 1350, 150
# Tap data still uses older station names; paired by line and volume in scripts/14_august_check.py (not an official list)
NOW = {"Al Khail": "Al Fardan Exchange", "Etisalat": "Etisalat by e&", "GGICO": "Al Garhoud",
       "Jabal Ali": "National Paints", "Mashreq": "Insurance Market", "UAE Exchange": "Life Pharmacy"}
TAP_SRC = f"Open RTA tap data via data.dubai · {T['days']} days, Aug–Nov 2026 · stations with ≥ 20,000 check-ins"
OFF_SRC = "DDSE monthly Metro ridership (data source RTA) via data.dubai"
DISCLAIMER = "Independent analysis. Not affiliated with or endorsed by RTA, DDSE, Digital Dubai or the Dubai Government."


def card(bg, fg, accent, line_y, motif="line"):
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W), ax.set_ylim(0, H), ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0), W, H, color=bg, zorder=0))
    # big off-canvas circle
    ax.add_patch(Circle((W * 0.97, H * 0.93), 270, color=accent, alpha=0.9, zorder=1))
    if motif == "stars":
        for x, y, r in ((700, 470, 5), (860, 420, 3), (980, 500, 4), (780, 560, 3), (930, 600, 5), (640, 400, 3)):
            ax.add_patch(Circle((x, y), r, color=fg, alpha=0.8, zorder=1))
    # metro line motif: thick track with station dots, last one bigger
    ax.plot([-20, W + 20], [line_y, line_y + 140], color=accent, linewidth=22, solid_capstyle="butt", zorder=2)
    for i, x in enumerate((120, 330, 540, 750, 960)):
        y = line_y + 140 * (x + 20) / (W + 40)
        big = i == 3
        ax.add_patch(Circle((x, y), 30 if big else 17, facecolor=bg, edgecolor=fg, linewidth=6 if big else 4, zorder=3))
    return fig, ax


def fit(ax, x, y, s, fp, size, max_w, **kw):
    """Draw text, shrinking the font until it fits max_w pixels."""
    while True:
        t = ax.text(x, y, s, fontproperties=fp, fontsize=size, **kw)
        bb = t.get_window_extent(renderer=ax.figure.canvas.get_renderer())
        if bb.width <= max_w * DPI / 100 * 100 / DPI or size <= 12:
            return t
        t.remove()
        size -= 2


def header(ax, fg, n, total):
    ax.text(70, H - 80, "DUBAI METRO REWIND · 2026 SO FAR", fontproperties=BOLD, fontsize=13, color=fg, va="top")
    ax.text(W - 70, H - 80, f"{n:02d} / {total:02d}", fontproperties=BOLD, fontsize=13, color=fg, va="top", ha="right")


def footer(ax, fg, src):
    ax.text(70, 95, src, fontproperties=REG, fontsize=7.5, color=fg, alpha=0.85)
    ax.text(70, 60, DISCLAIMER, fontproperties=REG, fontsize=7.5, color=fg, alpha=0.85)


def pill(ax, x, y, text, fg, bg, size=26, max_w=940):
    t = fit(ax, x + 34, y, text, BLACK, size, max_w - 68, color=bg, va="center", zorder=6)
    bb = t.get_window_extent(renderer=ax.figure.canvas.get_renderer())
    w, h = bb.width * W / (W / DPI * DPI), bb.height * H / (H / DPI * DPI)
    ax.add_patch(FancyBboxPatch((x, y - h / 2 - 22), w + 68, h + 44, boxstyle="round,pad=0,rounding_size=40",
                                facecolor=fg, edgecolor="none", zorder=5))


AWARDS = [  # title, key, hero format, caption, runner-up format, colours (bg, fg, accent), motif
    ("The Early Bird", "early_bird", "{:.1f}%", "of its check-ins happen\nbefore 7 in the morning", "{:.1f}%",
     ("#ffcf3f", "#14161a", "#f47230"), "line"),
    ("The Night Owl", "night_owl", "{:.1f}%", "of its check-ins happen\nafter 10 at night", "{:.1f}%",
     ("#1b1442", "#ffffff", "#6c5ce7"), "stars"),
    ("The Weekend Warrior", "weekend_warrior", "{:.2f}×", "as busy on a weekend day\nas on a weekday", "{:.2f}×",
     ("#f47230", "#14161a", "#ffd166"), "line"),
    ("The 9-to-5", "nine_to_five", "{:.2f}×", "as busy on a weekend day\nas on a weekday",
     "{:.2f}×", ("#006b12", "#ffffff", "#2fbf4a"), "line"),
    ("The One-Hour Wonder", "one_hour_wonder", "{:.1f}%", "of weekday check-ins land\nin a single hour: {h:02d}:00", "{:.1f}%",
     ("#c81e2b", "#ffffff", "#ff7a7a"), "line"),
]
TOTAL = len(AWARDS) + 2  # headline + awards + closing card
REPO_URL = "github.com/YOUR-USERNAME/dubai-metro-ridership"  # set this to the real repo before posting


def save(fig, name):
    fig.savefig(OUT / name, dpi=DPI)
    plt.close(fig)
    print("wrote", name)


# 01 Headline
bg, fg, ac = "#0b1f3a", "#ffffff", "#257de0"
fig, ax = card(bg, fg, ac, 250)
header(ax, fg, 1, TOTAL)
ax.text(70, 1110, "So far in 2026,\nthe Metro carried", fontproperties=BOLD, fontsize=30, color=fg, va="top", linespacing=1.15)
fit(ax, 62, 790, f"{O['ytd_riders'] / 1e6:.0f}M", BLACK, 150, 940, color="#ffcf3f", va="center")
ax.text(70, 610, f"boarding trips, {O['months']}", fontproperties=BOLD, fontsize=20, color=fg)
ax.text(70, 545, f"Exactly {O['ytd_riders']:,}. That's {O['yoy_pct']:+}% vs the same months of 2025.",
        fontproperties=REG, fontsize=13, color=fg)
ax.text(70, 495, f"Red Line {O['red_pct']}%  ·  Green Line {O['green_pct']}%", fontproperties=REG, fontsize=13, color=fg)
footer(ax, fg, OFF_SRC)
save(fig, "01_headline.png")

# 02-06 Awards
for i, (title, key, hero_f, cap, run_f, (bg, fg, ac), motif) in enumerate(AWARDS, start=2):
    win, run = T[key]
    fig, ax = card(bg, fg, ac, 230, motif)
    header(ax, fg, i, TOTAL)
    ax.text(70, 1130, title.upper(), fontproperties=BLACK, fontsize=34, color=fg, va="top")
    fit(ax, 60, 860, hero_f.format(win[1]), BLACK, 140, 940, color=fg, va="center")
    ax.text(70, 700, cap.format(h=win[2]) if key == "one_hour_wonder" else cap, fontproperties=BOLD, fontsize=19,
            color=fg, va="center", linespacing=1.25)
    pill(ax, 70, 545, win[0], fg, bg)
    y_run = 465
    if win[0] in NOW:
        ax.text(70, y_run, f"now {NOW[win[0]]}*", fontproperties=BOLD, fontsize=14, color=fg)
        y_run -= 45
    ax.text(70, y_run, f"Runner-up: {run[0]} ({run_f.format(run[1])})", fontproperties=REG, fontsize=14, color=fg)
    note = "* The tap data uses the station's older name; current name matched by line and volume.   " \
        if win[0] in NOW else ""
    if note:
        ax.text(70, 130, note.strip(), fontproperties=REG, fontsize=7.5, color=fg, alpha=0.85)
    footer(ax, fg, TAP_SRC)
    save(fig, f"{i:02d}_{key}.png")

# Closing card: how it was made
rows_read, kept = N["dq"][0][1], N["dq"][-1][1]
bg, fg, ac = "#14161a", "#ffffff", "#ffcf3f"
fig, ax = card(bg, fg, "#2b2f36", 200)
header(ax, fg, TOTAL, TOTAL)
ax.text(70, 1130, "HOW THIS WAS MADE", fontproperties=BLACK, fontsize=34, color=fg, va="top")
fit(ax, 62, 900, f"{rows_read / 1e6:.0f}M", BLACK, 120, 940, color=ac, va="center")
ax.text(70, 770, f"raw tap rows cleaned down to {kept:,} check-ins", fontproperties=BOLD, fontsize=16, color=fg)
steps = ["Split glued CSV exports, removed repeated chunks and partial days",
         "DuckDB + SQL for cleaning, Python (pandas, matplotlib) for analysis",
         "Totals checked against official DDSE tables and RTA's published H1 2026 figure"]
for k, s in enumerate(steps):
    ax.text(70, 690 - k * 52, "→  " + s, fontproperties=REG, fontsize=12.5, color=fg)
ax.text(70, 490, "Open to entry-level data / BI analyst roles in Dubai.", fontproperties=BOLD, fontsize=16, color=ac)
ax.text(70, 440, "Code, data notes and every number:", fontproperties=REG, fontsize=12, color=fg)
ax.text(70, 395, REPO_URL, fontproperties=BOLD, fontsize=13, color=fg)
footer(ax, fg, "Data: RTA Dubai Metro Ridership and DDSE monthly ridership, via data.dubai (Dubai Open Data Licence)")
save(fig, f"{TOTAL:02d}_how_it_was_made.png")

# LinkedIn carousels are uploaded as a PDF document: one page per card, in order
from PIL import Image  # noqa: E402

pages = [Image.open(p).convert("RGB") for p in sorted(OUT.glob("[0-9][0-9]_*.png"))]
pdf = OUT / "dubai_metro_rewind_2026_so_far.pdf"
pages[0].save(pdf, save_all=True, append_images=pages[1:], resolution=DPI)
print("wrote", pdf.name, f"({len(pages)} pages)")
