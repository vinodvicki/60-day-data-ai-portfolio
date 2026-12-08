# Day 31 — Air Quality Intelligence Dashboard: Insights

**Headline:** Bakersfield breathes the dirtiest air of the 12 California
sites — annual mean PM2.5 13.34 µg/m³, more than double Oakland's 6.27
µg/m³ (gap 7.07 µg/m³, 22.7 AQI points). December is the worst month in
both years, and San Bernardino's monitor was silent for two-thirds of the
window — the thinnest record of the twelve.

Every number below is verified against the committed CSVs
(`data/processed/*.csv`); see `notebooks/analysis.ipynb` for the
recomputation. Window: 2023–2024 (731 days), 8,062 observed site-days.
Pooled mean PM2.5 9.97 µg/m³, pooled mean AQI 45.7.

## Finding 1 — Site ranking: valley and basin sites run dirtiest, the Bay Area cleanest

Annual mean PM2.5 (observed days only, n beside every site):

| Rank | Site | Mean PM2.5 (µg/m³) | Mean AQI | n | Days > 12.0 µg/m³ | Days > 35.0 µg/m³ | USG-or-worse |
|---|---|---|---|---|---|---|---|
| 1 | Bakersfield | 13.34 | 55.07 | 720 | 320 | 27 | 25 |
| 2 | Los Angeles (Downtown) | 12.58 | 54.99 | 726 | 343 | 5 | 5 |
| 3 | San Bernardino | 11.84 | 52.33 | 232 | 90 | 6 | 5 |
| 4 | Riverside (Rubidoux) | 11.46 | 50.19 | 726 | 300 | 10 | 9 |
| 5 | Long Beach | 11.05 | 50.55 | 687 | 229 | 2 | 2 |
| 6 | Stockton | 10.48 | 47.02 | 705 | 179 | 15 | 14 |
| 7 | Fresno | 10.32 | 45.84 | 727 | 201 | 12 | 11 |
| 8 | San Diego | 9.66 | 47.16 | 688 | 166 | 1 | 1 |
| 9 | San Jose | 8.74 | 42.12 | 720 | 142 | 2 | 1 |
| 10 | Sacramento | 8.55 | 41.49 | 721 | 124 | 2 | 2 |
| 11 | San Francisco | 6.53 | 33.38 | 684 | 53 | 1 | 1 |
| 12 | Oakland | 6.27 | 32.41 | 726 | 53 | 1 | 1 |

The dirtiest site (Bakersfield) exceeds the cleanest (Oakland) by 7.07
µg/m³ — more than Oakland's entire annual mean. Across all sites, 2,200
of 8,062 observed days (27.3%) averaged above 12.0 µg/m³ (the EPA NAAQS
annual-standard level) and 84 days above 35.0 µg/m³ (the 24-hour standard
level); 77 days were USG-or-worse (AQI ≥ 101). By AQI category, 52.9% of
observed days were Good (4,266), 46.1% Moderate (3,719), 62 USG, 15
Unhealthy, and none Very Unhealthy or Hazardous. The single worst day was
Rubidoux (Riverside) on 2023-07-05 at 73.4 µg/m³, AQI 164 (Unhealthy) —
the day after July 4th. Year over year, the pooled mean barely moved
(9.84 → 10.11 µg/m³, +0.27), but USG-or-worse days rose from 30 in 2023
to 47 in 2024 — a two-point comparison, not a trend line.

## Finding 2 — Seasonal pattern: December dominates; winter barely beats summer

Pooled across sites, December is the worst month in both years (2023:
15.10 µg/m³; 2024: 18.74 µg/m³), and March is the cleanest (2023: 6.35;
2024: 5.72). December 2024 was extreme at the valley sites: Bakersfield
averaged 32.20 µg/m³ for the month (n = 31) and Fresno 23.71 µg/m³.
Winter (Dec–Feb) pooled mean PM2.5 was 11.68 µg/m³ (mean AQI 48.9) vs
summer (Jun–Aug) 10.10 µg/m³ (mean AQI 47.8) — a winter-minus-summer gap
of only 1.58 µg/m³ and 1.1 AQI points. The small gap is December doing
almost all the work: January (9.53) and February (8.41) are ordinary
months, while July (11.37) and September (10.90) run nearly as dirty as
winter. The naive seasonal baseline tells the same story site by site:
Bakersfield's expected December PM2.5 is 31.26 µg/m³ against 14.81 in
July; San Francisco's is 8.97 in December against 5.87 in July.

