# Day 23 — AI-Powered Bug Report Classifier: Research Brief

**Status:** VERIFIED — researcher probe complete 2026-11-30 (Monday).
**Sector:** Technology & Software, Phase 2 (Days 16–30).
**Roadmap entry (verbatim, build only this):** "Day 23 — AI-Powered Bug Report Classifier. Problem / analysis: Use labeled or synthetic issue tickets to suggest issue categories and owning teams. GitHub deliverable: Simple ticket classifier with confidence scores." Section core skills: GitHub API, NLP, clustering, data engineering. Suggested data: GitHub REST API, publicly available repository metadata.
**Business question:** Given a new bug report's title and body, what kind of issue is it (bug, feature, docs, question, performance) and which team should own it — with a confidence score a triager can trust?

## 1. Data source — verified by probe

- **Source:** GitHub REST API, base URL `https://api.github.com`.
- **Docs / attribution:** https://docs.github.com/en/rest — "GitHub REST API". No API key required for the unauthenticated tier used here. Attribute in README and `data/README.md` as: "Data: GitHub REST API (https://api.github.com), fetched 2026-11-30, unauthenticated."
- **Auth:** none. Optional override: `GITHUB_TOKEN` env var (personal access token, never committed, never written to any file) raises core limit 60 → 5,000 req/hr and search 10 → 30 req/min (documented standard; the probe itself ran unauthenticated). The coder's fetch must work unauthenticated; the token is a fallback only.
- **Probe:** one lean pass in two parts, 2026-11-30, unauthenticated, `Accept: application/vnd.github+json`, `User-Agent: day23-research-probe`. Part 1: 42 HTTP requests (30 core + 10 search + 2 free `rate_limit` calls) across 10 candidate repos. Part 2 (same pass, completing the 4 repos part 1 could not verify — see §1.4): 8 core calls + 8 search calls + 1 free `rate_limit` call. **Total probe: 59 requests, 38 core, 18 search, 3 free.** No example solutions were fetched and nothing was copied; endpoints only.

### 1.1 Endpoints verified (all HTTP 200 unless noted)

| Endpoint | Purpose | Verified behaviour |
|---|---|---|
| `GET /repos/{owner}/{repo}` | Repo metadata | Returns `full_name` (canonical name — use it in every later call, Day 22 §1.5), `stargazers_count`, `forks_count`, `open_issues_count`, `pushed_at`, `archived`. Verified 200 for next.js, pytorch, tensorflow, nodejs, kubernetes, pandas; 403 on quota for react, vscode, TypeScript, rust (see §1.4 — quota, not a repo defect). **Caveat:** `open_issues_count` counts open pull requests too (Day 22 §1.3.2). |
| `GET /repos/{owner}/{repo}/labels?per_page=100` | Label inventory (category + team labels) | Returns up to 100 labels, first page, alphabetical. Verified 200 for next.js (89 labels), nodejs (100), TypeScript (100), kubernetes (100), pandas (100). 403 on quota for react, vscode, pytorch, tensorflow, rust. **Note:** repos with >100 labels exist (nodejs, TypeScript, kubernetes, pandas all hit exactly 100) — the inventory is a sample of the taxonomy, not the whole of it; the coder derives the final label→category counts from the fetched issues themselves, not from this page. |
| `GET /repos/{owner}/{repo}/issues?state=all&per_page=100` | Labeled-issue sample (the training data) | Returns newest 100 issues/PRs mixed. **Must filter out items with a `pull_request` key** (react page 1: 72/100 were PRs; pandas 84/100; kubernetes 79/100). Labeled fraction varies sharply by repo (§1.3) — that variance, not the 200, is the coverage gate. Closed items carry `closed_at`. Newest issue created 2026-11-30 on every sampled repo — data is current. |
| `GET /search/issues?q=repo:{owner}/{repo}+type:issue&per_page=1` | True issue totals | Returns `total_count` (true total, not capped at the 1,000-result pagination cap) and `incomplete_results: false`. `type:issue` excludes pull requests. Verified 200 for all 10 repos. |
| `GET /search/issues?q=repo:{owner}/{repo}+type:issue+label:"{label}"&per_page=1` | Labeled-pool size per category | Same shape; `total_count` = issues ever carrying that label. Verified 200 for 8 label queries (§1.3): bug pools 1,687–47,689. **The label value must be quoted when it contains spaces or a colon** (e.g. `label:"Type: Bug"`, `label:"module: crash"`); unquoted multi-word labels 422. |
| `GET /rate_limit` | Quota check | Free — does not consume quota. |

