# Checkpoint — Stage 1: Researcher (Day 22)

**Day:** 22 — GitHub Open-Source Trends Analyzer
**Stage:** 1 of 6 (Researcher) — complete
**Date:** Sunday 2026-11-29 (America/Los_Angeles)
**Roadmap entry:** "Assess issue activity, releases, stars, contributors, and maintenance momentum across projects. Deliverable: Developer ecosystem trends dashboard." Sector: Technology & Software, Phase 2.

## Files changed

- `research_brief.md` — written (placeholder replaced): verified source, endpoints, rate limits, final 10-repo list with per-repo probe results, precise metric definitions, fetch budget, fallback parameters, data terms/attribution.
- `checkpoint-stage1-researcher.md` — this file.
- No other files touched. No code, plans, or READMEs written (other roles' work).

## Gate result: PASS (with two small unverified items carried forward)

### Probe summary

- **Source verified live, unauthenticated:** GitHub REST API (`https://api.github.com`), docs https://docs.github.com/en/rest. No token used, none committed.
- **Requests:** 70 total across three passes — pass 1: 46 (32 core + 12 search + 2 free `rate_limit`); replacement verification: 24. Core consumed 50 of the 60/hr quota; search 18 at the 10/min bucket with 7 s pacing. The "~40 requests" aim was exceeded only because 5 of 13 candidates failed coverage and replacements needed verification.
- **Rate limits confirmed from live headers:** core 60 req/hr; search 10 req/min, separate bucket (does not consume core). `X-RateLimit-Limit: 10` seen on search responses. `GET /rate_limit` is free. Window reset observed mid-probe (core remaining went 45 → 60).
- **Endpoints verified:** repo metadata, releases (`per_page=100`), contributors count via `Link rel="last"` (`per_page=1&anon=true`), search issues incl. state filter (verified arithmetically: cpython open 6,884 + closed 72,363 = unfiltered total 79,247), issues list `state=all&per_page=100` (PR filtering required: 74/100 items on cpython page 1 were PRs).
- **Key limitations recorded:** no star-history endpoint (stars = point-in-time + stars/year proxy); `open_issues_count` includes open PRs; search returns max 1,000 rows but `total_count` is true; median time-to-close is a newest-100-issues estimate; cadence counts stable releases only.

### Final repo list (10, all coverage-verified)

microsoft/vscode, react/react, tensorflow/tensorflow, pytorch/pytorch, kubernetes/kubernetes, rust-lang/rust, nodejs/node, microsoft/typescript, pandas-dev/pandas, vercel/next.js.
Stars 50,662–252,930; contributors 1,103–9,087; total issues 14,873–260,079; all pushed within 3 days of the probe; none archived.

### Rejected repos (5, with reasons in the brief §1.4)

- python/cpython — 0 GitHub releases.
- torvalds/linux — 0 GitHub releases, 0 GitHub issues, contributors endpoint HTTP 403.
- golang/go — 0 GitHub releases.
- django/django — 0 GitHub releases, 0 GitHub issues.
- apache/spark — 0 GitHub releases, only 135 GitHub issues (uses JIRA).

### Notable findings for later roles

- **Canonical-name rule:** search `repo:facebook/react` returns HTTP 422; the repo is now `react/react` (search total 14,873). Always use the `full_name` from the repo-metadata response in later calls.
- **Anomaly:** `microsoft/typescript` API returns `"language": "Go"` (confirmed twice). Display as returned; do not override.
- **Coder fetch budget:** 5 core + 5 search calls per repo → 50/60 core per hour (fits unauthenticated, 10 spare) and 50 search calls at 10/min with ≥7 s pacing (~6 min). Page 1 only for every endpoint; per-repo raw JSON cache + `--offline`/`--use-cache` rebuild; labelled-synthetic fallback (seed 42) only if the API is unreachable.
- **Metrics defined:** issue activity (open/closed totals, closure rate, opened/closed last 90d from 2026-08-31, median days-to-close from newest 100 issues), releases (12-mo count from 2025-11-29, cadence, latest stable release age), stars (current count, stars/year, stars/fork), contributors (total, top 10 + top-10 share of top-100), maintenance momentum composite 0–100 with fixed weights 30/25/25/20 and explicit sub-score bands (brief §3.5). No ML model.

### Carried forward (unverified, low risk)

1. Search date qualifiers (`created:>=2026-08-31`, `closed:>=2026-08-31`) were not probe-executed — coder to verify on first use; fallback is the unfiltered total + issues-list sample (brief §1.1).
2. `contributors?per_page=100` top-100 shape was not probe-executed (per_page=1 form was); standard contributors array, low risk.

## Next role's first step (Planner)

Read `research_brief.md` in full — it is the source of truth for source, endpoints, the 10-repo list, metric formulas, and the fetch budget. Build `plan.md` from it; do not re-search endpoints or re-verify repos.
