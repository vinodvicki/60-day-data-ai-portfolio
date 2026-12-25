# Insights summary — Day 48 Emergency Service Coverage Analyzer

> Every distance here is a straight-line (haversine) distance from a
> population area's geometric centroid to the nearest listed station
> point. It is not a travel distance, not a response time, and not a
> measure of service quality or safety. Areas with a longer proxy are
> not 'uncovered' or 'unsafe', and this project publishes no
> worst-served ranking.

Stations as listed in FacDB (Jul 2026): 219 firehouses, 35 FDNY
ambulance stations, separate layers, never pooled. Population: 2018
ACS 5-year residential population on 2010 boundaries, 178 MODZCTAs,
8,443,636 residents (the denominator for every population share
below; area shares use 178). Fetched 2026-12-25.

## Q1 — Typical proxy distance

| Layer | Stations | Pop.-weighted mean | Pop.-weighted median | Area median (IQR) |
|---|---|---|---|---|
| Fire | 219 | 0.66 km | 0.56 km | 0.56 km (0.39–0.85) |
| EMS | 35 | 2.18 km | 1.73 km | 1.95 km (1.21–3.03) |

Weighted-vs-unweighted median gap: fire 0.002 km, EMS 0.22 km
(weighted shorter — populous areas sit somewhat nearer listed
ambulance stations than the typical area). Citywide density ratios:
2.59 firehouses / 0.41 ambulance stations per 100k residents
(vintage-mismatched ratio, labelled as such). The EMS figures are
definition-sensitive (Q6) and longer arithmetically given ~1/6 the
stations; the ambulance deployment model is not in the data.

## Q2 — Distance bands

Population share (denominator 8,443,636) and area counts:

| Band | Fire pop. share (areas) | EMS pop. share (areas) |
|---|---|---|
| ≤0.5 km | 38.4% (70) | 5.6% (8) |
| >0.5–1.0 km | 44.3% (74) | 13.6% (19) |
| >1.0–1.5 km | 12.9% (23) | 23.7% (35) |
| >1.5–2.0 km | 3.2% (7) | 14.4% (28) |
| >2.0 km | 1.3% (4) | 42.6% (88) |

82.6% of population (6,978,229) is ≤1.0 km (centroid proxy) from a
listed firehouse vs 19.2% (1,619,308) for EMS. Bands are
project-chosen descriptive cut points; no FDNY/NFPA standard is
verified or implied.

## Q3 — Redundancy proximity

Population-weighted median second-nearest proxy: fire 1.10 km, EMS
3.06 km. Population share with 0 listed stations within 1 km of the
centroid: fire 17.4% (1,465,407; 34 areas), EMS 80.8% (6,824,328;
151 areas); with 3+ within 1 km: fire 16.1% (1,357,007; 33 areas),
EMS 0.0% (0 areas). Within 2 km, 0 stations: fire 1.3% (107,494;
4 areas), EMS 42.6% (3,600,289; 88 areas); 3+: fire 68.2%
(5,756,240; 114 areas), EMS 5.9% (502,007; 8 areas). Proximity
counts only — a second nearby station is not backup capacity or
availability.

## Q4 — Assigned population

Whole-area centroid assignment (not a catchment, service area or
workload; assignment crosses borough lines). Per station: fire
median 31,125, IQR 0–67,307, max 151,806, **72 of 219 assigned zero
areas**; EMS median 176,211, IQR 148,873–328,694, max 599,743, 0 of
35 assigned zero. Zero-assigned firehouses are not idle — a
neighbouring firehouse is simply nearer every nearby area centroid;
the proxy says nothing about workload.

By station borough (fixed order; assignment-based weighted mean
proxy in brackets): Bronx 34 fire / 10 EMS stations, assigned
1,441,455 [0.58 km] / 1,512,091 [1.38 km]; Brooklyn 66/11,
2,600,747 [0.64] / 2,874,550 [2.03]; Manhattan 48/7, 1,610,089
[0.38] / 1,557,116 [1.49]; Queens 51/6, 2,317,244 [0.85] /
2,025,778 [2.87]; Staten Island 20/1, 474,101 [0.93] / 474,101
[4.96]. The single Staten Island EMS station is assigned all 12
Staten Island areas. No borough population denominator exists, so
there is no borough per-100k rate and no best/worst borough label.

## Q5 — Geography of the longest proxies

Longest fire proxies (MODZCTA, population, proxy, nearest listed
firehouse): 11697 (3,540; 3.76 km; ENGINE 329), 10464 (4,434;
2.42 km; ENGINE 66/LADDER 61), 11434 (65,989; 2.12 km; ENGINE
311/LADDER 158), 10309 (33,531; 2.12 km; ENGINE 164/LADDER 84).
Longest EMS proxies: 10307 (15,232; 12.94 km), 11692 (20,991;
10.28 km), 10309 (33,531; 9.96 km), 11694 (21,354; 9.33 km), 11693
(12,919; 9.30 km). These are island/waterfront geographies where the
straight-line proxy is weakest (rivers/bridges absent) — longer
proxy is not 'uncovered' or 'unsafe'. See chart 01 and the dashboard
map; the area explorer defaults to MODZCTA order.

## Q6 — Definition sensitivity and data quality

- **Sensitivity (footnote only):** EMS primary (35 stations) weighted
  mean/median proxy 2.18/1.73 km, >2.0 km population share 42.6%.
  Including the 25 excluded NYCHHC rows deduplicated on rounded
  coordinates (51 stations): 1.99/1.49 km, >2.0 km share 37.6%.
  The qualitative fire/EMS contrast survives; exact EMS figures do
  not, so they are always reported with the 35-station definition.
  Whether NYCHHC rows are active ambulance bases is undocumented.
- **Cross-check:** FDNY listing (hc8x-tcnd) matches the FacDB fire
  layer exactly — 219 total and every borough count (34/66/48/51/20).
  No equivalent cross-check exists for EMS.
- **Excluded rows:** 25 NYCHHC + 6 legacy (FDNY 2, NYCDOHMH 2,
  NYCDOT 1, Non-public 1) = 31, counted in the DQ panel. MARINE 1
  kept, missing ZIP/NTA (the only such row).
- **Areas:** one `pop_est = 0` area (99999, also centroid-outside);
  6 centroid-outside-polygon areas (10024, 10464, 10467, 11370,
  11693, 99999); 0 degenerate centroids.
- **Coordinates:** 0 duplicate-coordinate groups within fire, 0
  within EMS, 9 across the superset (all involving excluded rows —
  the deduplication the sensitivity table applies); 0 exact
  nearest-distance ties in either layer.
- **Geometry:** branch B (full-geometry gz 1,113,969 bytes ≥
  950,000 gate; SHA-256 in `data/data_source.json`); simplified
  display polygons at 0.0005° tolerance, 79,949 → 5,879 vertices.
  Probe counts matched actuals exactly (285/219/35/178,
  pop. 8,443,636).