### 1.2 Rate limits — observed, not assumed

- **Core:** 60 req/hr unauthenticated. **Probe start already read `limit 60, remaining 0, used 60`** — the shared egress IP's hour was exhausted before this probe began (the window reset at epoch 1796049154 = 2026-11-30 06:32:34 PST, observed in the follow-up call). Several core calls still returned 200 interleaved with the 403s, consistent with multiple egress IPs sharing the quota pool — **do not rely on that; treat any 403 as stop-and-wait**.
- **Search:** separate bucket, **10 req/min unauthenticated** — confirmed in the `X-RateLimit-Limit: 10` response header and in `/rate_limit` (`search.limit 10`). After each search call the header read `remaining 9`. Search calls do **not** consume the 60/hr core quota. All 18 probe search calls returned 200.
- **Rule for the coder:** check `/rate_limit` first. If core `remaining` is 0, wait until the `reset` epoch before fetching — do not hammer retries. Pace core calls ~1–2 s apart, search calls ≥ 7 s apart (10/min = 1 per 6 s; 7 s leaves margin). On HTTP 403 with `X-RateLimit-Remaining: 0`, stop and resume after `X-RateLimit-Reset`, picking up from the per-repo cache files. If the core quota is still exhausted at build time, use `GITHUB_TOKEN` (fallback only, never committed); synthetic fallback (§4) only if both fail.
- **Token override:** `GITHUB_TOKEN` env var → core 5,000/hr, search 30/min. Optional, never required, never committed.

### 1.3 Repo coverage — per-repo labeled-issue counts (the gate)

Sample = newest 100 items from `/issues?state=all&per_page=100`, PRs excluded. "Labeled" = ≥1 label on the issue. Search totals are `type:issue` `total_count`.

**Accepted — sample-verified (issues sample HTTP 200):**

| # | Repo (canonical) | Sample issues (non-PR) | Labeled | Labeled % | Top sample labels | Total issues (search) | Bug-label pool (search) |
|---|---|---|---|---|---|---|---|
| 1 | vercel/next.js | 20 | 20 | 100% | invalid link 9, Turbopack 4, Pages Router 2 | 25,815 | 10,024 (`bug`) |
| 2 | pytorch/pytorch | 36 | 36 | 100% | bot-triaged 34, triaged 17, module: nn 6 | 63,154 | — (see rejection note below; `module: crash` pool 1,149) |
| 3 | rust-lang/rust | 28 | 27 | 96% | C-bug 15, T-compiler 16, S-has-mcve 10 | 64,870 | 21,641 (`C-bug`) |
| 4 | kubernetes/kubernetes | 21 | 21 | 100% | needs-triage 17, kind/bug 11, sig/scheduling 5 | 50,095 | 11 (`kind/bug` in sample; pool not search-queried) |
| 5 | pandas-dev/pandas | 16 | 16 | 100% | Needs Triage 12, Bug 9, Docs 2 | 28,713 | 9,447 (`Bug`) |
| 6 | react/react | 28 | 9 | 32% | Status: Unconfirmed 9, Type: Bug 3 | 14,875 | 1,687 (`Type: Bug`) |
| 7 | microsoft/TypeScript | 48 | 18 | 38% | Bug 11, Domain: JS Emit 5 | 43,914 | 11,668 (`Bug`) |

**Accepted — search/inventory evidence only (issues sample HTTP 403 on quota, not a repo defect; first-fetch confirmation required, §1.4):**

| # | Repo (canonical) | Evidence observed 2026-11-30 | Total issues (search) | Bug-label pool (search) |
|---|---|---|---|---|
| 8 | microsoft/vscode | `label:"bug"` search total 47,689; repo metadata 403 (quota) in part 1, labels + issues 403 in part 2 | 260,156 | 47,689 (`bug`) |
| 9 | tensorflow/tensorflow | `label:"type:bug"` search total 11,994; metadata 200 in part 1 (201,868★), labels + issues 403 in part 2 | 41,986 | 11,994 (`type:bug`) |
| 10 | nodejs/node | Label inventory verified 200 in part 1 (100 labels incl. `confirmed-bug`, `feature request`, `doc`); issues sample 403 in part 2 | 21,265 | not search-queried |

