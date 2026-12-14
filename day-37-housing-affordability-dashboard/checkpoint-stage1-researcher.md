# Day 37 — Checkpoint Stage 1: Researcher

**Date:** 2026-12-14. **Role:** researcher only. No code built, nothing
pushed to GitHub, no other files created.

## 1. What was produced

- `day-37-housing-affordability-dashboard/research_brief.md` — verified
  sources, exact URLs, metric definitions + caveats, recommended scope,
  data-size plan, fallback, coder anchors, planner decisions.
- `day-37-housing-affordability-dashboard/checkpoint-stage1-researcher.md`
  (this file).
- Probe downloads went to `/tmp` only (`zhvi_state.csv`, `zori_metro.csv`,
  `zhvi_metro.csv`, `hpi_master.csv`, `acs_*.dat`, `h08.xlsx`); nothing
  committed by this stage. Read first: portfolio `AGENTS.md`, Day 36
  `research_brief.md` / `plan.md` / `requirements.txt` (shape only).

## 2. Verified numbers (one lean probe pass, 2026-12-14, no key)

- **ZHVI state** `files.zillowstatic.com/research/public_csvs/zhvi/State_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv`:
  HTTP 200, 303,775 B, 51 rows, 320 months 2000-03-31…2026-10-31;
  CA 2026-10 $760,612, WV $175,778.
- **ZORI metro** `.../public_csvs/zori/Metro_zori_uc_sfrcondomfr_sm_month.csv`:
  HTTP 200, 1,091,287 B, 754 rows, 142 months 2015-01-31…2026-10-31;
  U.S. $1,913/mo. **State ZORI: HTTP 404 — does not exist.**
- **ZHVI metro** `.../public_csvs/zhvi/Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv`:
  HTTP 200, 4,474,324 B, 895 rows; U.S. 2026-10 $364,288; 739 metro names
  overlap ZORI.
- **ACS 1-yr table-based SF** `www2.census.gov/programs-surveys/acs/summary_file/{2021..2025}/table-based-SF/data/1YRData/acsdt1y{year}-b19013.dat`
  (+ `-b25064.dat`): HTTP 200 no-key all five years, ~190–226 KB/file,
  52 state rows incl. PR (51 after PR drop); 2024 AL income $66,659,
  gross rent $1,077. Same pattern 404 for 2015–2020.
- **FHFA HPI master** `www.fhfa.gov/hpi/download/monthly/hpi_master.csv`:
  HTTP 200, 17,265,646 B; state purchase-only quarterly 7,293 rows
  (51 × 143 qtrs), all-transactions state 10,557 rows; no monthly state.
- **CPS H-8** `www2.census.gov/.../historical-income-households/h08.xlsx`:
  HTTP 200, 60,918 B, state median HH income 1984–2025 (optional only).
- **Rejected with evidence:** Census API HTTP 302 → `missing_key.html`
  (`X-DataWebAPI-KeyError: 1`); FRED API HTTP 400 (api_key not set);
  FRED `fredgraph.csv?id=MSPUS` timed out at 15/20/50 s (exit 124, incl.
  `/data/MSPUS.txt`) — no FRED series verified, not primary; Zillow
  `public-downloads` path and old FHFA `DataTools/...` paths HTTP 404.
- **Map:** plotly 7.1.0 already in Day 36 pins; recommended static
  deliverable = original matplotlib tile-grid map (offline, no GeoJSON
  licence), plotly choropleth app-only if smoke screenshot renders it.
- **Licences:** Zillow Research free for public use per ToU with clear
  attribution required (not CC); Census public domain; FHFA federal with
  attribution / not-endorsed line.

**Recommendation:** state panel 51 × 2021–2025 (ZHVI annual mean ÷ ACS
income; 12×ACS gross rent ÷ ACS income; ZHVI ÷ 12×ACS rent) + ZHVI trends
2000–2026 + metro price-to-rent ZHVI÷(12×ZORI) 2015–2026 (top-25 metros)
+ FHFA state growth cross-check; tile-grid affordability map; slim
committed extracts, large raws git-ignored by exact path (brief §5–§6).

## 3. Known gaps / defects

- No FRED series verified this pass (timeouts) — brief designs around it;
  mortgage-rate / median-sale-price context absent unless coder's single
  retry succeeds. Ratios are therefore screening ratios, not mortgage
  affordability (stated as a binding caveat).
- ACS state income/rent via no-key route starts 2021 → only 5 annual
  ratio points; longer income history (CPS H-8) is a different survey and
  needs openpyxl — planner decision.
- Zillow history revises monthly and was re-based Jan 2023 (neural
  Zestimate); anchors will drift — coder reports drift, never forces.
- Metro join assumed on `RegionID` (name overlap measured: 739); coder
  verifies and reports unmatched.

## 4. Next role's first step

Planner: read `research_brief.md`, fix the six decisions in brief §9
(annual-mean vs December ZHVI; metro set; FHFA flavour/windows; CPS H-8
in/out; plotly vs tile-only; FRED retry or omit), then write `plan.md`
with exact file tree + success checklist. No re-searching of sources.
