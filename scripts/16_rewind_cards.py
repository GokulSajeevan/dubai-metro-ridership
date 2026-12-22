"""Rewind carousel cards (1080x1350, LinkedIn portrait) -> output/rewind_cards/*.png + carousel PDF.

Every number is read from output/rewind_2026_numbers.json (12_rewind_numbers.py) and data/processed/2026/*.csv.
Cards are laid out as HTML and rendered with a headless Chromium browser (Microsoft Edge or Google Chrome);
fonts (Big Shoulders Display, Space Grotesk) load from Google Fonts, so an internet connection is needed.
Run from the repo root:  python scripts/16_rewind_cards.py
"""
import json, subprocess, sys
from pathlib import Path
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "rewind_cards"
OUT.mkdir(parents=True, exist_ok=True)
P = ROOT / "data" / "processed" / "2026"
N = json.loads((ROOT / "output" / "rewind_2026_numbers.json").read_text(encoding="utf-8"))
O, T = N["official"], N["tap"]
BROWSERS = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"]
EDGE = next((b for b in BROWSERS if Path(b).exists()), None)
if EDGE is None:
    sys.exit("Needs Microsoft Edge or Google Chrome to render the cards (see BROWSERS at the top of this script).")
TOTAL = 7
REPO_URL = "github.com/GokulSajeevan/dubai-metro-ridership"
TAP_SRC = f"Open RTA tap data via data.dubai · {T['days']} days, Aug–Nov 2026 · stations with ≥ 20,000 check-ins"
OFF_SRC = "DDSE monthly Metro ridership (data source RTA) via data.dubai"
DIS = "Independent analysis. Not affiliated with or endorsed by RTA, DDSE, Digital Dubai or the Dubai Government."
NOW = {"Al Khail": "Al Fardan Exchange", "GGICO": "Al Garhoud", "Jabal Ali": "National Paints", "UAE Exchange": "Life Pharmacy"}

pers = pd.read_csv(P / "tap_station_personality.csv")
pers = pers[pers.eligible == True]  # noqa: E712
hs = pd.read_csv(P / "tap_hourly_station.csv")

# Display spelling: the source files write "Burjuman" and "Burj Khalifa/ Dubai Mall"
def tidy(s):
    return s.replace("Burjuman", "BurJuman").replace("Khalifa/ Dubai", "Khalifa/Dubai")


def hourly(df):
    h = df.groupby("hour").checkins.sum().reindex(range(24), fill_value=0)
    return h / h.sum() * 100


NET = hourly(hs)
NET_WD = hourly(hs[hs.day_type.str.startswith("Weekday")])
NET_RATIO = round(T["avg_weekend_day"] / T["avg_weekday"], 2)


def nm(s):
    return f"{s}*" if s in NOW else s


def top5(col, asc=False, fmt="{:.1f}%"):
    d = pers.sort_values(col, ascending=asc).head(5).iloc[::-1]
    return [(nm(r.station), fmt.format(r[col])) for _, r in d.iterrows()]


def station(s, wd=False):
    x = hs[hs.station == s]
    return hourly(x[x.day_type.str.startswith("Weekday")] if wd else x)


HEAD = """<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@800;900&family=Space+Grotesk:wght@300;400;500;700&display=block" rel="stylesheet">
<style>*{margin:0;padding:0;box-sizing:border-box}html,body{width:1080px;height:1350px;overflow:hidden}
body{background:#0d0f14;color:#f0e9dc;font-family:'Space Grotesk',sans-serif;position:relative}.a{position:absolute}
.t{font-family:'Big Shoulders Display';font-weight:900;text-transform:uppercase;line-height:.8;letter-spacing:-.01em}
.s{font-size:20px;letter-spacing:.08em;text-transform:uppercase;line-height:1.35}.grey{color:#f0e9dcbb}.blue{color:#3d7bff}</style></head><body>"""


