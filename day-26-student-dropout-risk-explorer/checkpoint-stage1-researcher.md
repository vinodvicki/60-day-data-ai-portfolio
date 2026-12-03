# Checkpoint — Stage 1 Researcher (Day 26)

**Stage:** 1 — Researcher
**Date:** 2026-12-03
**Day folder:** `~/workspace/goals/60-day-data-ai-portfolio/day-26-student-dropout-risk-explorer/`

## Files changed

- `research_brief.md` — written (placeholder replaced with the verified brief).
- `checkpoint-stage1-researcher.md` — this file.
- Probe artefacts (outside the day folder, for audit): `~/workspace/day26_probe/` — `day26_probe_log.jsonl`, `api697.json`, `landing.html`, `data.csv`, `dataset697.zip`.

## Gate result: PASS

One lean verification probe pass completed. The roadmap entry fits the verified source:

- UCI ML Repository dataset 697 "Predict Students' Dropout and Academic Success", DOI 10.24432/C5MC89, CC BY 4.0.
- Landing page HTTP 200, API metadata HTTP 200, direct `data.csv` HTTP 200 (495,642 B, md5 `9471116fe2990555ad12ecb543b3f792`).
- 4,424 rows = 4,424 students (single file, no merge, no student-ID column, 0 duplicates, 0 missing values); Target Graduate 2,209 / Dropout 1,421 (32.12%) / Enrolled 794.
- Dropout signals verified (1st-sem approved = 0 → 79.4% dropout; tuition not up to date → 86.6%) and fairness groups verified with counts (gender, age band, scholarship, debtor, tuition, displaced, daytime/evening, international) plus a thin-cell rule (n < 30: pool or omit).
- College Scorecard (HTTP 403 without a key, institution aggregates) and Census (HTTP 302, geography aggregates) rejected on probed grounds.
- **Trap caught:** the static zip's `data.csv` is semicolon-separated with different header casing and a trailing-tab header — the coder must use the direct `data.csv` with `utf-8-sig` encoding.

## Known gaps / defects

1. Classifier test metrics not yet measured — the coder trains and reports them (probe signal rates are the sanity reference).
2. Thin groups must be pooled/omitted per brief §1.4 — the planner must fix the pooling rule in the plan.
3. The zip-format trap must be fixed in the plan as the direct-`data.csv` fetch.

## Next role's first step

Planner: fix in `plan.md` (a) the direct-`data.csv` fetch + `utf-8-sig` encoding, (b) the thin-group pooling rule from brief §1.4, and (c) the two classifier variants (enrolment-only vs full) and fairness metrics from brief §2.3, before the coder starts.
