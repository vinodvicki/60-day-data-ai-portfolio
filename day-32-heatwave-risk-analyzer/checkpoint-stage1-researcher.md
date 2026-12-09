# Checkpoint — Stage 1 Researcher (Day 32: Heatwave Risk Analyzer)

- **Stage:** 1 — Researcher
- **Date:** 2026-12-09 (probes 13:59–14:05 UTC)
- **Files changed:** `research_brief.md` (filled in from scaffold; only file touched besides this checkpoint)
- **Gate result:** PASS — verification pass done; sources verified with HTTP statuses (see research_brief.md §5).

## What was verified

- **Heat exposure (PRIMARY):** NOAA NCEI nClimDiv county monthly tmax — `procdate.txt` HTTP 200 (`20261207`); `climdiv-tmaxcy-v1.0.0-20261207` HTTP 200, 40,923,036 bytes; fixed-width format confirmed from first rows; 1895–present; public domain. Same pattern for tmpc. County readme HTTP 200.
- **Vulnerability (PRIMARY):** CDC/ATSDR SVI 2022 county layer via ArcGIS FeatureServer — count query HTTP 200 (3,144 counties); sample Alameda County, FIPS 06001, RPL_THEMES 0.5129; 161 fields; paginate at 2,000 records.
- **Optional stretch:** GHCN-Daily S3 yearly files under `csv.gz/<year>.csv.gz` — 2022 verified HTTP 200 (97.6 MB); series ends 2022.

## Rejected (evidence in brief §5)

- Census API (ACS 2023/2022): keyless calls redirect to `missing_key.html` — now key-gated.
- CDC EPHT `getCoreHolder` (measure 423, extreme heat days): catalog endpoints 200, data endpoint returns body code 429 "request an API token" — token-gated.
- GHCN-Daily documented paths (`by_year/`, `/all/`, `ghcnd_all.tar.gz`): 404 — layout changed.
- Guessed Climate Normals path and CaaG per-county CSV URL: 404 — not pursued / no stable URL.

## Known gaps / caveats for the planner

1. Monthly-mean tmax cannot yield true days ≥ 90 °F; hot-months count is a labelled proxy.
2. nClimDiv county = CONUS only; join with SVI (3,144 counties) will drop AK/HI/territories — pipeline must report the dropped count.
3. Raw nClimDiv files ~41 MB each — git-ignore raw, commit processed subset only.
4. nClimDiv vintage moves monthly — coder reads `procdate.txt` at build time; do not hard-code `20261207`.

## Next role's first step (Planner)

Read `research_brief.md` §1–§2, confirm the composite weights (proposed 0.5 exposure / 0.5 RPL_THEMES) and decide proxy-vs-GHCN for hot-day counts, then write `plan.md`.
