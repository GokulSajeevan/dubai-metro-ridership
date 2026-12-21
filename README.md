# When is the Dubai Metro busiest? (2026)

**The morning rush is a weekday thing: 07:00–09:59 holds 20.9% of weekday check-ins vs 14.1% at weekends, and 18:00 is the busiest hour every day of the week.**

A data project on Dubai Metro ridership in 2026, combining official monthly totals with tap-level open data. It answers when the Metro is busiest by station, weekday vs weekend, and Red vs Green Line, and feeds a playful "Dubai Metro Rewind 2026".

**▶ Try the interactive Rewind: https://gokulsajeevan.github.io/dubai-metro-ridership/**

![Dubai Metro Rewind 2026: seven carousel cards](output/rewind_cards/overview.png)

> All current numbers are in [output/rewind_2026_numbers.md](output/rewind_2026_numbers.md), with the CSVs behind them in `data/processed/2026/`. Charts are in `output/charts/`, the Rewind cards and carousel PDF in `output/rewind_cards/`, and the interactive Rewind's source in [docs/index.html](docs/index.html).

## Question
What are the peak hours by station, weekday vs weekend, and Red vs Green Line, and how does 2026 compare with 2025?

## Data sources & licence
| Source | Publisher | What it gives | Coverage used |
|---|---|---|---|
| [Dubai Metro Ridership](https://data.dubai/en/l/466403) (tap-level) | Roads and Transport Authority (RTA), via data.dubai (formerly Dubai Pulse) | One row per gate tap: date, time, station, line, zone | Weekly export runs 2026-08-17, 08-24, 08-31, 09-08, 09-28, 10-26, 11-17, 12-07 → travel dates 2 Aug – 28 Nov 2026 |
| [Number of Metro Ridership by Station – Red Line](https://data.dubai/en/e/statistic/35681/726542) | Dubai Data and Statistics Establishment (DDSE); data source RTA | Monthly boarding trips (Nol check-ins) per station | 2025 and Jan–Aug 2026 |
| [Number of Metro Ridership by Station – Green Line](https://data.dubai/en/e/statistic/35681/726528) | DDSE; data source RTA | As above | 2025 and Jan–Aug 2026 |
| [Number of Metro Ridership by Lines](https://data.dubai/en/e/statistic/35681/726514) | DDSE; data source RTA | Monthly by line and station | Used only to cross-check (equals Red + Green) |

- **Licence:** Dubai Open Data Licence (shown on each dataset's download page). Processed files in `data/processed/` are adapted material, shared under the same licence. Code is MIT (see `LICENSE`).
- Two metadata fields conflict with the download pages: "License: Not Specified" (tap dataset) and "Available under specific permissions" (DDSE tables). This project follows the open licence displayed on the download pages.
- *Independent analysis. Not affiliated with or endorsed by RTA, DDSE, Digital Dubai or the Dubai Government.*
- Raw files (~300 MB each; ~40 GB on disk with the split copies and the DuckDB file) are **not** in this repo; `data/raw/` is git-ignored.

## Method
1. **Profile the exports** (`scripts/01b_profile_daily_export.py`, `scripts/00_split_concatenated.py`). The tap export arrives as weekly runs. Each run holds one Sunday–Saturday travel week, spread across 7–11 files of ~300 MB. Every file is two CSVs glued together (an old re-copy of the July 2026 bulk export plus the new week), so each file is split at its second header row first.
2. **Clean the tap data** (`scripts/11_tap_build.py`, DuckDB). Each step is logged (table below):
   - drop the old July re-copy and keep only `Check in` rows
   - **de-duplicate**: some chunks repeat across files, and 17 Sep 2026 was loaded twice. For each identical tap, keep the largest count seen inside any single file and load batch.
   - drop partial days (< 50% of the median daily check-ins, or < 18 hours with data)
3. **Load the official tables** (`scripts/10_official.py`). Interchange stations (BurJuman, Union) are listed once per line, so station totals add both lines. Footnote stars in station names (`ADCB**`, `DMCC ***`) are removed; their footnote text is not in the files.
4. **Check tap vs official for August** (`scripts/14_august_check.py`): month total and station by station. The tap data still uses six older station names (e.g. Jabal Ali = National Paints), mapped by line and volume.
5. **Compute the numbers** (`scripts/12_rewind_numbers.py`) → `output/rewind_2026_numbers.md`. **Every figure below comes from that file.**
6. **Make the graphics** from the same files: analysis charts (`scripts/15_charts.py` → `output/charts/`), Rewind cards and the carousel PDF (`scripts/16_rewind_cards.py` → `output/rewind_cards/`, rendered as HTML with headless Edge or Chrome), and the interactive Rewind (`scripts/17_build_web.py` → `docs/index.html`, from `scripts/templates/rewind.html`).

**How the sources are used:** official tables give **totals and rankings**; tap data gives **hours, weekday/weekend patterns and station "personalities"** (shares, not totals).

## Key findings

### Official totals, Jan–Aug 2026
- **179,059,814** boarding trips, **5.6% below** the same months of 2025 (189,593,575).
- Red Line 66.0%, Green Line 34.0%.
- January had the most trips (27,814,802) and February the most per day (917,785). From March, monthly totals sit between 20.5M and 21.6M (660,787–698,304 per day).
- **2026 isn't following the usual seasonal pattern.** Comparing each month with the same month of 2025:
  - Jan **+11.4%**, Feb **+8.7%**
  - Mar **−15.3%**, Apr **−12.9%**, May **−17.0%**
  - Jun **−5.6%**, Jul **−6.2%**, Aug **−7.7%**

  In 2024 and 2025, March was in line with February (24,240,992 and 24,653,125 trips). In 2026 it fell to 20,883,181. The data doesn't explain the drop, so no cause is claimed here. Full table: `data/processed/2026/official_monthly_by_year.csv`.

  ![Monthly boarding trips 2024, 2025 and 2026](output/charts/02_monthly_2024_2025_2026.png)
- **Busiest stations:** BurJuman 11,198,697 (6.25%), Al Rigga 8,524,924, Union 8,455,595, Mall of the Emirates 6,746,223, Business Bay 6,568,867.
- **Quietest stations:** Jumeirah Golf Estates 247,483, Energy 353,350, National Paints 398,473.
- **Biggest change vs Jan–Aug 2025:** EXPO +23.5% and Life Pharmacy +10.0% grew most; Airport Terminal 1 −26.0% and Burj Khalifa/Dubai Mall −15.9% fell most.

![Top 10 stations, Jan–Aug 2026](output/charts/03_top10_stations.png)

![Biggest movers vs 2025](output/charts/06_movers_vs_2025.png)

### When it's busiest: tap data, 53 complete days (2 Aug – 28 Nov 2026, 30,831,514 check-ins)
1. **18:00 is the busiest hour** on both weekdays (10.3% of check-ins) and weekends (8.7%).
2. **The morning peak is mostly weekday traffic:** 07:00–09:59 is 20.9% of weekday check-ins vs 14.1% at weekends. The evening window (17:00–19:59) is similar on both: 27.2% vs 25.0%.

   ![Share of check-ins by hour, weekday vs weekend](output/charts/01_hourly_weekday_weekend.png)
3. **Red vs Green:** Red carries 67.9% of check-ins. Both lines peak at 18:00, and Red's weekday peak is sharper (10.8% vs 9.4%).

   ![Red vs Green Line, weekday check-ins by hour](output/charts/04_red_vs_green_weekday.png)
4. **Weekdays are busier:** 609,428 check-ins per weekday vs 511,550 per weekend day. Wednesday is the busiest day (620,189/day over 9 days) and Sunday the quietest (470,738/day over 8 days).
5. **Station personalities** (all 53 stations have ≥ 20,000 check-ins in the sample):

| Award | Station | Value |
|---|---|---|
| Early bird | Al Rigga | 11.8% of check-ins before 07:00 |
| Night owl | Burj Khalifa/Dubai Mall | 12.9% from 22:00 |
| Weekend warrior | Danube | 1.58× weekend vs weekday check-ins per day |
| 9-to-5 | Jabal Ali | 0.47× weekend vs weekday per day |
| One-hour wonder | UAE Exchange | 25.4% of weekday check-ins at 17:00 |

![Each award winner compared with the whole network](output/charts/05_station_awards_vs_network.png)

### Validation
- **Official tables vs the press:** adding both lines' figures gives BurJuman 8,409,807 and Union 6,493,837 boarding trips for Jan–Jun 2026. These match the 8.4M and 6.5M reported by Khaleej Times for H1 2026.
- **Official tables vs published H1 totals:** Jan–Jun in `official_monthly_by_year.csv` sums to 136,511,130 trips in 2026 and 143,887,361 in 2025. This matches the "around 136.5 million" Metro riders in [RTA's H1 2026 release](https://rta.ae/wps/portal/rta/ae/home/news-and-media/all-news/NewsDetails/348-million-public-transport-shared-mobility-and-taxi-riders-in-the-first-half-of-2026) (2 Aug 2026), and the 136.5M vs 143.9M reported by [The National](https://www.thenationalnews.com/news/uae/2026/08/02/dubai-records-47-million-fewer-public-transport-journeys-in-first-half-of-2026/) (2 Aug 2026).
- **"by Lines" vs station tables:** the "by Lines" table equals Red + Green station totals in every month.
- **Tap data vs official counts:** across 25 complete August days the tap data averages **536,383** check-ins/day vs the official **676,302/day** (**−20.7%**). Scaled to all 31 days by weekday mix, it estimates **16,467,058** for August vs the official **20,965,355** (**−21.5%**).
- **The gap is at every station:** all 53 stations are below their official August figure, from −7.7% (Al Jadaf) to −31.0% (BurJuman); median −16.9%. The busiest stations show the widest gaps (BurJuman, Al Rigga, Business Bay, Union all −27% or more). The data doesn't say why. So tap data is used for patterns and shares, not totals.

## Data quality (tap data)
| Step | Rows remaining | Dropped | Why |
|---|---:|---:|---|
| Rows read | 130,182,260 | – | All rows in the split files (212 malformed lines skipped) |
| Drop old July re-copy | 63,080,628 | 67,101,632 | Old-format block repeated in every file |
| Keep check-ins | 33,945,640 | 29,134,988 | Check-outs removed |
| Drop missing/bad values | 33,945,619 | 21 | Missing or cut-off station name, missing line, or unparseable time |
| De-duplicate | 31,084,745 | 2,860,874 | Chunks repeated across files; 17 Sep loaded twice |
| Drop partial days | **30,831,514** | 253,231 | 21 Aug, 22 Aug, 12 Sep, 18 Sep, 10 Oct, 31 Oct, 14 Nov, 17 Nov, 22 Nov, 24 Nov |

![Rows left after each cleaning step](output/charts/07_data_cleaning_steps.png)

The steps reconcile: weekday (23,158,263) + weekend (7,673,251) = 30,831,514. Full details (raw-file problems and fixes, de-duplication by day, official-table checks) are in [DATA_QUALITY.md](DATA_QUALITY.md).

## Limitations
- **No official totals after August 2026,** and December isn't over. Totals cover Jan–Aug only.
- **The tap data is a sample of weeks:** 2–29 Aug, then one week each from Sep, Oct and early Nov, plus 15–28 Nov. 14 Aug and 18 Sep are missing; 21–22 Aug arrived nearly empty (~60k check-ins each) and were dropped; three Sundays (9 Aug, 23 Aug, 13 Sep) have only 18 hours of data.
- **Tap counts run below the official figures** (−21.5% for the full-month August estimate), so they're presented as shares and patterns only.
- **Day-of-week rankings** rest on 6–9 days of each weekday. With 34 days, Friday ranked first; with 53, Wednesday does. Read the ranking lightly.
- **`txn_date` is the processing date** per the metadata, so taps around midnight may fall on a neighbouring date.
- **No card or trip ID:** identical taps in the same second can't be told apart from duplicates inside one batch. Only cross-file and cross-batch repeats are removed.
- **Station names differ between sources:** spelling ("Burjuman" vs "BurJuman") and six renamed stations that the tap data still lists under old names (Al Khail, Etisalat, GGICO, Jabal Ali, Mashreq, UAE Exchange). The renames are matched by line and volume in `scripts/14_august_check.py`, not from an official list. Awards use the tap data's names.

## Reproduce
```powershell
# 1. Download from data.dubai into data/raw/ (see "Data sources"):
#    official CSVs -> data/raw/official/
#    tap runs      -> data/raw/runs/<run date>/  (2026-08-17, 08-24, 08-31, 09-08, 09-28, 10-26, 11-17) and data/raw/new/ (2026-12-07 run)
pip install -r requirements.txt
python scripts/01b_profile_daily_export.py data/raw/new          # splits glued files; repeat for each runs/<date> folder
python scripts/10_official.py
python scripts/11_tap_build.py
python scripts/12_rewind_numbers.py
python scripts/13_dq_details.py                                  # de-duplication by day, for DATA_QUALITY.md
python scripts/14_august_check.py                                # August tap vs official, total and per station
python scripts/15_charts.py                                      # analysis charts
python scripts/16_rewind_cards.py                                # Rewind cards + carousel PDF (needs Edge or Chrome, and internet for fonts)
python scripts/17_build_web.py                                   # interactive Rewind (docs/index.html)
```
Tested with Python 3.13 (Anaconda) and DuckDB 2.0.1 on Windows 11. Allow ~45 GB of disk space for raw and split files.

## Earlier version
The first version of this project used a thin May–Jul 2026 sample from the July bulk export. Its scripts, outputs and first Rewind are kept for reference in [archive/may-jul-2026-sample/](archive/may-jul-2026-sample/). They are superseded by the numbers above.