**Rejected (coverage gate — 1 repo):**

| Repo | Reason (observed 2026-11-30) |
|---|---|
| `pytorch/pytorch` | Newest-100 sample HTTP 200 with 36/36 labeled — but the labels are **triage/module labels only** (`bot-triaged` 34/36, `triaged` 17, `module: *`, `oncall: *`); **no bug / feature / docs / question category label was observed in the sample**, and the labels endpoint was 403 on quota so no inventory exists to map from. Category ground truth is therefore not verified. The `module: *` labels would map to owning teams, not categories. **Do not re-add without a fresh labels probe.** The only category-ish proxy, `module: crash` (search pool 1,149), is a single weak label, not a category set. |

**Reading the gate:** react (32%) and TypeScript (38%) pass because their bug pools are proven (1,687 / 11,668) — but the coder must page deeper for them (§3: up to 5 pages/repo, stop early at 120 labeled). A repo is usable when labeled issues exist in bulk, even if the newest page is thinly labeled; it is rejected only when no category label is verified at all (pytorch). If any accepted repo yields <20 labeled issues in 5 fetched pages, the coder drops it, records the reason in `data/README.md`, and proceeds with the rest — same gate, applied at fetch time.

### 1.4 Quota incident — what the 403s mean (recorded, not a repo finding)

Part 1 (10 repos × 3 core calls): 13 of 30 core calls returned **HTTP 403 "API rate limit exceeded"** — react metadata + labels, vscode metadata + labels + issues, tensorflow labels + issues, nodejs issues, TypeScript metadata, rust metadata + labels. Part 2 retry (4 repos × 2 core calls): 7 of 8 returned 403; only the kubernetes issues sample succeeded (200). The `/rate_limit` endpoint itself always returned 200 (free). **All 403s are the shared-IP core-quota exhaustion (§1.2), not repo defects:** no repo returned 404, and every repo's search bucket (separate quota) returned 200 with a large `total_count`. The three search/inventory-evidence repos in §1.3 are therefore accepted conditionally — the coder confirms their labeled fraction on the first fetched page, and drops any that fails the <20-in-5-pages rule.

### 1.5 Known API limitations (recorded, to be stated in the README)

1. **The issues list mixes PRs and issues.** Any training row must drop items with a `pull_request` key first (72–84% of the newest 100 are PRs on react/pandas/kubernetes).
2. **Labels are per-repo taxonomies.** There is no universal "bug" label — it is `bug`, `Bug`, `C-bug`, `kind/bug`, `Type: Bug`, `type:bug` across repos (§2.1). The category mapping is a per-repo rule, applied identically at train and predict time.
3. **Newest-first sampling is a recency bias.** Training rows come from the newest pages only; older label conventions (e.g. retired labels) are under-represented. State this in the README; do not page back months to "fix" it — the fetch budget forbids it.
4. **Search returns at most 1,000 results for pagination, but `total_count` is the true total.** The coder needs counts only from search, never pages beyond the first.
5. **Label inventories are capped at 100/page** and several repos hit exactly 100 — the inventory page is a taxonomy sample, not the whole taxonomy. The final label→category counts come from the fetched issues, recorded in `data/README.md`.
6. **Issue bodies can be very large** (sample text lengths: median 1,837–3,623 chars, and long bodies run far longer). Trim at fetch time (§3) — Day 22 lesson: raw release bodies cost 10.7 MB before trimming.
7. **No assignee/owner endpoint is used.** "Owning team" is suggested from area/module/domain labels on the issue itself (§2.2), not from GitHub teams — a documented heuristic, not a lookup.

## 2. Definitions (roadmap entry only — no models beyond the simple classifier)

Reference date for all windows: **2026-11-30** (probe/fetch date). Text = `title + " " + body` per issue, body truncated to 2,000 chars at fetch time.

### 2.1 Issue categories — fixed set of 5, label→category mapping

Categories to predict: **bug, feature, documentation, question, performance**. Mapping is applied to an issue's label names (case-insensitive), first match wins, in this priority order — **bug > performance > feature > documentation > question** (so a `Bug` + `Performance` issue trains as `bug`, not `performance`):