def card(page, kicker, title, hero, caption, stops, line_note, facts, quip, src, note="", big_i=None, hero_size=300):
    n = len(stops)
    big_i = n - 1 if big_i is None else big_i
    xs = [100 + i * (880 / (n - 1)) for i in range(n)]
    def lab2(lab, x, y):  # station names wrap onto two lines so neighbours don't collide
        w = lab.upper().replace("/", "/ ").split()
        if len(" ".join(w)) <= 11 or len(w) == 1:
            return f'<tspan x="{x:.0f}" y="{y}">{" ".join(w).replace("/ ", "/")}</tspan>'
        k = min(range(1, len(w)), key=lambda j: abs(len(" ".join(w[:j])) - len(" ".join(w[j:]))))
        a, b = (" ".join(w[:k]).replace("/ ", "/"), " ".join(w[k:]).replace("/ ", "/"))
        return f'<tspan x="{x:.0f}" y="{y}">{a}</tspan><tspan x="{x:.0f}" y="{y + 19}">{b}</tspan>'

    dots = "".join(
        f'<circle cx="{x:.0f}" cy="40" r="{22 if i == big_i else 13}" fill="#0d0f14" stroke="#f0e9dc" stroke-width="{9 if i == big_i else 6}"/>'
        f'<text x="{x:.0f}" y="{102 if i == big_i else 92}" text-anchor="middle" font-family="Big Shoulders Display" font-weight="900" font-size="{34 if i == big_i else 26}" fill="#f0e9dc">{v}</text>'
        f'<text text-anchor="middle" font-size="15.5" letter-spacing="0.8" fill="#f0e9dccc">{lab2(lab, x, 128 if i == big_i else 118)}</text>'
        for i, ((lab, v), x) in enumerate(zip(stops, xs)))
    fx = "".join(
        f'<div style="flex:1;padding:0 24px;border-left:2px solid #1450b4"><div class="t" style="font-size:62px">{a}</div>'
        f'<div class="s grey" style="margin-top:10px;font-size:16px">{b}</div></div>' for a, b in facts)
    nt = f'{note}<br>' if note else ""
    return HEAD + f"""
<div class="a s" style="top:60px;left:80px;font-weight:700">Dubai Metro Rewind · 2026 so far</div>
<div class="a s" style="top:60px;right:80px">Page <span class="blue" style="font-weight:700">{page:02d}</span> <span class="grey">/ {TOTAL:02d}</span></div>
<div class="a" style="top:100px;left:80px;right:80px;border-top:2px solid #f0e9dc"></div>
<div class="a s blue" style="top:160px;left:80px;font-weight:700">{kicker}</div>
<div class="a t" style="top:200px;left:76px;font-size:96px">{title}</div>
<div class="a t" style="top:310px;left:66px;font-size:{int(hero_size*1.2)}px">{hero}</div>
<div class="a" style="top:650px;left:80px;width:800px;font-size:30px;font-weight:300;line-height:1.3">{caption}</div>
<svg class="a" style="top:770px;left:0" width="1080" height="160" font-family="Space Grotesk">
 <line x1="0" y1="40" x2="1080" y2="40" stroke="#1450b4" stroke-width="22"/>{dots}</svg>
<div class="a s grey" style="top:935px;left:80px;font-size:16px">{line_note}</div>
<div class="a" style="top:985px;left:56px;right:80px;display:flex">{fx}</div>
<div class="a" style="top:1125px;left:80px;font-size:26px;color:#f0e9dcdd">{quip}</div>
<div class="a grey" style="bottom:36px;left:80px;right:80px;font-size:15.5px;line-height:1.45">{nt}<b style="color:#f0e9dc">{REPO_URL}</b><br>{src}<br>{DIS}</div>
</body></html>"""


cards = {}
m = pd.read_csv(P / "official_monthly_2026.csv")
cards["01_headline"] = card(
    1, "The headline · so far in 2026", "The Metro carried", f"{O['ytd_riders']/1e6:.0f}M",
    f"boarding trips, Jan–Aug 2026. Exactly {O['ytd_riders']:,}.",
    [(r.month_name[:3], f"{r.total/1e6:.1f}M") for _, r in m.iterrows()], "Boarding trips per month · January was the busiest",
    [(f"{O['red_pct']}%", "on the Red Line"), (f"{O['yoy_pct']}%", "vs Jan–Aug 2025"), ("5", "station awards, next")],
    "Swipe for the stations with a personality.", OFF_SRC, big_i=int(m.total.idxmax()), hero_size=320)

w = T["early_bird"][0]; S = station(w[0])
cards["02_early_bird"] = card(
    2, "Award 01", "The Early Bird", f"{w[1]}%",
    f"of {w[0]}’s check-ins happen before 7 am. The highest share of any station.",
    top5("pct_before_7"), "Top 5 stations by share of check-ins before 07:00",
    [(f"{S[:7].sum()/NET[:7].sum():.1f}×", f"the network share ({NET[:7].sum():.1f}%)"),
     (f"{int(S.idxmax()):02d}:00", f"busiest hour (network: {int(NET.idxmax()):02d}:00)"),
     (f"{T['early_bird'][1][1]}%", f"runner-up, {T['early_bird'][1][0]}")],
    "Up before the coffee’s even brewed.", TAP_SRC)

w = T["night_owl"][0]; S = station(w[0])
cards["03_night_owl"] = card(
    3, "Award 02", "The Night Owl", f"{w[1]}%",
    f"of check-ins at {w[0]} happen from 10 pm. The highest share of any station.",
    top5("pct_from_22"), "Top 5 stations by share of check-ins from 22:00",
    [(f"{S[22:].sum()/NET[22:].sum():.1f}×", f"the network share ({NET[22:].sum():.1f}%)"),
     (f"{int(S.idxmax()):02d}:00", "its busiest hour"),
     (f"{T['night_owl'][1][1]}%", f"runner-up, {T['night_owl'][1][0]}")],
    "Last train? Never heard of it.", TAP_SRC)

