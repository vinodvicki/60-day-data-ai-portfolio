# Day 32 — Heatwave Risk Analyzer: Insights

**Status:** Coder draft — every number below is verified against the committed CSVs in `data/processed/` (see `notebooks/analysis.ipynb` for the recomputation).

## Headline

**Yuma County, Arizona, is the highest-risk county in the contiguous US: HRI 0.9420** — exposure score 0.8862 (summer mean daily max 105.49 °F, 1995–2024) and SVI rank 0.9978 (more vulnerable than 99.78% of US counties). It is hot *and* vulnerable; either component alone would not put it first. Imperial County, CA (HRI 0.9206, summer mean 106.15 °F — the hottest county in the sample) is second.

## Finding 1 — The priority ranking: 620 counties in the top tier, and the top 20 are concentrated in Texas

- Tiers are HRI quintiles across the 3,098 joined counties: Very high 620, High 620, Moderate 619, Low 619, Very low 620. Quintile cut points: p20 0.2797, p40 0.3912, p60 0.5070, p80 0.6447.
- The top 5 are Yuma, AZ (0.9420), Imperial, CA (0.9206), Zapata, TX (0.8939), Dimmit, TX (0.8895), Maverick, TX (0.8882).
- The top 20 are concentrated in four states: **15 in Texas, 2 in Arizona, 2 in California, 1 in New Mexico**. Their mean summer daily max is 97.73 °F (vs 85.60 °F for all counties) and their mean SVI rank is 0.982 (vs 0.50).
- By state mean HRI, Arizona is highest (0.7414, 15 counties), then Texas (0.6820), New Mexico (0.6816), Mississippi (0.6377), Louisiana (0.6367). North Dakota is lowest (0.2561). Texas holds the most Very-high-tier counties (167), then Georgia (75).

## Finding 2 — Heat and vulnerability overlap, but not everywhere

- Splitting both 0–1 components at 0.5: **515 counties (16.6%) are high–high** (hot and vulnerable) — the priority map's core. **143 are hot but resilient**, **1,030 are mild but vulnerable**, and 1,410 are low–low.
- The two components correlate only moderately (r = 0.469): heat alone does not predict vulnerability, which is why the index needs both. The Very-high tier averages exposure 0.55 and RPL_THEMES 0.88 — its ranking is driven more by vulnerability than by heat.
- Practical consequence: 1,030 mild-but-vulnerable counties would be missed by a heat-only ranking, and 143 hot-but-resilient counties would be over-prioritised by one.

## Finding 3 — Summers have warmed, and the highest-risk counties warmed most

- CONUS mean Jun–Aug daily max rose from **85.58 °F (1995) to 86.47 °F (2024)**; the OLS trend is **+0.42 °F/decade**. The warmest summer in the window was 2011 (87.73 °F); the coolest was 2004 (82.60 °F).
- Against the 1961–1990 baseline (county-average 84.85 °F), the mean warming anomaly is **+0.75 °F**. **1,051 counties warmed more than +1 °F and 223 more than +2 °F** (max +3.26 °F). **2,837 of 3,098 counties have a positive trend**; 250 are cooling.
- The Very-high tier averages a summer mean of **91.20 °F vs 81.76 °F** for the Very-low tier — a **9.44 °F gap** — and a mean anomaly of +1.14 °F vs +0.25 °F.
- Hot-months proxy (May–Sep months 1995–2024 with monthly mean tmax ≥ 90 °F; **monthly-mean proxy, NOT a count of days ≥ 90 °F**): mean 25.9 of 150, median 7, max 146; **777 counties had zero** hot months, 106 had 100 or more.

## Finding 4 — In the highest-risk tier, socioeconomic status and minority status dominate

- Mean SVI theme ranks in the Very-high tier vs all counties: socioeconomic **0.8527 vs 0.5010**, minority status **0.8317 vs 0.4942**, household characteristics 0.7894 vs 0.5021, housing/transport 0.7633 vs 0.4966. (Very-low tier: 0.1341 / 0.2426 / 0.2277 / 0.2053.)
- Who lives in the top-20 counties (mean population shares vs all counties): minority **81.90% vs 24.90%**, below 150% of poverty **38.85% vs 24.02%**, crowded housing **8.49% vs 2.27%**, mobile homes 16.96% vs 12.35%, age ≤ 17 27.18% vs 21.90%. Age 65+ is *lower* in the top 20 (15.82% vs 19.76%) — the risk here is working-age poverty and housing, not an older population.

## Recommendation

**Start cooling interventions with the 620 Very-high-tier counties, and within them the top 20 first** — 15 are in Texas, where county health departments can run one coordinated programme. The priority order should follow the HRI *with its components attached*: counties like Yuma and Imperial need shade, cooling centres, and outdoor-worker outreach (extreme heat + very high vulnerability), while the 1,030 mild-but-vulnerable counties need a different playbook — they are not hot yet, but their populations would cope worst with a heatwave, so early-warning enrolment and check-in lists matter more there than new cooling centres.

## Limitations

- **Hot-months proxy:** monthly-mean based, NOT a count of days ≥ 90 °F. True daily counts would need GHCN-Daily station data (rejected in the plan: station-level, heavier build, mirror ends 2022).
- **CONUS only:** Alaska and Hawaii are excluded (nClimDiv ships them, but the analysis scope is CONUS). 35 non-CONUS SVI counties dropped at the join. Connecticut's 8 historic counties have no SVI match (SVI 2022 uses 9 planning regions); DC and Lexington City, VA, have no nClimDiv record; nClimDiv carries one extra Maryland code (24511) with no SVI match. Oglala Lakota County, SD (46102) has no polygon in the county GeoJSON and is not drawn on the map (it is in the tables).
- **Descriptive index, not a forecast:** the HRI ranks combined exposure + vulnerability; it does not predict deaths, hospitalisations, or future heat.
- **Normalisation is sample-dependent:** the min/max used (summer 63.50–106.15 °F, anomaly −1.72–+3.26 °F, hot months 0–146, trend −0.84–+1.76 °F/decade) are recorded in `data/data_source.json`. The index is computed from the published (rounded) component values, so it reproduces exactly from the CSVs — verified in the notebook (max difference 0.0).

## Methods note

HRI = 0.5 × Exposure Score + 0.5 × RPL_THEMES. Exposure Score is the equal-weight (0.25 each) mean of four min–max normalised components across the 3,098 joined counties: summer mean daily max 1995–2024, warming anomaly vs 1961–1990, hot-months proxy count, summer tmax trend (°F/decade, OLS). Tiers are HRI quintiles. Windows: recent 1995–2024, baseline 1961–1990. Sources: NOAA NCEI nClimDiv v1.0.0 (vintage 20261207, accessed 2026-12-09) and CDC/ATSDR SVI 2022. One metric was hand-validated: Yuma County's HRI recomputed independently from the published components (see `data/README.md`).
