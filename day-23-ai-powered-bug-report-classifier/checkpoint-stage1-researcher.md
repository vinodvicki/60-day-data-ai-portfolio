# Checkpoint — Stage 1: Researcher (Day 23)

**Stage:** 1 of 6 — Researcher
**Date:** 2026-11-30 (Monday)
**Day folder:** `~/workspace/goals/60-day-data-ai-portfolio/day-23-ai-powered-bug-report-classifier/`

## Files changed

- `research_brief.md` — **rewritten** (was the scaffold placeholder): verified source, endpoints, rate limits, metric definitions, fallback parameters, repo coverage table (accepted + rejected with reasons), one open conflict. Only file written in this stage; no other day's files touched; `~/workspace/day-23-push/` untouched (not mine).
- This file (`checkpoint-stage1-researcher.md`) — created.

## Gate result: PASS (with one recorded open conflict)

Probe: one lean pass in two parts, unauthenticated, `User-Agent: day23-research-probe`, scripts kept in `/tmp/probe23.py`, `/tmp/probe23b.py` (not committed). **Total 59 requests: 38 core, 18 search, 3 free `/rate_limit`.**

### Exact HTTP statuses and counts

- **Search bucket: 18/18 HTTP 200.** All `type:issue` totals and all 8 label-specific totals returned 200 with `incomplete_results: false`.
- **Core bucket: 18/38 HTTP 200, 20/38 HTTP 403** ("API rate limit exceeded"). All 403s are shared-IP quota exhaustion, not repo defects: `/rate_limit` read `core limit 60, remaining 0, used 60` at probe start; window reset epoch 1796049154 = 2026-11-30 06:32:34 PST. No 404 anywhere.
- **Issues samples (HTTP 200):** react 28 issues / 9 labeled (32%); next.js 20/20 (100%); pytorch 36/36 (100%); TypeScript 48/18 (38%); rust 28/27 (96%); kubernetes 21/21 (100%); pandas 16/16 (100%). **403 on quota:** vscode, tensorflow, nodejs (issues sample); kubernetes labels; react/vscode/pytorch/tensorflow/rust labels.
- **Search totals (`type:issue`):** react 14,875; vscode 260,156; next.js 25,815; pytorch 63,154; tensorflow 41,986; nodejs 21,265; TypeScript 43,914; rust 64,870; kubernetes 50,095; pandas 28,713.
- **Bug-label pools (search, quoted label):** vscode `bug` 47,689; rust `C-bug` 21,641; tensorflow `type:bug` 11,994; TypeScript `Bug` 11,668; next.js `bug` 10,024; pandas `Bug` 9,447; react `Type: Bug` 1,687; pytorch `module: crash` 1,149.
- **Rate limits verified in headers:** core 60/hr; search separate bucket 10/min (`X-RateLimit-Limit: 10`, `remaining 9` after each call).

### Coverage decision

- **Accepted (9):** react, next.js, TypeScript, rust, kubernetes, pandas (sample-verified) + vscode, tensorflow, nodejs (search/inventory evidence; first-fetch confirmation required per the <20-labeled-in-5-pages drop rule).
- **Rejected (1):** pytorch — sample 36/36 labeled but labels are triage/module only (`bot-triaged` 34/36), no verified bug/feature/docs/question category label. Do not re-add without a fresh labels probe.
- **Fetch budget for the coder:** ≤5 pages/repo × 9 repos = ≤45 core calls, stop early at 120 labeled/repo; body truncated to 2,000 chars; keep only 9 fields per issue (Day 22 trim-at-fetch lesson).

### Open conflict (recorded in brief §5)

Core quota was already exhausted at probe start, so vscode / tensorflow / nodejs issues samples are unverified in-probe. Resolution order: check `/rate_limit`, fetch only when core `remaining` ≥ 45 (else wait for `reset`); `GITHUB_TOKEN` as fallback; synthetic fallback (seed 42) only if both fail.

## Known gaps / defects

1. Issues samples for vscode / tensorflow / nodejs not probe-verified (quota 403s) — coder confirms on first fetched page (§3 drop rule).
2. Label inventories for react / vscode / pytorch / tensorflow / rust not probe-verified (quota 403s; several repos cap at 100 labels/page) — final label→category counts come from fetched issues, recorded in `data/README.md`.
3. Minority classes `question` / `performance` have verified labels in only 1–2 repos each and may fall under the 50-example rule and be dropped — acceptable, reportable outcome.
4. Probe scripts live only in `/tmp` (not committed) — the numbers above are the record; no re-probe needed.

## Next role's first step (Planner)

Read `research_brief.md` §2 (categories, team rule, classifier, metrics) and §3 (fetch plan) and turn them into `plan.md`: file tree, per-file responsibilities, and the §8 success checklist — deciding the final class set only via the brief's ≥50-example rule, not by inventing labels.