| Category | Match rule on normalized label name (lowercased, stripped) | Verified labels behind the rule (probe-observed) |
|---|---|---|
| bug | equals/contains `bug`, or starts with `c-bug`, `kind/bug`, `type:bug`, or equals `confirmed-bug` | next.js `bug`; pandas `Bug`; TypeScript `Bug`; rust `C-bug` (15 in sample); kubernetes `kind/bug` (11); react `Type: Bug` (pool 1,687); tensorflow `type:bug` (pool 11,994); vscode `bug` (pool 47,689); nodejs `confirmed-bug` |
| performance | contains `performance` or `perf` | next.js `Performance` (in 89-label inventory) |
| feature | contains `feature`, `enhancement`, or `improvement` | next.js `Improvement`; pandas `Enhancement`; TypeScript `Possible Improvement`; kubernetes `kind/feature` (3 in sample); nodejs `feature request` |
| documentation | contains `doc` | next.js `Documentation`; pandas `Docs`; TypeScript `Docs` |
| question | contains `question` or `discussion`, or equals `discuss` | TypeScript `Discussion` (in 100-label inventory); nodejs `discuss` |

Issues with **no** matching label are **excluded from training** (not forced into an "other" class) — the classifier learns only from explicitly categorized tickets. Multi-label issues take the single highest-priority matching category. The coder records the final per-category support counts in `data/README.md`; any category with **<50 training examples after pooling is dropped from the model and reported as dropped** (expected thin classes: `question` and `performance`, which have verified labels in only 1–2 repos each — see §5 risks).

### 2.2 Owning-team suggestion rule (label→team mapping, heuristic — not learned)

Team is suggested from the issue's **area labels**, first match in this per-repo order; if no area label is present, the team is the repo default:

| Repo | Area-label pattern → team name | Default team (no area label) |
|---|---|---|
| kubernetes/kubernetes | `sig/*` → the SIG name, e.g. `sig/scheduling` → "Scheduling SIG"; `wg/*` → the working-group name | "Kubernetes Core" |
| vercel/next.js | area labels (`Turbopack`, `Pages Router`, `Webpack`, `App Router`, …) → the label itself as team | "Next.js Core" |
| microsoft/TypeScript | `Domain: *` → the domain, e.g. `Domain: Parser` → "Parser" | "TypeScript Core" |
| pandas-dev/pandas | component labels (`Groupby`, `IO SQL`, `Indexing`, `Datetime`, …) → the label itself as team | "Pandas Core" |
| rust-lang/rust | `A-*` → the area, e.g. `A-LLVM` → "LLVM"; `T-*` → the team, e.g. `T-compiler` → "Compiler Team" | "Rust Core" |
| react/react | no area label verified in the probe sample (`Status:` / `Type:` only) → default | "React Core" |
| microsoft/vscode, tensorflow/tensorflow, nodejs/node | area labels as found in the fetched data, documented in `data/README.md` at build time (vscode uses area labels such as `editor-*`; the coder records the actual pattern observed) | "VS Code Core" / "TensorFlow Core" / "Node.js Core" |

Report **team coverage** = share of training issues carrying an area label (vs falling back to the default). The team suggestion is a transparent rule shown alongside the prediction — never presented as a model output.

### 2.3 Classifier approach (simple, standard — per the roadmap)

- **Model:** TF-IDF vectorizer (word n-grams 1–2, `max_features=5000`, `sublinear_tf=True`, English stop words removed) + **LogisticRegression** (`multi_class` multinomial, `C=1.0`, `max_iter=1000`, `class_weight="balanced"`). One model, trained once on the pooled labeled set. No deep learning, no embeddings, no clustering beyond the label taxonomy — the roadmap asks for a *simple* ticket classifier.
- **Baselines (notebook only, for context):** majority-class baseline, and a MultinomialNB baseline on the same TF-IDF features. The LogisticRegression model must beat both on macro-F1 or the result is reported as "not better than baseline".
- **Inputs:** title + truncated body (§3). **Targets:** category (§2.1). Team is rule-based (§2.2), not predicted.
- **Confidence score:** the predicted class's probability from `predict_proba` (softmax over classes), 0–1. Displayed as a percentage with the predicted category. **Low-confidence rule:** max probability < 0.50 → the app flags the prediction "uncertain — needs human triage" and still shows the top-2 classes with their probabilities. Top-2 display is mandatory in the app (a triager needs the runner-up).

