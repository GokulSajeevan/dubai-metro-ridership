# Data-quality note (2026 rebuild)

Every count here is produced by the scripts, from these logs:
- `data/processed/2026/tap_dq_log.csv` (`scripts/11_tap_build.py`)
- `data/processed/2026/tap_dedup_by_day.csv` (`scripts/13_dq_details.py`)
- `data/processed/2026/tap_daily.csv` (`scripts/11_tap_build.py`)
- `data/processed/2026/august_check_daily.csv` and `august_check_station.csv` (`scripts/14_august_check.py`)
- the profiling outputs of `scripts/01b_profile_daily_export.py` and `scripts/01c_profile_official.py`

## 1. Tap-level data (RTA, data.dubai)

### Inputs
Eight weekly export runs (run date → travel dates with > 100,000 check-ins after de-duplication):

| Run | Files | Travel week |
|---|---|---|
| 2026-08-17 | 3052–3058 (7) | 2–8 Aug |
| 2026-08-24 | 3058–3064 (7) | 9–15 Aug |
| 2026-08-31 | 3064–3069 (6) | 16–20 Aug (21–22 Aug only as thin fragments) |
| 2026-09-08 | 3069–3076 (8) | 23–29 Aug |
| 2026-09-28 | 3090–3097 (8) | 13–19 Sep |
| 2026-10-26 | 3119–3127 (9) | 11–17 Oct |
| 2026-11-17 | 3141–3148 (8) | 1–6 Nov |
| 2026-12-07 | 3161–3171 (11) | 14–28 Nov (includes loads first made on 1 Dec) |

### Problems found in the raw files, and fixes
| Problem | Evidence | Fix |
|---|---|---|
| **Two CSVs glued into one file.** A second header row partway through, and line endings switch from `\r\n` to `\n` | DuckDB refused to parse, e.g. line 1,048,465 of part 3171 | `00_split_concatenated.py` splits each file at repeated headers into clean blocks and checks that data rows + headers = lines in |
| **Old July data repeated in every file.** The first block of most files is a re-copy of the July 2026 bulk export (dates 2017 – 11 Jul 2026, `load_timestamp` ending in `Z`) | 1,048,463-row block repeated across files | Rows with old-format `load_timestamp` dropped |
| **Malformed lines.** Fragments of rows cut where batches were appended (e.g. a line containing only `6:17:13.000"`) | 212 lines | Skipped by the parser and counted |
| **Chunks repeated across files.** Identical blocks of rows appear in two files of the same run | e.g. 19 Nov: 859,430 check-ins before vs 686,684 after | For each identical tap, keep the largest count seen inside any single file + load batch |
| **A day loaded twice.** 17 Sep appears in two load batches 10 minutes apart with near-identical rows | 1,205,580 check-ins before vs 596,349 after | Same rule; `load_timestamp` is ignored when matching |
| **Cut-off station names.** A row split at a chunk boundary leaves a fragment such as `rates Metro Station"` in the station column | 6 rows, 1 check-in each | Dropped with the missing/bad values |
| **Fragment days.** A run's edges hold a few rows of neighbouring dates; some dates sit in only one file | e.g. 12 Sep: 4 check-ins; 21 Aug: 62,790; 22 Aug: 55,280 | Dropped if < 50% of the median daily check-ins (564,608) or < 18 hours with data |

### Row reconciliation
| Step | Rows remaining | Dropped | Why |
|---|---:|---:|---|
| Rows read (all split blocks) | 130,182,260 | – | 212 malformed lines skipped |
| Drop old July re-copy | 63,080,628 | 67,101,632 | Old-format block repeated in every file |
| Keep `Check in` | 33,945,640 | 29,134,988 | Check-outs removed: the question is about entries |
| Drop missing / bad values | 33,945,619 | 21 | Missing or cut-off station name, missing line, or unparseable/placeholder time |
| De-duplicate | 31,084,745 | 2,860,874 | Repeated chunks and the double-loaded day |
| Drop partial days | **30,831,514** | 253,231 | 21 Aug, 22 Aug, 12 Sep, 18 Sep, 10 Oct, 31 Oct, 14 Nov, 17 Nov, 22 Nov, 24 Nov |

130,182,260 − 67,101,632 − 29,134,988 − 21 − 2,860,874 − 253,231 = **30,831,514**.

The final total ties out two ways:
- **By day type:** weekday 23,158,263 + weekend 7,673,251 = 30,831,514 (38 + 15 = 53 days).
- **By day:** the per-day "removed" column of `tap_dedup_by_day.csv` sums to 2,860,874, the de-duplicate step above.

