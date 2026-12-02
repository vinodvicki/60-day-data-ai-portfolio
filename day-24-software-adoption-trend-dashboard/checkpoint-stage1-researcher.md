# Checkpoint — Stage 1: Researcher (Day 24)

**Stage:** 1 of 6 — Researcher. **Date:** 2026-12-01.
**Day folder:** `~/workspace/goals/60-day-data-ai-portfolio/day-24-software-adoption-trend-dashboard/`
(Scaffold ran clean — no double-prefix; folder name is exactly `day-24-software-adoption-trend-dashboard`.)

## Files changed

- `research_brief.md` — full brief (scaffold placeholder overwritten): verified source, endpoints, rate-limit state, indicator definitions + formulas, candidate set with per-item counts, sampling limitations, fallback parameters, call budget, attribution.
- `checkpoint-stage1-researcher.md` — this file.
- Probe artefacts (outside the day folder, kept under `~/workspace/`): `~/workspace/day24_probe.py`, `~/workspace/day24_probe_log.jsonl`.

## Gate result: PASS

- **Probe:** 30 requests, unauthenticated — 3 core, 24 search, 3 free `rate_limit`. **All HTTP 200, zero 403s.**
- **Endpoints verified:** `GET /rate_limit`; `GET /repos/{owner}/{repo}` (python/cpython 78,505★, react/react 253,006★); `GET /repos/{owner}/{repo}/releases?per_page=100` (react/react, 200); `GET /search/repositories` with `language:` + `created:` range qualifiers and with `topic:` + `created:` range qualifiers.
- **Rate-limit state:** core 60/hr — probe start `remaining 25/60` (shared IP partly consumed), rolled over mid-probe to `remaining 60/60` (reset 07:00:20 PST); later read `remaining 53/60`, reset 06:33:03 PST. Search 10/min — `remaining 10` at start, `9` after each call, `10` at close. Buckets are separate; search calls do not consume core quota.
- **Candidate set with counts (2025 window):** 9 languages — JavaScript 7,322,585; Python 6,865,435; TypeScript 4,500,458; Java 2,630,674; C# 1,080,086; Go 389,466; Kotlin 355,777; Rust 243,503; Swift 152,988. 8 frameworks (topic-tagged) — React 65,704; Next.js 35,361; Spring Boot 13,765; Flask 12,056; Django 8,364; Laravel 6,748; Angular 5,887; Vue 4,322. **No item is thin** (smallest count 4,322 ≫ Day 23's ≥50 collapse threshold). Vue flagged as a topic-undercount lower bound, not rejected.
- **Trend shape verified:** Python 2023→2025: 3,213,664 → 4,035,345 → 6,865,435 (+25.6%, +70.1%); JavaScript: 5,841,760 → 6,144,960 → 7,322,585 (+5.2%, +19.2%); TypeScript 2024→2025: 2,251,207 → 4,500,458 (+99.9%).
- **Call budget for the coder:** 34 core + 51 search (§3 of the brief). Core fits the ≤60 target; search is 51 calls because a 3-year trend across 17 items is 51 count queries — search is a 10/min *rate*, not an hourly total, so this is ~6 min of paced fetching. The ≤30-search nominal target cannot be met without losing the 3-year CAGR; the brief documents the only honest cut (2 years × 15 items) and recommends against it.

## Known gaps

- Flagship metadata verified for only 2 of 17 flagships (cpython, react) — coder verifies the other 15 on first fetch per the §3 skip rule.
- 2023/2024 windows probed only for Python, JavaScript (and 2024 for TypeScript) — coder fetches the rest per §3; probed growth shapes are the sanity reference.
- Vue's `topic:vue` count is a demonstrable undercount (tagging behaviour, §5.4 of the brief) — read with its flagship repo alongside it.

## Next role's first step (Planner)

Read `research_brief.md` §1.3 (candidate counts — check any minimum-support rule against them before writing the plan) and §3 (fetch plan + the search-budget note: decide whether to accept the 51-search-call plan or take the documented cut), then write `plan.md` per the workflow.
