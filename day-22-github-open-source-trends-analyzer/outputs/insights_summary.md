# Day 22 — GitHub Open-Source Trends Analyzer: Insights

**Fetch date:** 2026-11-29. **Repos:** 10 flagship open-source projects.
**Source:** GitHub REST API, unauthenticated. Every number below is
traceable to `data/processed/repo_summary.csv`,
`issue_activity.csv`, `releases.csv` or `momentum.csv`.

## Per-repo briefs

| Repo | Stars | Stars/yr | Closure rate | Median days to close | Releases 12mo | Momentum (push · rel · issues · contrib) | Most notable signal |
|---|---|---|---|---|---|---|---|
| rust-lang/rust | 122,578 | 7,450 | 82.8% | 0.30 (n=3) | 16 | **95.3** (100 · 100 · 100.0 · 76.4) | Top momentum; broadest contributor base (9,087) |
| nodejs/node | 124,027 | 10,329 | 97.1% | 0.04 (n=3) | 63 | **95.1** (100 · 100 · 100.0 · 75.6) | 63 releases/yr; latest "stable" tag is an alpha (API marks it prerelease=false) |
| vercel/next.js | 143,831 | 14,172 | 95.6% | 0.00 (n=7) | 12 | **94.4** (100 · 100 · 100.0 · 72.2) | 4th-highest stars/year growth proxy (14,172) after react, tensorflow and vscode |
| microsoft/vscode | 195,838 | 17,425 | 92.8% | 0.05 (n=6) | 70 | **92.5** (100 · 100 · 95.0 · 68.9) | Most releases (70) and most issues (260,079); 8,214 opened in 90 days |
| pytorch/pytorch | 105,732 | 10,271 | 76.9% | 0.05 (n=2) | 8 | **88.5** (100 · 80 · 88.4 · 82.2) | Lowest lifetime closure rate; broadest spread (top-10 share 35.6%) |
| kubernetes/kubernetes | 129,352 | 10,363 | 96.3% | 0.00 (n=1) | 45 | **88.0** (80 · 100 · 98.3 · 72.3) | Push 2 days old — the only top-6 repo not pushed in the last day |
| pandas-dev/pandas | 50,663 | 3,115 | 94.8% | 0.50 (n=3) | 9 | **87.9** (100 · 80 · 100.0 · 64.6) | Fewest stars, slowest stars/year — but fully responsive on issues |
| microsoft/typescript | 111,946 | 8,990 | 88.6% | 0.47 (n=8) | 3 | **78.3** (100 · 40 · 100.0 · 66.4) | Only 3 releases in 12 months; latest stable is 101 days old |
| react/react | 252,931 | 18,712 | 94.0% | — (n=0) | 31 | **73.0** (80 · 100 · 42.8 · 66.5) | Most stars, 9th on momentum — no closed issue in the newest-100 sample |
| tensorflow/tensorflow | 201,827 | 18,247 | 99.0% | — (n=0) | 1 | **61.2** (100 · 20 · 50.0 · 68.7) | 1 release in 12 months (268 days since v2.21.0); lowest momentum |

Median days to close is labelled "median days to close, most recent 100
issues" everywhere. "—" means the newest-100 sample contained no closed
non-PR issue, so no median exists.

## Finding 1 — Momentum concentrates in runtimes and the Rust toolchain, not in the most-starred repos

The top three — rust-lang/rust (95.3), nodejs/node (95.1),
vercel/next.js (94.4) — all pushed within the last day and all shipped
12+ stable releases in the last 12 months, with issue-responsiveness
scores of 100.0. Meanwhile the two most-starred projects sit at the
bottom: react/react (252,931 stars, momentum 73.0, rank 9) and
tensorflow/tensorflow (201,827 stars, momentum 61.2, rank 10). Stars
measure accumulated attention; momentum measures what happened lately.
Chart: `04_maintenance_momentum.png`.

## Finding 2 — The broadest ecosystems are the ML frameworks, but bots do much of the "contributing"

pytorch/pytorch has the lowest top-10 share of top-100 contributions
(35.6%, contributor breadth 82.2) and the largest contributor count
among the ML frameworks (7,380); rust-lang/rust has the largest
contributor base outright (9,087). But the top-contributor tables are
bot-heavy: tensorflow's top contributor is `tensorflower-gardener`
(60,620 contributions), kubernetes' is `k8s-ci-robot` (27,325),
rust's is `bors` (49,317), pytorch's is `pytorchmergebot`. The
top-10 share is therefore partly a measure of automation, not of human
concentration — read it as "share of top-100 contributions", as
labelled. Chart: `01_stars_and_growth.png`.

## Finding 3 — Releases and issues move in opposite directions at the extremes

The fastest releasers are also the busiest issue queues: vscode shipped
70 stable releases in 12 months and opened 8,214 issues in 90 days
(260,079 lifetime); nodejs shipped 63 releases and keeps a small open queue (626 open of 21,262 total, 97.1% closure). At the other end,
tensorflow shipped 1 release in 12 months yet closes 99.0% of its
issues lifetime — maintenance effort there is going into triage, not
shipping. TypeScript is the middle case to watch: 3 releases in 12
months, latest stable 101 days old, while its issue responsiveness
stays at 100.0. Chart: `02_issue_activity.png`,
`03_release_cadence.png`.

## Recommendation — watch TypeScript's release cadence and React's issue responsiveness next quarter

If TypeScript's cadence stays at ~3 releases a year while its issue
volume holds (493 opened in 90 days), its momentum will keep sliding
from the release-cadence sub-score even though nothing else is wrong —
a clean early-warning signal. And React's issue-responsiveness score
(42.8) rests on an empty median sample (n=0 closed issues in the
newest 100); re-check next quarter whether that is a sampling artefact
of a PR-heavy front page or a real slowdown in closing issues. Neither
observation is a recommendation to use or avoid any project.

## Rejected repos — why five flagship projects are absent

python/cpython, torvalds/linux, golang/go, django/django and
apache/spark publish zero GitHub releases and/or zero GitHub issues
(CPython ships releases via python.org; Linux uses mailing lists and
kernel.org; Go ships via go.dev; Django uses Trac; Spark uses JIRA).
They fail the coverage gate (metadata + ≥1 release + issue data +
contributor data must all be present), so they are excluded by design —
their absence is itself a finding about how flagship projects use
GitHub.

## Limitations

- Stars are a point-in-time count — no star-history endpoint exists;
  stars/year is a growth proxy, not measured growth.
- Median days to close comes from the newest 100 issues only, and those
  are mostly pull requests: sample sizes are 0–8 closed non-PR issues
  per repo (thin where n<5; react and tensorflow have n=0, so no
  median). Treat the medians as indicative, not precise.
- Release cadence counts stable releases only, from page 1 (100
  newest). Node's latest "stable" release is the tag
  `v27.0.0-alpha.0.2.0` because GitHub marks it `prerelease: false`.
- 90-day closure ratios are capped at 1.0; closed-last-90d counts
  issues opened before the window.
- The momentum score is a fixed-weight formula, not a prediction and
  not a machine-learning model.
- Data: GitHub REST API (https://api.github.com), fetched 2026-11-29.
  Repository data © the respective project owners; GitHub and the
  GitHub logo are trademarks of GitHub, Inc.