### De-duplication by day (days where > 10% was removed)
| Date | Before | After | Removed |
|---|---:|---:|---:|
| 11 Aug (Tue) | 614,794 | 550,987 | 10.4% |
| 13 Aug (Thu) | 622,810 | 542,696 | 12.9% |
| 16 Aug (Sun) | 497,847 | 421,429 | 15.3% |
| 26 Aug (Wed) | 874,209 | 594,545 | 32.0% |
| 27 Aug (Thu) | 706,238 | 569,206 | 19.4% |
| 16 Sep (Wed) | 865,515 | 598,517 | 30.8% |
| 17 Sep (Thu) | 1,205,580 | 596,349 | 50.5% |
| 19 Sep (Sat) | 605,163 | 540,942 | 10.6% |
| 11 Oct (Sun) | 771,031 | 525,531 | 31.8% |
| 12 Oct (Mon) | 797,713 | 675,181 | 15.4% |
| 3 Nov (Tue) | 883,070 | 652,642 | 26.1% |
| 6 Nov (Fri) | 844,528 | 646,383 | 23.5% |
| 19 Nov (Thu) | 859,430 | 686,684 | 20.1% |

**Sanity check:** after de-duplication, each of these days lands in line with neighbouring days that needed little or no cleaning. For example, 17 Sep (596,349) sits next to 16 Sep (598,517) and 14 Sep (598,632, 0.1% removed); 3 Nov (652,642) sits next to 2 Nov (652,210, 0.0% removed).

### Coverage after cleaning
- **53 complete days** (38 weekdays, 15 weekend days) between 2 Aug and 28 Nov 2026.
- **Missing dates inside the covered weeks:** 14 Aug and 18 Sep are absent from their runs; 21–22 Aug appear only as thin fragments and are dropped. 1 Aug and 30–31 Aug sit in runs not downloaded (2026-08-12 and 2026-09-14).
- **Thin Sundays:** 9 Aug, 23 Aug and 13 Sep have only 18 hours with data (423,477, 393,409 and 444,580). They pass the rules and are kept, but may be slightly incomplete. Sundays are the quietest days in general (470,738/day over 8 days).

## 2. Official monthly tables (DDSE)
| Check | Result |
|---|---|
| 2026 months available | January – August |
| Rows per month, 2026 | 35 Red + 20 Green = 55 station-line rows → 53 stations (BurJuman and Union are on both lines) |
| Duplicate station-months | 0 in all three tables |
| Non-numeric values | 3 rows in 2020 hold the text `null` (not used) and are read as missing |
| "by Lines" = Red + Green | Equal in every month of 2026 |
| Station names | Footnote stars removed (`ADCB**` → ADCB, `DMCC ***` → DMCC); the footnote text is not in the files |
| 2025 match for 2026 stations | All 53 stations matched by name |
| Published H1 totals | Jan–Jun in `official_monthly_by_year.csv` sums to 136,511,130 (2026) and 143,887,361 (2025), matching the "around 136.5 million" in [RTA's H1 2026 release](https://rta.ae/wps/portal/rta/ae/home/news-and-media/all-news/NewsDetails/348-million-public-transport-shared-mobility-and-taxi-riders-in-the-first-half-of-2026) and the 136.5M vs 143.9M in [The National](https://www.thenationalnews.com/news/uae/2026/08/02/dubai-records-47-million-fewer-public-transport-journeys-in-first-half-of-2026/) (both 2 Aug 2026) |
| Press check (Jan–Jun 2026, both lines) | BurJuman 8,409,807 and Union 6,493,837, matching Khaleej Times' 8.4M and 6.5M |

## 3. Cross-source validation
| Check | Tap data | Official | Gap |
|---|---:|---:|---:|
| August check-ins per day (25 complete days, 2–29 Aug) | 536,383 | 676,302 | **−20.7%** |
| August month total, estimated from the 25 days by weekday mix | 16,467,058 | 20,965,355 | **−21.5%** |
| Stations below their official August per-day figure | 53 of 53 | – | −7.7% to −31.0% (median −16.9%) |

**What the gap means:**
- **It isn't caused by our de-duplication.** 12 Aug needed no de-duplication (0 rows removed) and still came to 544,592, in line with the other August days.
- **It isn't one odd week.** With four weeks of August instead of one, the gap is the same (−20.7% per day, −21.5% for the month estimate).
- **It's at every station, widest at the busiest.** BurJuman −31.0%, Al Rigga −28.8%, Business Bay −27.6%, Union −27.0%; the smallest gaps are at quieter stations such as Al Jadaf −7.7% and Al Furjan −10.0%.
- **The cause is unknown.** Possible reasons include taps missing from the open export or definitional differences (e.g. how the official count treats interchange trips). The data can't tell these apart.
- **Consequence:** tap data is used **only for patterns and shares** (hours, weekday vs weekend, station personalities). All totals and rankings come from the official tables.

## 4. Known limitations (not fixed)
- **Identical taps inside one batch are kept.** Without a card or trip ID, a genuine second tap in the same second at the same station looks identical to a duplicate.
- **`txn_date` is the processing date** per the metadata, so taps near midnight may sit on a neighbouring date.
- **Public holidays** were not removed.
- **Station names differ between sources.** Spelling differences are matched by ignoring case and punctuation. Six stations appear in the tap data under older names and are paired by line and August volume (not from an official list): Al Khail → Al Fardan Exchange, Etisalat → Etisalat by e&, GGICO → Al Garhoud, Jabal Ali → National Paints, Mashreq → Insurance Market, UAE Exchange → Life Pharmacy.