## Finding 3 — Missingness: San Bernardino's record has a two-thirds hole

Expected days per site: 731. Worst 5 by coverage: San Bernardino 232
(31.74%), San Francisco 684 (93.57%), Long Beach 687 (93.98%), San Diego
688 (94.12%), Stockton 705 (96.44%). Best 5: Fresno 727 (99.45%),
Oakland / Riverside / Los Angeles (Downtown) 726 (99.32%), Sacramento 721
(98.63%). San Bernardino's annual mean (11.84 µg/m³, third-dirtiest) rests
on 232 days — its ranking carries far less evidence than the others', and
any comparison involving it should say so. Separately, 849 of 8,062
observed days (10.5%) are partial days (Observation Percent < 100);
full-day share ranges from 81.29% (San Francisco) to 100.00% (San
Bernardino, Long Beach). Riverside has no PM2.5 monitor of its own in
the files — its slot uses the same-county Rubidoux monitor (see
data/README.md).

## Finding 4 — Naive seasonal baseline (labelled, not a forecast)

Expected PM2.5 for site S in month M = the 2023–2024 mean PM2.5 for S in
M (144 site × month cells, `data/processed/naive_baseline.csv`). No cell
is low-n (every cell has n ≥ 10 observed days). Bakersfield's baseline
runs 6.02 µg/m³ (March) to 31.26 µg/m³ (December); San Francisco's runs
4.27 µg/m³ (March) to 10.36 µg/m³ (September). This is a same-sample
baseline, NOT a forecast — no accuracy claim is made, and it must not be
read as a prediction for 2025.

## Recommendation

If you live in or travel through the San Joaquin Valley or the LA Basin,
treat **December as the month to watch**: check the daily AQI before
outdoor exertion, and expect the worst readings in Bakersfield and Fresno
(their December baselines are 31.26 and 22.85 µg/m³). If you compare sites,
weight San Bernardino's numbers lightly — a third of its record is missing.

## Limitations

- **Two-year comparison only (2023–2024).** Two observations of each
  season — enough to show seasonal patterns, not enough to claim a
  climatology or a multi-decade trend.
- **AQI is the file value where populated (7,939 of 8,062 rows); otherwise
  computed from the daily mean using the EPA's 2024 revised PM2.5
  breakpoints (Good 0–9.0 µg/m³).** Cross-check match rate 100.0% (the
  pre-2024 table matches only 1.25% — the files use the 2024 revision).
- **No forecast.** The naive seasonal baseline is a same-sample mean with
  no accuracy claim.
- **Riverside's slot is the Rubidoux monitor** (same-county substitution);
  **San Bernardino's record is thin** (31.74% coverage).

## Methods note

Daily mean PM2.5 = the EPA file's Arithmetic Mean per site-day; the daily
mean comes from the 24-hour-standard row while the daily max and
observation completeness come from the hourly row for the same site-day
(see data/README.md). AQI = file AQI where populated, otherwise computed
from the daily mean via the EPA 2024 revised breakpoints (Good 0–50 for
0.0–9.0 µg/m³; Moderate 51–100 for 9.1–35.4; USG 101–150 for 35.5–55.4;
Unhealthy 151–200 for 55.5–125.4; Very Unhealthy 201–300 for 125.5–225.4;
Hazardous 301–500 for 225.5–325.4, extrapolated above). AQI categories
from AQI value: Good 0–50, Moderate 51–100, USG 101–150, Unhealthy
151–200, Very Unhealthy 201–300, Hazardous 301–500. Exceedance days count
days with daily mean PM2.5 > 12.0 µg/m³ and > 35.0 µg/m³ separately, never
merged. Annual means are observed-day means; missing days are never
imputed. The site scorecard is also produced by SQL over
`pm25.sqlite` and agrees with the pandas scorecard within tolerance.
Coordinates use the NAD83 datum.

Attribution: US Environmental Protection Agency. Air Quality System Data
Mart [internet database] available via
https://www.epa.gov/outdoor-air-quality-data. Accessed December 8, 2026.