w = T["weekend_warrior"][0]
cards["04_weekend_warrior"] = card(
    4, "Award 03", "The Weekend Warrior", f"{w[1]:.2f}×",
    f"as many check-ins per day at {w[0]} on a weekend day as on a weekday.",
    top5("weekend_vs_weekday_per_day", fmt="{:.2f}×"), "Top 5 stations by weekend ÷ weekday check-ins per day",
    [(f"{NET_RATIO:.2f}×", "the whole network"), (f"{T['avg_weekend_day']:,}", "network check-ins per weekend day"),
     (f"{T['weekend_warrior'][1][1]:.2f}×", f"runner-up, {T['weekend_warrior'][1][0]}")],
    "Lives for Saturday.", TAP_SRC)

w = T["nine_to_five"][0]
cards["05_nine_to_five"] = card(
    5, "Award 04", "The 9-to-5", f"{w[1]:.2f}×",
    f"as many check-ins per day at {nm(w[0])} on a weekend day as on a weekday. The quietest weekends.",
    top5("weekend_vs_weekday_per_day", asc=True, fmt="{:.2f}×"), "5 lowest weekend ÷ weekday ratios",
    [(f"{NET_RATIO:.2f}×", "the whole network"), (f"{T['avg_weekday']:,}", "network check-ins per weekday"),
     (f"{T['nine_to_five'][1][1]:.2f}×", f"runner-up, {T['nine_to_five'][1][0]}")],
    "Weekends? Not here.", TAP_SRC,
    note="* Older names in the tap data: Jabal Ali is now National Paints, Al Khail is now Al Fardan Exchange, "
         "UAE Exchange is now Life Pharmacy, GGICO is now Al Garhoud (matched by line and volume)")

w = T["one_hour_wonder"][0]
cards["06_one_hour_wonder"] = card(
    6, "Award 05", "The One-Hour Wonder", f"{w[1]}%",
    f"of weekday check-ins at {nm(w[0])} land in a single hour: {w[2]}:00.",
    top5("pct_weekday_in_peak_hour"), "Top 5 stations by share of weekday check-ins in their busiest hour",
    [(f"{w[1]/NET_WD.max():.1f}×", f"the network’s top weekday hour ({NET_WD.max():.1f}% at {int(NET_WD.idxmax())}:00)"),
     ("1 in 4", f"weekday check-ins there happen at {w[2]}:00"),
     (f"{T['one_hour_wonder'][1][1]}%", f"runner-up, {T['one_hour_wonder'][1][0]}")],
    "Everyone, all at once.", TAP_SRC,
    note="* Older names in the tap data: UAE Exchange is now Life Pharmacy, Al Khail is now Al Fardan Exchange, "
         "GGICO is now Al Garhoud (matched by line and volume)")

dq = {r[0]: r[1] for r in N["dq"]}
cards["07_how_it_was_made"] = card(
    7, "How this was made", "Clean check-ins", f"{T['checkins']/1e6:.1f}M",
    f"from {dq['rows_read']/1e6:.1f}M raw tap rows. Cleaned with DuckDB + SQL, analysed in Python, checked against official totals.",
    [("Read", f"{dq['rows_read']/1e6:.1f}M"), ("July re-copy out", f"{dq['drop_old_july_copy']/1e6:.1f}M"),
     ("Check-ins only", f"{dq['keep_check_in']/1e6:.1f}M"), ("Duplicates out", f"{dq['deduplicate']/1e6:.1f}M"),
     ("Full days only", f"{dq['drop_partial_days']/1e6:.1f}M")], "Rows left after each cleaning step",
    [(f"{T['checkins']:,}", "check-ins kept"), (f"{T['days']}", "full days, Aug–Nov 2026")],
    "Code, data notes and every number on GitHub.",
    "Data: RTA Dubai Metro Ridership and DDSE monthly ridership, via data.dubai (Dubai Open Data Licence)")

import tempfile  # noqa: E402
from PIL import Image  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    for name, html in cards.items():
        f = Path(tmp) / f"{name}.html"
        f.write_text(tidy(html), encoding="utf-8")
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                        "--window-size=1080,1350", "--virtual-time-budget=8000", f"--screenshot={OUT / (name + '.png')}",
                        f.as_uri()], capture_output=True, check=True)
        print("wrote", name + ".png")

# LinkedIn carousels are uploaded as a PDF document: one page per card, in order
pages = [Image.open(OUT / f"{n}.png").convert("RGB") for n in cards]
pdf = OUT / "dubai_metro_rewind_2026_so_far.pdf"
pages[0].save(pdf, save_all=True, append_images=pages[1:], resolution=300)
print("wrote", pdf.name, f"({len(pages)} pages)")

# One-row strip of all cards, used at the top of the README
w, h, gap = 432, 540, 16
strip = Image.new("RGB", (len(pages) * (w + gap) + gap, h + 2 * gap), "#0d0f14")
for j, im in enumerate(pages):
    strip.paste(im.resize((w, h)), (gap + j * (w + gap), gap))
strip.save(OUT / "overview.png")
print("wrote overview.png")
