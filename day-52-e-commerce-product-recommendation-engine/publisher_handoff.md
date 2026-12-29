# Publisher handoff — Day 52 (2026-12-29, STAGING ONLY)

Repo `vinodvicki/60-day-data-ai-portfolio`, branch `main`. NOT pushed
by Stage 6; parent uploads via browser route, one commit per numbered
group in order, binaries first, repo-relative paths preserved. Staged
at `~/workspace/day-52-push/` (13 group dirs + `PUSH_PLAN.md`,
`browser-upload-list.txt`, `push-state.json`, `manifest.json`,
root-new README+CHANGELOG copies, `upload/` copies); staging dir
itself is NOT uploaded. Groups 03–04 replace existing root files;
all others new. Expected live head (verified read-only via GitHub
connector `list_commits`, Day 51 CI-fix commit):
`ddd8b1b9e321f0c5b4cbe0a7cfb6bf7fafc85d83`. Day 52 folder confirmed
absent live (`get_file_contents` on the day path: not found). Live
root README/CHANGELOG blob SHAs match the Day 51 staged root files
byte-for-byte (README `cd926425e0f61dae46a13e36e96f18f962c3c3d9`,
CHANGELOG `2e81ec6f3dc665eac63357882a9aa36b3ba3df6d`), so the local
pre-Day-52 root matched live and the staged root files are a clean
Day 52 superset (diff vs Day 51 root = Day 52 row/paragraph/entry
only). Parent must re-confirm live head before uploading, then verify
the live Day 52 page renders + CI. Do not claim live until verified.
**Total: 13 groups, 67 files (65 day files + root README +
CHANGELOG)**; exact bytes in `PUSH_PLAN.md`/`manifest.json`. Every
file <1 MB. Dotfiles `.gitignore` +
`.pre-commit-config.yaml` are in group 08 — include them. Group 06
has 10 raw extract files (5 quarterly interaction `csv.gz` + 5
description-count `csv.gz`); the 45.6 MB workbook zip/xlsx are
gitignored and NOT staged.

## Licence check (plan §2.1) — footer NOT directly confirmed, flagged

Publisher attempted the UCI 502 licence-footer visual confirmation
2026-12-29 via web fetch of
`https://archive.ics.uci.edu/dataset/502/online+retail+ii`: the
fetched page text (152 lines, crawled 2026-12-29) truncates
immediately after the `## DOI` heading, before any licence section —
the same truncation the researcher recorded. CC BY 4.0 for DOI
10.24432/C5CG6D is corroborated by multiple independent citations of
this exact record/DOI found in web search the same day, and
attribution (Chen 2012 + DOI + CC BY 4.0) is in every doc. Parent:
visually confirm the licence footer in the live browser before
pushing if possible; do not treat this handoff as footer-confirmed.

## Frozen-tree check (PASS)

All README/data-README/insights/methods/root-README-referenced paths
exist on disk (script-checked, 169 markdown link refs, 0 missing):
screenshot (105,582 B), 5 charts, 10 raw extract `csv.gz`, 13
processed CSVs, docs, insights, notebook (14 cells, 0 errors),
LICENSE, src files, requirements. No `.venv/`, caches, `.coverage`,
`__pycache__`, workbook zip/xlsx in upload set; `.gitignore` excludes
`data/raw/*.zip`/`*.xlsx` (and `*_synthetic.json`) but not `data/` or
`*.csv.gz`; both `requirements.txt` copies identical, 13 deps pinned
`==` (Day 51 pins + `openpyxl==3.1.5`); committed `data/` =
2,362,799 B (<5 MB), largest data file
`interactions_2010Q4.csv.gz` 378,925 B (<1 MB).

## Gates

- Orchestrator validate **11/11** (publisher re-run 2026-12-29 from
  portfolio root with the day `.venv` python; pytest 26 passed in
  that run). Note: with the gitignored 45.6 MB workbook zip/xlsx
  present in local `data/raw/`, validate reads 10/11 because the
  validator walks `data/` without honouring `.gitignore`; the 11/11
  run was on the committed-tree equivalent (workbook temporarily
  moved out, SHA-256 verified before/after restore:
  zip `572e3627…e67bfb`, xlsx `bcbe73b3…2e980`). CI validates the
  committed tree, where the workbook is absent.
