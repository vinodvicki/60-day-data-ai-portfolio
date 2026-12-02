# Checkpoint — Stage 2 Planner, Day 24 (Software Adoption Trend Dashboard)

**Stage:** 2 of 6 — Planner. **Date:** 2026-12-01. **Status:** plan.md FROZEN.

## Files changed

- `plan.md` — full build plan written (was a scaffold placeholder), source of truth for the build. Structure follows the Day 23 plan precedent (§1 problem through §8 success checklist, plus §9–§13).
- `checkpoint-stage2-planner.md` — this file.

No code written, no GitHub writes, no live API calls (planner role only).

## Gate result — threshold sanity check (Day 23 lesson, plan §0)

**PASS — no item excluded. Rule decided: NO minimum-support / threshold rule applies to items; all 17 retained unconditionally.**

Checked against every candidate's smallest probed count (2025 new-repo count, brief §1.3):

- Languages: JavaScript 7,322,585; Python 6,865,435; TypeScript 4,500,458; Java 2,630,674; C# 1,080,086; Go 389,466; Kotlin 355,777; Rust 243,503; Swift 152,988.
- Frameworks: React 65,704; Next.js 35,361; Spring Boot 13,765; Flask 12,056; Django 8,364; Laravel 6,748; Angular 5,887; Vue 4,322 (smallest in the whole set).
- Smallest count Vue 4,322 is 86× the Day 23 ≥50 collapse threshold, 173× the amended ≥25 rule, 216× the ≥20 danger threshold. A ≥50, ≥25, or ≥20 rule would each exclude zero items, so none is imposed. Vue is flagged (topic undercount, lower bound), not rejected; a missing flagship drops health indicators / momentum (not computed, reason recorded), never the item.

## Gate result — call-plan decision (plan §3)

**ADOPTED: the 51-search-call plan (34 core + 51 search). The ≤30 search-call cut is REJECTED.** Search is a rate limit (10/min), not an hourly total, so 51 calls ≈ 6 min paced. The only honest ≤30 cut would drop the 2023 window or drop Swift + Vue and lose the 3-year CAGR. Pacing: search ≥ 7 s apart, core ~1–2 s apart, fetch only when core `remaining` ≥ 40 (check `/rate_limit` first), back off 60 s on 429, stop and wait for the reset time in headers on core 403 — never hammer retries.

## Frozen scope (plan §3–§4)

- 9 languages + 8 frameworks, flagships per brief §1.4 (cpython + react verified; coder verifies the other 15 on first fetch).
- Frozen processed set (one live pipeline build): `data/processed/new_repo_counts.csv` (51 rows), `indicators.csv` (17 rows), `flagship_health.csv` (17 rows), `clusters.csv` (17 rows), `nlp_terms.csv` (top 10/item + top 15 overall), plus `data/data_source.json`. No SQLite DB, no serialized model file.
- Charts (exactly 4): `01_trend_new_repos.png`, `02_momentum_ranking.png`, `03_cluster_scatter.png`, `04_nlp_top_terms.png`; screenshot `screenshots/dashboard.png`.
- Indicators frozen per brief §2: YoY, cohort share (within-group only), 3-year CAGR, momentum `100 × (0.40·growth_norm + 0.25·scale_norm + 0.20·cadence_norm + 0.15·recency)` with growth clipped [−0.50, +2.00]; k-means k=3, `random_state=42`, 7 standardised features, silhouette reported, labels after centroid inspection; NLP descriptive-only (unigram/bigram, corpus sizes per item).

## Known gaps (from the researcher, carried into plan §3/§9)

- Only 2/17 flagships verified (cpython, react); coder verifies the other 15 on first fetch per the skip rule.
- 2023/2024 windows probed only for Python/JavaScript (+ 2024 TypeScript); coder fetches the rest on first run.
- **Planner catch, plan §12 item 5:** the brief's printed 9-language 2025 total (23,297,469) does not equal the sum of its nine listed 2025 counts (23,540,972; difference 243,503 = exactly the Rust count). Plan rule: cohort shares are computed at build time from the fetched counts, not copied from the brief's printed total/shares. Framework total (152,207) sums correctly.

## Next role's first step (Coder)

Read `research_brief.md` + `plan.md`, then create the venv and build `src/data_pipeline.py` first: check `/rate_limit`, fetch only when core `remaining` ≥ 40, run the 34-core + 51-search fetch paced per plan §3, trim fields at fetch time (release bodies ≤ 2,000 chars), and write the 17 raw JSONs + `search_counts.json` before building the 5 frozen processed CSVs.