### 2.4 Evaluation metrics

- **Train/test split:** stratified 80/20 split by category, `random_state=42`. Stratification is required — the classes are imbalanced (bug dominates).
- **Primary metrics (held-out test set):** accuracy; **per-class precision, recall, F1**; **macro-F1** (the headline metric — it punishes ignoring minority classes); support (n) per class. Confusion matrix, plotted and saved as a chart.
- **Calibration sanity (mandatory):** 10 equal-width confidence bins on the test set; per bin, mean predicted confidence vs observed accuracy; report the **maximum |confidence − accuracy| gap** and the share of test predictions with confidence ≥0.80 and <0.50. If the max gap exceeds 0.15, report it as a limitation in `insights_summary.md` — no recalibration is required for this day (do not add Platt/isotonic scaling without a plan change).
- **Stability check (notebook):** 5-fold stratified cross-validation on the training set, mean ± std accuracy. If CV accuracy differs from test accuracy by >10 points, flag it in the report.
- **Manual validation (tester):** one metric hand-checked from the committed CSVs (e.g. recompute one class's precision by hand from the confusion matrix) — per the portfolio standard.

### 2.5 Train/test split design (summary for the planner)

Pool all labeled issues from the accepted repos (§1.3) after the ≥50 rule (§2.1); shuffle with seed 42; stratified 80/20. Expected pool: ~600–900 labeled issues (5 pages/repo × 9 repos, §3). If the pool lands under 300 rows, the planner may cut the fetch to the 6 sample-verified repos only and note it — do not page deeper than 5 pages/repo to chase rows (core budget, §3).

## 3. Fetch plan for the coder (fits unauthenticated)

Per repo, one fetch pass (9 accepted repos — pytorch excluded, §1.3):

| Call | Count/repo | Bucket |
|---|---|---|
| `GET /repos/{r}/issues?state=all&per_page=100&page=1..5` | ≤5 | core |
| **Total** | **≤45 core** | (15 spare of the 60/hr budget) |

- **Stop-early rule:** stop paging a repo once it reaches **120 labeled issues**; never fetch more than 5 pages/repo. Expected yield per repo (from §1.3 sample rates): react ~45, next.js ~100, TypeScript ~90, rust ~135→ capped 120, kubernetes ~105, pandas ~80, vscode/tensorflow/nodejs unknown — confirm on page 1.
- **Drop rule:** a repo yielding **<20 labeled issues in 5 pages is dropped**; record the reason in `data/README.md`, proceed with the rest.
- **Fields to keep per issue (trim at fetch time — Day 22 lesson):** `number`, `title`, `body` (truncated to **2,000 chars**), `labels` (names only), `state`, `created_at`, `closed_at`, `comments`, `repo` (canonical full name), `html_url`. **Drop everything else** — in particular the full `user` object (keep `user.login` only), `assignees`, `reactions`, `timeline_url`, `url`/`repository_url` API links. One raw JSON per repo: `data/raw/<repo-slug>_issues.json` (e.g. `react_issues.json`), expected ~150–300 KB each, total <3 MB — inside the portfolio data rule (<1 MB/file, <5 MB/day folder).
- **Pagination strategy:** page 1..5 only, `state=all`, `per_page=100`; follow no `Link` headers beyond page 5. Filter PRs (`pull_request` key) and unlabeled issues at fetch time; keep a per-repo fetch log (pages fetched, items seen, PRs dropped, unlabeled dropped, labeled kept) in `data_source.json`.
- **Cache / offline fallback:** fetch once, write the trimmed raw JSONs; pipeline supports `--offline` / `--use-cache` to rebuild processed data from committed raw files with no network. `data_source.json` records fetch date, endpoint list, repos, per-repo kept counts, and `synthetic: false`.
- **No search calls in the coder fetch.** Search was the researcher's sizing tool only; the training rows come from `/issues` pages.

## 4. Synthetic fallback (only if the API is unreachable at build time)

- **Trigger:** core quota still exhausted after waiting for `X-RateLimit-Reset` AND no `GITHUB_TOKEN` available, or the API returns 403/429 on every attempt. The probe proved the API reachable (all search calls 200; 13 of 38 core calls 200 despite a pre-exhausted quota), so this is a contingency only.
- **Parameters:** seed **42**; ~900 synthetic tickets across the 5 categories (§2.1) with plausible title/body text generated from per-category templates (bug: crash/error/regression phrasing; feature: "add support for…"; docs: "docs missing/incorrect…"; question: "how do I…"; performance: "slow / memory…"); titles 4–12 words, bodies 30–200 words; category proportions mirroring the observed pools (bug ~55%, feature ~20%, docs ~12%, question ~7%, performance ~6%); team labels drawn from the §2.2 area-label patterns per repo.
- **Labelling:** files `data/raw/*_synthetic.json`, same schema as the real raw files; `data_source.json` records `synthetic: true` + `seed: 42`; README + dashboard carry a visible "synthetic fallback data" label. Synthetic files must **never overwrite** real raw files.
- **Honesty rule:** synthetic text is template-generated for this project — no real issue titles or bodies are copied from any repo.

## 5. Risks & open conflict

- **Thin minority classes:** `question` (verified labels: TypeScript `Discussion`, nodejs `discuss`) and `performance` (verified: next.js `Performance`) may land under 50 examples and be dropped by the §2.1 rule, leaving a 3-class model (bug/feature/docs). That is an acceptable, reportable outcome — do not invent labels to save a class.
- **Recency bias:** newest-5-pages sampling (§1.5.3) over-represents current label conventions.
- **Low labeled fractions:** react (32%) and TypeScript (38%) need the full 5 pages for ~45–90 rows each; if either drops under the <20 rule, the pool shrinks but stays viable on the other repos.
- **Shared-IP quota:** the coder's fetch may hit the same pre-exhausted core quota the probe hit; the wait-for-reset + token order in §1.2 is the mitigation.

### Open conflict (one)

**Core quota was already exhausted when the probe started** (`remaining 0, used 60` at 06:03 PST; reset 06:32:34 PST), so 18 of 38 core probe calls returned 403 and three accepted repos (vscode, tensorflow, nodejs) could not have their issues samples verified in-probe. Resolution order for the coder: (1) check `/rate_limit` and fetch only when core `remaining` ≥ 45 (the §3 budget); if 0, wait until the `reset` epoch — the probe proves the window does reset within the hour; (2) use `GITHUB_TOKEN` if waiting is impractical; (3) synthetic fallback (§4) only if both fail. The three conditionally accepted repos are confirmed or dropped on their first fetched page (§3 drop rule) — no re-probe is needed.

## 6. Data terms / attribution

- GitHub REST API: https://docs.github.com/en/rest — public repo metadata is public data; no key required at this volume. Rate limits: core 60 req/hr unauthenticated (5,000/hr with token); search 10 req/min unauthenticated (30/min with token). Quotas confirmed live 2026-11-30 (§1.2).
- Attribution line (README + `data/README.md` + dashboard footer): "Data: GitHub REST API (https://api.github.com), fetched 2026-11-30. Issue text © the respective project owners and reporters; GitHub and the GitHub logo are trademarks of GitHub, Inc."
- No personal data is fetched beyond public GitHub usernames (`user.login` only); no emails, no private repos. Issue bodies are public text; the raw files keep them trimmed to 2,000 chars.

## 7. Verification status

- [x] Endpoints confirmed against the live API 2026-11-30 (probe: 59 requests — 38 core, 18 search, 3 free `rate_limit`; all 18 search calls HTTP 200; 18 core calls HTTP 200, 20 HTTP 403 on quota — see §1.4).
- [x] Rate limits confirmed from live headers + `/rate_limit` (core 60/hr, search 10/min, separate buckets; search `remaining 9` after each call).
- [x] Per-repo coverage verified for 6 repos by issues sample (labeled counts in §1.3) and for 3 more by search/inventory evidence; 1 repo rejected with a reason (pytorch, §1.3).
- [x] Search label-quotient form verified (quoted labels with spaces/colons return 200 with true `total_count`).
- [x] Canonical-name rule carried from Day 22 (`react/react`, not `facebook/react` — search on the old name 422s).
- [ ] Issues samples for vscode / tensorflow / nodejs **not** probe-verified (quota 403s) — coder to confirm on first fetched page per the §3 drop rule.
- [ ] Label inventories for react / vscode / pytorch / tensorflow / rust **not** probe-verified (quota 403s; >100-label repos cap at 100/page) — final label→category counts come from the fetched issues, recorded in `data/README.md`.