- pytest **26 passed, coverage 83.26%** (single final figure
  everywhere; optimizer re-run after chart label fixes, 866 stmts,
  145 missed; app.py 21.05%, exercised by smoke, not pytest).
- black/ruff/mypy clean (15 files); offline rebuild byte-identical
  (13/13 processed CSVs, `PYTHONHASHSEED=12345`, tester-verified);
  Streamlit smoke port 8504, HTTP 200 `/` + `/_stcore/health`,
  screenshot 105,582 B (1400×1100) inspected, server killed, port
  verified free; hand-validated popularity P@10 0.100000 /
  NDCG@10 0.063621 exact for customer 12349 (no `src/` imports).
- Leakage guards pass: train-only artefacts, extract max
  2010-11-30 19:35 < 2010-12-01, catalogue item set = train-window
  items, tuning on validation only, test evaluated once.

## Final numbers

Online Retail II (UCI 502, Chen 2012, DOI 10.24432/C5CG6D, CC BY 4.0
— see licence flag above — downloaded 2026-12-29; workbook zip
45,622,418 B / xlsx 45,622,278 B SHA-256 verified, gitignored;
committed derived extract 379,756 basket lines, `synthetic: false`).
**Disjoint cohort**: only sheet `Year 2009-2010`,
`InvoiceDate < 2010-12-01`, zero transaction overlap with Days 10–12.
Cleaned cohort 385,427 lines / 4,239 customers / 3,998 items /
18,192 invoices; median basket 16 distinct items, mean 20.874725;
top-10 items 2.9334% of customer-item pairs, top-100 17.1789%,
top-500 50.9373%; top item bought by 26.9079% of test-train
customers. Temporal next-basket holdout, **1,742 eligible** test
customers (mean relevant basket 25.085534, median 19, repeat share
0.304080, unseen share 0.041031): test primary P@10 popularity
**0.075832** vs item-item CF (β=25, 10 neighbours,
validation-locked) **0.152985** (+0.077153, paired bootstrap 95% CI
[0.070149, 0.085077]) vs own-code implicit ALS (f=32, α=5, λ=0.1)
**0.162629** (+0.086797 [0.079964, 0.094835]); P@5 0.094948 /
0.173594 / 0.188289; NDCG@10 0.092850 / 0.175012 / 0.197128
(differences +0.082162 [0.074097, 0.091579] / +0.104278
[0.094609, 0.114778]); Recall@10 0.039135 / 0.087286 / 0.112333;
HitRate@10 0.481630 / 0.600459 / 0.668197; catalog coverage@10
0.002607 / 0.225756 / 0.225235. New-item discovery slice (1,622
eligible) P@10: popularity 0.029038, **item-item 0.060296 (leads)**,
ALS 0.055179; NDCG@10 0.033861 / 0.075046 / 0.066794. Segments
P@10 (1 basket n=425 / 2–3 n=535 / 4+ n=782): popularity 0.061882 /
0.073645 / 0.084910; ALS 0.148235 / 0.164860 / 0.168926. Cold
customers 701/2,443 (28.69%) served popularity fallback; unseen
relevant 1,793 instances (139 distinct) cap recall. CF vs TF-IDF
related-items Jaccard@10 mean 0.209163, median 0.111111 (n=50).
Validation tuning: item-item P@10 0.197660, ALS 0.198050,
popularity 0.094852 (1,282 eligible); test evaluated once; demo
serves test-train-fitted models, no full-period refit.

Caveats, front and centre everywhere: **wholesale, not consumer
retail** — one UK gift-ware retailer, large baskets, next-basket
reorder prediction not storefront browsing; **purchase ≠
preference** (no ratings/clicks/exposure; reorders are restocking);
**offline P@k ≠ online uplift** (no A/B test, no revenue claim);
Oct–Nov 2010 test window is pre-Christmas seasonality inflating
popularity; identified customers only, one retailer, 2009–2010, not
current or generalisable; disjoint-cohort restriction costs sparser
history; cancellations excluded, never negative feedback; quantity/
price not preference strength; not a production recommender.

Open item carried from optimizer: Dependabot config enumerates only
root + Days 01–12, so no lone Day 52 entry was added; Victor to
decide whether to backfill all days or leave.
