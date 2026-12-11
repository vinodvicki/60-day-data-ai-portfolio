# Checkpoint — Stage 1 Researcher (Day 34)

- **Stage:** 1 of 6 — Researcher
- **Date:** 2026-12-11 (probes ~13:56–13:59 UTC; HEAD / small-range only, full dataset NOT downloaded)
- **Files produced:** `research_brief.md` and this checkpoint (only files; day folder created for these two)
- **Gate result:** PASS — real, legally clean, keyless data route verified; KPI honesty rules defined.

## Verified numbers / URLs / status codes

- **Primary fetch:** `https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2020/2020-02-11/hotels.csv` → HTTP 200, **16,855,599 bytes** (`master` path identical). Range request confirmed the 32-column header (`hotel,is_canceled,lead_time,…,reservation_status_date`) and first data rows. No account/key.
- TidyTuesday readme (same folder, `readme.md`) → HTTP 200, 7,549 bytes: states source = Antonio, Almeida & Nunes (2019), full data dictionary, cleaning = snake-case + `hotel` label + bind H1/H2. Repo `LICENSE` → HTTP 200, 7,048 bytes, **CC0 1.0 Universal**.
- **Paper:** Antonio, de Almeida & Nunes (2019), *Data in Brief* 22:41–49, DOI 10.1016/j.dib.2018.11.126, PMC6297060, **CC BY 4.0**. H1 Resort (Algarve) **40,060** + H2 City (Lisbon) **79,330** = **119,390 bookings**, 31 variables each (32 combined with `hotel`), arrivals **2015-07-01–2017-08-31** (793 dates), anonymised PMS extracts.
- **Documented anchors:** `is_canceled` H1 11,122 (27.8%), H2 33,102 (41.7%), total 44,224 (37.0%); reservation_status Check-Out 75,166 / Canceled 43,017 / No-Show 1,207 (so `is_canceled=1` includes no-shows; `is_canceled=0` ⇔ Check-Out). ADR: H1 mean 94.95, median 75, min −6.38, max 508; H2 mean 105.3, median 99.9, min 0, max 5,400. Lead time max 737. Currency **not stated** in the paper.
- **Original supplementary route:** `https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6297060/supplementaryFiles` → HTTP 200, `application/zip`, zip magic verified by range request, no key (total size unverified, chunked). PMC direct `mmc2.zip`/`mmc3.zip`/`mmc4.zip` links → HTTP 200 but 1,817-byte HTML proof-of-work interstitial, **not scriptable**. Paper DOI → 302 to Elsevier linking hub.
- **Rejected with evidence:** guessed Mendeley DOI `10.17632/8z9k5s4x3y` → **HTTP 404** (no such deposit); Kaggle not pursued (account-gated, unnecessary); anonymous GitHub mirrors rejected on provenance; synthetic primary rejected (real data available).
- **Orchestrator validate** (`agents/orchestrator.py`): data caps **1,000,000 bytes/file, 5,000,000 bytes/`data/` total**, walks `data/` ignoring `.gitignore`, exemptions are named per-day (4, 6, 28, 31, 32) — **none for Day 34**; Day 33 avoided one by not leaving its raw cache in `data/`.

## Decisions / gaps for the planner

- **Occupancy/RevPAR are NOT observable** (no room inventory in data or paper). Brief §2.1: headline = occupied room-nights (Check-Out bookings expanded over night-dates); occupancy index vs a stated peak reference; scenario occupancy/RevPAR only with an explicit assumed-rooms input, labelled everywhere. KPI-definitions deliverable must carry this.
- **ADR** = Σ(adr×nights)/Σ(nights), night-weighted, Check-Out only; revenue proxy = Σ(adr×nights), rooms-only, currency units as recorded (no €/$). Recommended pre-registered cleaning: exclude `adr ≤ 0` / zero-night from headline numerator+denominator with counts printed + sensitivity lines (§2.3).
- **Two time grains kept separate:** night-date (room-nights/ADR/revenue) vs arrival cohort (bookings/cancellations/mix). YoY only Jul 2016–Aug 2017; 2015/2017 are partial years — no annual-total comparisons.
- **Data-commit design (§3):** raw `hotels.csv` (16.9 MB) git-ignored by exact path + hash/size/rows in `data_source.json`; committed slim extract gzip-split by arrival year (estimated ~0.8–1.4 MB total, each part <1 MB — coder measures, split hotel×year if needed) as the offline byte-identical source; processed aggregates committed as outputs; **delete raw from `data/` before validate** (validator ignores `.gitignore`).
- **SQL** via stdlib `sqlite3` with `.sql` KPI queries + pandas parity test; **Power BI** honestly mapped to Streamlit dashboard + Power BI-ready star-schema CSVs + DAX measure definitions (no `.pbix` claim); **forecasting** at most a labelled seasonal-naive (t−52) weekly room-nights benchmark (§2.6–2.7).
- **Gaps:** Europe PMC zip contents/sizes unverified (fallback only); slim gzip sizes estimated, not measured; exact excluded-ADR counts unknown until coder fetches. Synthetic fallback (seed 42) specified in brief §4, not expected to be used.

## Next role's first step (Planner)

Read `research_brief.md` §2.1–§2.3 and §3, confirm the ADR cleaning rule and the occupancy-index reference, then write `plan.md` with the exact file tree (slim-extract parts, `.sql` queries, Power BI pack, dashboard) and §8 success checklist — including the delete-raw-before-validate step.
