# Day 23 — AI-Powered Bug Report Classifier: Build Plan

**Status:** FROZEN — planner, 2026-11-30. **Amended 2026-11-30 (planner fix-up, see §12 item 6):** minimum-support threshold 50 → 25 and TypeScript `Suggestion` → feature; the delivered model is 2-class (bug vs feature).
**Source:** roadmap entry (Technology & Software, Phase 2, Days 16–30) +
`research_brief.md`. No extra web searches. Describe only what the
roadmap lists: use labeled or synthetic issue tickets to suggest issue
categories and owning teams; deliverable is a simple ticket classifier
with confidence scores. No deep learning, no embeddings, no clustering
beyond the label taxonomy — the roadmap asks for a *simple* classifier.

## 1. Problem

Every large open-source project receives a stream of new issue tickets
that a human triager must read, categorise, and route to the right team.
The labels that make that routing fast already exist on past tickets —
but only as per-repo taxonomies (`bug` in one repo, `C-bug` in another,
`kind/bug` in a third), and only on a fraction of new arrivals. A new
reporter typing a title and body gets no guidance at all. The questions
this day answers:

1. Given a new issue's title and body, what kind of issue is it — bug,
   feature, documentation, question, or performance — and how confident
   is the classifier?
2. Which team should own it, suggested transparently from the issue's
   area labels (not presented as a model output)?
3. How much can a triager trust the confidence scores — are they
   calibrated, and which classes does the model confuse?

## 2. Audience / decision-maker

An open-source maintainer or triager deciding how to route incoming
tickets, and any reader who wants a plain, sourced picture of how far a
simple text classifier gets on real GitHub issue data. This is an
educational analytics prototype, not a production triage system: every
prediction below 0.50 confidence is flagged "uncertain — needs human
triage", and the team suggestion is a documented label rule, not a
learned prediction.

## 3. Data

- Source: GitHub REST API, `https://api.github.com`, no key required
  (brief §1). Optional `GITHUB_TOKEN` env var (personal access token,
  never committed, never written to any file) raises core 60 → 5,000
  req/hr and search 10 → 30 req/min. The fetch must work
  unauthenticated; the token is a fallback only.
- 9 repos, canonical names only (brief §1.3, §1.5 — `react/react`, not
  `facebook/react`; search on the old name 422s): vercel/next.js,
  rust-lang/rust, kubernetes/kubernetes, pandas-dev/pandas, react/react,
  microsoft/TypeScript (sample-verified) + microsoft/vscode,
  tensorflow/tensorflow, nodejs/node (search/inventory evidence only —
  first-fetch confirmation required, §3.1). Do NOT re-add
  pytorch/pytorch (brief §1.3: sample 36/36 labeled but triage/module
  labels only, no verified category label — do not re-add without a
  fresh labels probe).
- Reference date for all windows: **2026-11-30** (probe/fetch date).
- **Quota-conflict resolution order (brief §5, carried verbatim —
  the coder follows this order, no improvisation):** (1) check
  `GET /rate_limit` first and fetch only when core `remaining` ≥ 45
  (the §3.1 budget); if 0, wait until the `reset` epoch — the probe
  proves the window does reset within the hour (reset observed
  2026-11-30 06:32:34 PST); (2) use `GITHUB_TOKEN` if waiting is
  impractical; (3) synthetic fallback (§3.2) only if both fail. On
  HTTP 403 with `X-RateLimit-Remaining: 0`, stop and resume after
  `X-RateLimit-Reset`, picking up from the per-repo cache files —
  never hammer retries. Pace core calls ~1–2 s apart.
- Fetch budget (brief §3): `GET /repos/{r}/issues?state=all&
  per_page=100&page=1..5` only — **≤5 pages/repo × 9 repos = ≤45 core
  calls** (15 spare of the 60/hr budget). **Stop-early rule:** stop
  paging a repo once it reaches **120 labeled issues**; never fetch
  more than 5 pages/repo. **Drop rule:** a repo yielding **<20 labeled
  issues in 5 pages is dropped**; record the reason in `data/README.md`
  and proceed with the rest. **No search calls in the coder fetch** —
  search was the researcher's sizing tool only; training rows come from
  `/issues` pages. Expected pool: ~600–900 labeled issues. If the pool
  lands under 300 rows, the coder may cut the fetch to the 6
  sample-verified repos only and note it — do not page deeper than 5
  pages/repo to chase rows.
- Fields kept per issue, trimmed at fetch time (Day 22 lesson — raw
  bodies cost megabytes untrimmed): `number`, `title`, `body`
  (truncated to **2,000 chars**), `labels` (names only), `state`,
  `created_at`, `closed_at`, `comments`, `repo` (canonical full name),
  `html_url`. **Drop everything else** — in particular the full `user`
  object (keep `user.login` only), `assignees`, `reactions`,
  `timeline_url`, `url`/`repository_url` API links. Filter out items
  with a `pull_request` key before any counting (72–84% of the newest
  100 are PRs on react/pandas/kubernetes). One raw JSON per repo:
  `data/raw/<repo-slug>_issues.json` (e.g. `react_issues.json`),
  expected ~150–300 KB each, total <3 MB — inside the portfolio data
  rule (<1 MB/file, <5 MB/day folder).
- Pipeline supports `--live | --offline | --use-cache`: live fetches
  once and writes the trimmed raw cache; offline rebuilds processed
  data from the committed raw files with no network and must NOT
  clobber an existing `data_source.json` (Days 2/6 lesson). Keep a
  per-repo fetch log (pages fetched, items seen, PRs dropped, unlabeled
  dropped, labeled kept) in `data_source.json`, which records fetch
  date, endpoint list, repos, per-repo kept counts, and
  `synthetic: false` (or `synthetic: true` + `seed: 42` when the
  synthetic fallback is used).
- Synthetic fallback (brief §4, seed **42**) only to clearly-marked
  `data/raw/*_synthetic.json` files, same schema as the real raw
  files, never overwriting real raws; `data_source.json` records
  `synthetic: true` + `seed: 42`, and the README + dashboard carry a
  visible "synthetic fallback data" label. ~900 template-generated
  tickets across the 5 categories (bug ~55%, feature ~20%, docs ~12%,
  question ~7%, performance ~6%); titles 4–12 words, bodies 30–200
  words; team labels drawn from the §3.1 area-label patterns. Synthetic
  text is template-generated for this project — no real issue titles or
  bodies are copied from any repo. The probe proved the API reachable,
  so this is a contingency only.
- Known API limitations, stated in the README (brief §1.5): the issues
  list mixes PRs and issues (drop `pull_request` items); labels are
  per-repo taxonomies with no universal "bug" label (the category
  mapping is a per-repo rule, applied identically at train and predict
  time); newest-first sampling is a recency bias (newest 5 pages only;
  do not page back months to "fix" it); search returns at most 1,000
  results for pagination but `total_count` is the true total (counts
  only — the coder needs no search pages); label inventories are capped
  at 100/page (the inventory is a taxonomy sample, not the whole
  taxonomy — final label→category counts come from the fetched issues,
  recorded in `data/README.md`); issue bodies can be very large (trim
  at fetch time); "owning team" is suggested from area/module/domain
  labels on the issue itself, not from GitHub teams — a documented
  heuristic, not a lookup.
- Attribution everywhere: "Data: GitHub REST API
  (https://api.github.com), fetched 2026-11-30. Issue text © the
  respective project owners and reporters; GitHub and the GitHub logo
  are trademarks of GitHub, Inc."

### 3.1 Definitions (copied from brief §2 — the coder implements these exactly)

Text = `title + " " + body` per issue, body truncated to 2,000 chars at
fetch time.

**Issue categories — fixed candidate set of 5, label→category mapping.**
Categories to predict: **bug, feature, documentation, question,
performance**. Mapping is applied to an issue's label names
(case-insensitive), first match wins, in this priority order —
**bug > performance > feature > documentation > question** (so a `Bug` +
`Performance` issue trains as `bug`, not `performance`):

| Category | Match rule on normalized label name (lowercased, stripped) | Verified labels behind the rule (probe-observed) |
|---|---|---|
| bug | equals/contains `bug`, or starts with `c-bug`, `kind/bug`, `type:bug`, or equals `confirmed-bug` | next.js `bug`; pandas `Bug`; TypeScript `Bug`; rust `C-bug` (15 in sample); kubernetes `kind/bug` (11); react `Type: Bug` (pool 1,687); tensorflow `type:bug` (pool 11,994); vscode `bug` (pool 47,689); nodejs `confirmed-bug` |
| performance | contains `performance` or `perf` | next.js `Performance` (in 89-label inventory) |
| feature | contains `feature`, `enhancement`, or `improvement`, or equals `suggestion` (exact match only — added 2026-11-30, see §12 item 6) | next.js `Improvement`; pandas `Enhancement`; TypeScript `Possible Improvement`; kubernetes `kind/feature` (3 in sample); nodejs `feature request`; TypeScript `Suggestion` (11 in the 2026-11-30 fetch, 10 net new — the repo's feature-request label) |
| documentation | contains `doc` | next.js `Documentation`; pandas `Docs`; TypeScript `Docs` |
| question | contains `question` or `discussion`, or equals `discuss` | TypeScript `Discussion` (in 100-label inventory); nodejs `discuss` |

Issues with **no** matching label are **excluded from training** (not
forced into an "other" class). Multi-label issues take the single
highest-priority matching category.

**Final class set — decided ONLY by the ≥25-example rule, at build
time, never by the planner.** After pooling, any category with **<25
training examples is dropped from the model and reported as dropped**
in `data/README.md` and `outputs/insights_summary.md`. **Do not invent
labels to save a class, and do not add a class the rule did not earn.**
The coder records the final per-category support counts in
`data/README.md`; the tester and optimizer reuse those counts verbatim.

**Verified outcome on the 2026-11-30 fetch (680 labeled issues, see
§12 item 6):** the delivered model is **2-class — bug (323) vs feature
(46)**, 369 training rows. Dropped: performance (13), documentation
(13), question (6); 279 labeled issues carry no category label and are
excluded from training. The original ≥50 rule left a 1-class model (bug
only), which cannot be trained — `LogisticRegression` raises
`ValueError: needs samples of at least 2 classes` — so the threshold
was lowered to 25: feature at 46 clears it with margin while the three
dropped classes at 13/13/6 do not, and no deeper paging or invented
label was needed. The `Suggestion` mapping above is the only mapping
change, and it is a documented repo-taxonomy fact (TypeScript's
feature-request label), not an invented label. A 2-class model is a
legitimate simple classifier per the roadmap; a 1-class model is not.
Note: tensorflow `type:docs-bug` (11 issues) still trains as bug under
the priority rule — all 11 also carry `type:bug`, so no re-mapping was
considered.

**Owning-team suggestion rule (label→team mapping, heuristic — not
learned).** Team is suggested from the issue's **area labels**, first
match in this per-repo order; if no area label is present, the team is
the repo default:

| Repo | Area-label pattern → team name | Default team (no area label) |
|---|---|---|
| kubernetes/kubernetes | `sig/*` → the SIG name, e.g. `sig/scheduling` → "Scheduling SIG"; `wg/*` → the working-group name | "Kubernetes Core" |
| vercel/next.js | area labels (`Turbopack`, `Pages Router`, `Webpack`, `App Router`, …) → the label itself as team | "Next.js Core" |
| microsoft/TypeScript | `Domain: *` → the domain, e.g. `Domain: Parser` → "Parser" | "TypeScript Core" |
| pandas-dev/pandas | component labels (`Groupby`, `IO SQL`, `Indexing`, `Datetime`, …) → the label itself as team | "Pandas Core" |
| rust-lang/rust | `A-*` → the area, e.g. `A-LLVM` → "LLVM"; `T-*` → the team, e.g. `T-compiler` → "Compiler Team" | "Rust Core" |
| react/react | no area label verified in the probe sample (`Status:` / `Type:` only) → default | "React Core" |
| microsoft/vscode, tensorflow/tensorflow, nodejs/node | area labels as found in the fetched data, documented in `data/README.md` at build time (vscode uses area labels such as `editor-*`; the coder records the actual pattern observed) | "VS Code Core" / "TensorFlow Core" / "Node.js Core" |

Report **team coverage** = share of training issues carrying an area
label (vs falling back to the default). The team suggestion is a
transparent rule shown alongside the prediction — never presented as a
model output.

**Classifier (simple, standard — per the roadmap).**
- **Model:** TF-IDF vectorizer (word n-grams 1–2, `max_features=5000`,
  `sublinear_tf=True`, English stop words removed) + **LogisticRegression**
  (`multi_class` multinomial, `C=1.0`, `max_iter=1000`,
  `class_weight="balanced"`). One model, trained once on the pooled
  labeled set. No deep learning, no embeddings, no clustering beyond
  the label taxonomy.
- **Baselines (notebook only, for context):** majority-class baseline,
  and a MultinomialNB baseline on the same TF-IDF features. The
  LogisticRegression model must beat both on macro-F1 or the result is
  reported as "not better than baseline".
- **Inputs:** title + truncated body. **Targets:** category (§3.1).
  Team is rule-based, not predicted.
- **Confidence score:** the predicted class's probability from
  `predict_proba` (softmax over classes), 0–1. Displayed as a percentage
  with the predicted category. **Low-confidence rule:** max probability
  < 0.50 → the app flags the prediction "uncertain — needs human
  triage" and still shows the top-2 classes with their probabilities.
  Top-2 display is mandatory in the app (a triager needs the
  runner-up).

**Evaluation metrics.**
- **Train/test split:** stratified 80/20 split by category,
  `random_state=42`. Stratification is required — the classes are
  imbalanced (bug dominates).
- **Primary metrics (held-out test set):** accuracy; **per-class
  precision, recall, F1**; **macro-F1** (the headline metric — it
  punishes ignoring minority classes); support (n) per class.
  Confusion matrix, plotted and saved as a chart.
- **Calibration sanity (mandatory):** 10 equal-width confidence bins on
  the test set; per bin, mean predicted confidence vs observed accuracy;
  report the **maximum |confidence − accuracy| gap** and the share of
  test predictions with confidence ≥0.80 and <0.50. If the max gap
  exceeds 0.15, report it as a limitation in `insights_summary.md` —
  no recalibration is required for this day (do not add Platt/isotonic
  scaling without a plan change).
- **Stability check (notebook):** 5-fold stratified cross-validation on
  the training set, mean ± std accuracy. If CV accuracy differs from
  test accuracy by >10 points, flag it in the report.
- **Manual validation (tester):** one metric hand-checked from the
  committed CSVs — recompute one class's precision by hand from
  `confusion_matrix.csv` (true positives ÷ column total) and record the
  recomputation in `test_report.md` — per the portfolio standard.

## 4. File tree (exact)

```
day-23-ai-powered-bug-report-classifier/
├── README.md  requirements.txt  .gitignore  LICENSE  pyproject.toml
├── .pre-commit-config.yaml
├── research_brief.md  plan.md
├── checkpoint-stage1-researcher.md  checkpoint-stage2-planner.md
├── checkpoint-stage3-coder.md  checkpoint-stage4-tester.md
├── checkpoint-stage5-optimizer.md  checkpoint-stage6-publisher.md
├── coder_handoff.md  test_report.md  optimizer_handoff.md
├── publisher_handoff.md
├── data/
│   ├── README.md
│   ├── raw/
│   │   ├── <repo-slug>_issues.json  (×9, one per accepted repo,
│   │   │   e.g. react_issues.json, vscode_issues.json)
│   │   └── (only if API unreachable: <repo-slug>_synthetic.json,
│   │        git-ignored, seed 42, clearly labelled)
│   └── processed/
│       ├── data_source.json
│       ├── issues.csv
│       ├── metrics.csv
│       ├── calibration.csv
│       ├── confusion_matrix.csv
│       └── predictions.csv
├── notebooks/analysis.ipynb
├── src/
│   ├── __init__.py
│   ├── data_pipeline.py
│   ├── classifier.py
│   ├── make_charts.py
│   └── app.py
├── outputs/
│   ├── insights_summary.md
│   └── charts/
│       ├── 01_class_distribution.png
│       ├── 02_confusion_matrix.png
│       ├── 03_calibration.png
│       └── 04_per_class_performance.png
├── screenshots/dashboard.png
└── tests/
    ├── conftest.py
    ├── test_pipeline.py
    ├── test_classifier.py
    ├── test_make_charts.py
    └── test_smoke.py
```

**FROZEN processed-file list (Day 19 lesson):** the 6 files above are the
complete processed set. No file is added after the first pipeline run —
if a chart or the app needs a number, it reads one of these 6. The
pipeline writes exactly these 6 (+ `data_source.json` is one of the 6)
and nothing else. **No serialized model file is committed** (see §12.1):
the app and the notebook retrain in-memory from `issues.csv` through
`classifier.train_classifier`, cached with `st.cache_resource` in the
app, so the trained model is always reproducible from the committed
data. **No SQLite DB this day** (see §12.2): the roadmap asks for a
classifier, not a trends database; the notebook reads the CSVs.

## 5. Per-file responsibilities

- `src/data_pipeline.py` — live fetch (9 repos × ≤5 pages, paced per
  §3; quota-conflict order: `/rate_limit` first, fetch only when core
  `remaining` ≥ 45, else wait for `reset`; `GITHUB_TOKEN` fallback;
  synthetic only if both fail); stop-early at 120 labeled/repo; drop
  rule <20 labeled in 5 pages; trim bodies to 2,000 chars and keep only
  the 9 fields at fetch time; write the ≤9 per-repo raw JSONs; pool the
  labeled issues, apply the §3.1 label→category mapping (priority
  bug > performance > feature > documentation > question), apply the
  ≥25-example rule and record dropped classes, apply the team rule,
  stratified 80/20 split (seed 42); train the §3.1 classifier once and
  write the 6 frozen processed files + `data_source.json` (fetch date,
  endpoint list, per-repo kept counts, `synthetic: false` — or
  `synthetic: true` + `seed: 42` when the synthetic fallback is used).
  CLI: `--live | --offline | --use-cache`. No network in `--offline`.
  Offline run must not rewrite `data_source.json` when a live record
  exists (Days 2/6 lesson). Synthetic fallback writes
  `data/raw/*_synthetic.json` only, never overwriting real raws.
  `def fetch_repo_issues(repo: str, max_pages: int = 5, per_page: int = 100) -> list[dict]`
  `def trim_issue(raw: dict, repo: str) -> dict | None`
  `def build_dataset(raw_dir: Path) -> pd.DataFrame`
  `def main() -> None` (argparse for the three modes).
- `src/classifier.py` — pure functions reused by pipeline, notebook,
  app, and tests; no I/O except through explicit arguments:
  `def label_to_category(labels: list[str]) -> str | None`
  (first-match priority rule of §3.1; `None` when no label matches —
  the issue is excluded from training, never forced into a class);
  `def suggest_team(repo: str, labels: list[str]) -> str`
  (area-label rule + repo default of §3.1);
  `def build_text(title: str, body: str) -> str`
  (title + " " + body, body already truncated at fetch);
  `def train_classifier(texts: list[str], labels: list[str]) -> tuple[TfidfVectorizer, LogisticRegression]`
  (TF-IDF 1–2 grams, `max_features=5000`, `sublinear_tf=True`,
  English stop words; LogisticRegression multinomial, `C=1.0`,
  `max_iter=1000`, `class_weight="balanced"`);
  `def predict_issue(model: tuple[TfidfVectorizer, LogisticRegression], title: str, body: str) -> dict`
  (predicted category, confidence 0–1, top-2 classes with
  probabilities, `uncertain: bool` when confidence < 0.50);
  `def evaluate_model(model: ..., texts: list[str], labels: list[str]) -> dict`
  (accuracy, per-class precision/recall/F1 + support, macro-F1,
  confusion matrix);
  `def calibration_table(confidences: list[float], correct: list[bool]) -> pd.DataFrame`
  (10 equal-width bins: mean confidence vs observed accuracy per bin,
  max |confidence − accuracy| gap, share ≥0.80 and <0.50).
  No I/O. Every function returns `None`/empty on missing input, never
  raises on a single bad row.
- `src/make_charts.py` — draws the 4 charts from processed CSVs only,
  to scale, legible, 1280 px wide. `def main() -> None`.
- `src/app.py` — Streamlit bug-report classifier dashboard: reads
  processed CSVs + charts only for its tables and metrics, and retrains
  the classifier in-memory from `data/processed/issues.csv` (cached
  with `st.cache_resource`) for the live try-it box — no serialized
  model file; KPI row (macro-F1, test accuracy, pooled labeled issues,
  team coverage %); try-it classifier (title + body inputs →
  predicted category, confidence %, top-2 classes, "uncertain — needs
  human triage" flag below 0.50, suggested team shown as a rule-based
  suggestion); category filter / repo breakdown table; per-class
  metrics table; confusion-matrix and calibration charts; the API
  limitations from §3 on the page; footer attribution; visible
  "synthetic fallback data" label if `data_source.json` says so.
- `notebooks/analysis.ipynb` — reads processed CSVs only; reproduces
  the headline numbers (macro-F1, accuracy, per-class table, confusion
  matrix, calibration gap) and the 4 charts inline; runs the two
  baselines (majority-class, MultinomialNB on the same TF-IDF features)
  and reports whether LogisticRegression beats both on macro-F1;
  5-fold stratified CV (mean ± std accuracy) with the >10-point flag;
  `_find_root()` from the notebook file location (Day 1 lesson); also
  executable from a copy without `data/raw/` (it never touches raw).
- `tests/conftest.py` — sys.path bootstrap (Day 17 fix: adds the day
  folder to `sys.path` so `src.*` imports resolve) + a small seeded
  synthetic fixture (test-only, clearly labelled; never written to
  `data/`).
- `tests/test_pipeline.py` — raw-file shape/constants (9 fields kept,
  body ≤2,000 chars, no `pull_request` items), processed-file
  existence/shape, the ≥25-example rule (a class under 25 is absent
  from the model, not invented), offline reproducibility, the
  label→category priority (bug beats performance on a dual-labelled
  fixture), team-rule defaults and area-label mapping.
- `tests/test_classifier.py` — classifier formulas vs. hand-computed
  values (TF-IDF + LogisticRegression trains and predicts on the
  fixture; `predict_proba` sums to 1; confidence < 0.50 flags
  uncertain; top-2 returned; per-class precision/recall/F1 and
  macro-F1 match a hand computation on a tiny fixture; calibration bins
  are 10 equal-width bins and the max gap is computed correctly),
  edge cases (empty title/body → still returns a prediction dict, not
  an exception; unseen labels → `None` category).
- `tests/test_make_charts.py` — charts render from the processed CSVs
  (files exist, non-empty, PNG headers valid).
- `tests/test_smoke.py` — README embeds the 4 charts + dashboard
  preview, all referenced files exist, no secrets in tree.
- `requirements.txt` — pinned at optimizer time to the venv-verified
  versions (pandas, numpy, matplotlib, scikit-learn, streamlit,
  requests, pytest, pytest-cov, jupyter, nbformat). No new runtime
  dependency without a plan change. `src/requirements.txt` already
  forwards to it for Streamlit Cloud; do not list versions twice.

## 6. Charts (4, all embedded in the day README Visuals section at build time)

1. `01_class_distribution.png` — pooled labeled issues per final class
   (bars, annotated with counts), stacked or grouped by repo so the
   reader sees which repos feed each class; dropped classes named in
   the caption with their support counts, not silently omitted
   (performance 13, documentation 13, question 6 on the 2026-11-30
   fetch).
2. `02_confusion_matrix.png` — confusion matrix heatmap on the held-out
   test set, annotated with counts, rows = true class, columns =
   predicted class; the diagonal (correct) vs off-diagonal (confused
   pairs) readable at a glance.
3. `03_calibration.png` — 10-bin calibration plot: mean predicted
   confidence vs observed accuracy per bin, with the perfect-calibration
   diagonal; the max |confidence − accuracy| gap annotated, and the
   share of test predictions ≥0.80 and <0.50 shown.
4. `04_per_class_performance.png` — per-class precision, recall, and F1
   (grouped bars) with support (n) annotated per class, so a class the
   model ignores is visible rather than hidden inside macro-F1.

## 7. Classifier brief (outputs/insights_summary.md + README findings)

One short brief: pooled labeled-issue count and per-repo kept counts;
final class set with per-class support and any dropped classes with
their counts; headline metrics (accuracy, macro-F1, per-class
precision/recall/F1); calibration result (max gap, share ≥0.80 and
<0.50, and the >0.15 limitation flag if triggered); 5-fold CV mean ±
std and the >10-point flag if triggered; baseline comparison
(majority-class and MultinomialNB macro-F1 vs LogisticRegression);
team coverage % and the most common suggested teams; plus 3 findings
(where the classifier is strong, which classes it confuses, whether
confidence can be trusted) and 1 actionable recommendation (e.g. what
a triager should do with low-confidence tickets, or which class needs
more labeled examples). Verified on the 2026-11-30 fetch: final class
set bug 323 / feature 46 (369 training rows); dropped performance 13,
documentation 13, question 6; 279 labeled issues excluded (no
category label). Every number traceable to `issues.csv` /
`metrics.csv` / `calibration.csv` / `confusion_matrix.csv` /
`predictions.csv`. One line notes the rejected repo (pytorch, brief
§1.3) and why it is absent, and one line notes any repo dropped by the
<20-in-5-pages rule at fetch time.

## 8. Success criteria checklist (from the roadmap — all must pass)

- [ ] Problem statement + audience written (README)
- [ ] Data provenance documented (data/README.md, incl. the 9-repo
      list, fetch budget, quota incident, per-repo kept counts, and the
      final label→category counts)
- [ ] 2+ labelled charts produced (4 produced)
- [ ] 3 findings + 1 actionable recommendation
      (outputs/insights_summary.md)
- [ ] README with setup instructions, sample outputs, limitations
- [ ] No credentials in the repo; no huge files committed (raw JSONs
      under 1 MB each, day total under 5 MB, per plan §3)
- [ ] One metric manually validated and recorded (tester hand-checks
      one class's precision from `confusion_matrix.csv`, recomputed by
      hand and recorded in `test_report.md`)
- [ ] Pipeline runs end-to-end from a clean checkout (`--live`
      re-downloads; `--offline` replays from cache)
- [ ] Notebook runs top-to-bottom without errors (reads processed CSVs
      only; also executable from a copy without `data/raw/`)
- [ ] Simple ticket classifier with confidence scores delivered
      (roadmap deliverable: predicted category + confidence % + top-2
      classes + "uncertain — needs human triage" flag below 0.50 +
      rule-based owning-team suggestion, all live in the dashboard)
- [ ] Final class set decided only by the ≥25-example rule (2-class
      model: bug 323 / feature 46; dropped performance 13,
      documentation 13, question 6, each reported with its support
      count, never invented); team suggestion labelled a transparent
      label rule, not a model output, on every surface

## 9. Risks & mitigations

- Core quota may already be exhausted at build time, exactly as the
  probe found it (remaining 0 at probe start) → follow the §3
  resolution order strictly: check `/rate_limit` first, fetch only
  when remaining ≥ 45, wait for `reset` if 0, `GITHUB_TOKEN` second,
  synthetic third. Fetch once, cache per-repo, resume from cache;
  never retry in a loop.
- vscode / tensorflow / nodejs issues samples were never probe-verified
  (quota 403s) → coder confirms each on its first fetched page via the
  <20-labeled-in-5-pages drop rule; a drop is recorded in
  `data/README.md`, not treated as a failure.
- Label inventories for react / vscode / pytorch / tensorflow / rust
  were never probe-verified (quota 403s; several repos cap at 100
  labels/page) → final label→category counts come from the fetched
  issues, recorded in `data/README.md`.
- `question` / `performance` / `documentation` fell under the
  minimum-support rule on the real fetch (6 / 13 / 13) and are
  dropped, leaving a 2-class model (bug 323 / feature 46) — see §12
  item 6. The original ≥50 threshold would have left a 1-class model
  that cannot train; the amended ≥25 rule is the fix. Do not invent
  labels to save a class.
- react (32%) and TypeScript (38%) labeled fractions are thin on the
  newest page → they need the full 5 pages for ~45–90 rows each; if
  either drops under the <20 rule, the pool shrinks but stays viable
  on the other repos.
- The issues list mixes PRs and issues (72–84% PRs on some repos) →
  every training row drops `pull_request` items at fetch time; a row
  built from a PR is a defect.
- Newest-5-pages sampling is a recency bias → state it in the README;
  do not page deeper to "fix" it (the fetch budget forbids it).
- Live fetch may be killed by a service restart (Day 20 lesson) →
  complete from the verbatim downloads via `--offline` and document it.
- Validate counts `data/` on disk → the ≤9 raw JSONs are committed, so
  the validator's data-size check reads them directly; note any false
  FAIL, do not weaken the scanner.

## 10. Build order

researcher (done) → planner (this file) → coder (venv, pipeline,
classifier, charts, app, notebook, tests, gates) → tester (independent
re-verification + smoke + hand-validation) → optimizer (gaps only,
re-run gates) → publisher (stage PNGs first, then text push — STAGING
ONLY in this run, no GitHub writes).

## 11. Quality gates the coder must pass (before handoff)

- `black --check` + `ruff check` clean (from inside the day folder).
- `mypy src tests` clean — run from inside the day folder,
  strict-by-default (`disallow_untyped_defs = true` in
  `pyproject.toml`); do NOT run mypy from inside `src/` and do NOT set
  `mypy_path = "src"` (AGENTS.md mypy rule).
- `pytest --cov=src` passes with coverage at/above the threshold of
  **30** (CHANGELOG.md "Coverage" section: lowest published day, Day 08,
  measures 34.94%, rounded down to the nearest 5 → 30; a floor, not a
  target). Invoke as `--cov=src --cov-fail-under=30`. Run from the day
  folder **AND** from the repo root (Day 17 lesson: the orchestrator's
  `validate` re-runs pytest from the repo root).
- Notebook runs top-to-bottom with `nbconvert` exit 0, 0 error cells —
  and also from a copy without `data/raw/` (it never touches raw).
- Streamlit smoke: fresh port **8502+** (never 8501), HTTP 200 on `/`
  and on `/_stcore/health`, real full-page screenshot to
  `screenshots/dashboard.png`, server killed + port verified free.
- Orchestrator `validate` **11/11** from inside the day folder.
- `tests/conftest.py` adds the day folder to `sys.path` (Day 17 fix).
- Chart images must be EMBEDDED in the README Visuals section at build
  time (not linked to an external host).
- `.gitignore` must NOT exclude `data/` — only
  `data/raw/*_synthetic.json` is git-ignored (already in the scaffold
  `.gitignore`); diff it against this plan before sign-off (Day 1
  lesson).

## 12. Brief-vs-plan differences (plan wins)

1. **No serialized model file.** The brief does not specify how the
   trained model is persisted. The plan fixes it: no `*.joblib` /
   `*.pkl` is committed; the app and notebook retrain in-memory from
   `data/processed/issues.csv` through `classifier.train_classifier`
   (cached with `st.cache_resource` in the app). Storage format only —
   the model, features, and hyperparameters are exactly the brief's
   (§3.1); training is always reproducible from the committed data.
2. **No SQLite DB.** Day 22's plan added a SQLite DB because that day's
   §8 checklist required SQL queries. This day's roadmap entry asks for
   a classifier, not a database, and this plan's §8 has no SQL item, so
   no `*.sqlite` file is built and the notebook reads the CSVs. Storage
   format only — no analysis is lost.
3. **Frozen processed files fixed as 6 CSVs/JSON.** The brief defines
   the metrics but not their on-disk form. The plan fixes the frozen
   set: `data_source.json`, `issues.csv`, `metrics.csv`,
   `calibration.csv`, `confusion_matrix.csv`, `predictions.csv` (§4).
   The confusion matrix and calibration table are files, not just
   notebook values, so the tester can hand-validate from them.
4. **Chart set fixed to 4 named charts.** The brief requires the
   confusion matrix plotted and the calibration check reported; the
   plan names all four charts (§6) and requires the calibration gap
   annotated on chart 03 and dropped classes named in chart 01's
   caption.
5. **Final class set explicitly unfrozen.** The brief's ≥50-example rule
   (§2.1) already decides the class set at build time — amended to
   ≥25 in the plan on 2026-11-30 (item 6) — and the plan states
   it plainly so no reader mistakes the 5 candidate categories in
   §3.1 for a promised 5-class model — the delivered model may have 2,
   3, 4, or 5 classes, and that outcome is recorded, not repaired.
6. **2026-11-30 planner fix-up — minimum-support threshold 50 → 25
   and `Suggestion` → feature (2-class model).** The coder's live
   fetch (2026-11-30, 45 core calls, 9/9 repos, 680 labeled issues —
   inside the plan's expected 600–900 pool) verified the planner's
   expected 3-class outcome false: pooled category counts are bug 323,
   feature 36, performance 13, documentation 13, question 6, with 289
   labeled issues carrying no category label. Under the original ≥50
   rule only bug survived, and `process()` raised `ValueError: This
   solver needs samples of at least 2 classes in the data, but the
   data contains only one class: 'bug'` (reproduced 3×). The planner
   re-inventoried the committed raws and amended the plan instead of
   the data: (a) threshold lowered 50 → 25 — feature clears it with
   margin while performance/documentation/question at 13/13/6 do not,
   and no class is saved by paging deeper (forbidden) or by inventing
   a label; (b) mapping extended by one documented rule — TypeScript
   `Suggestion` (exact match only) → feature, the repo's genuine
   feature-request label: 11 issues carry it, 10 net new (1 already
   feature via `Possible Improvement`), so feature is 46 and the
   training set is 369 rows (bug 323 + feature 46; 279 labeled issues
   excluded, no category label). Exact-match `suggestion` appears in
   no other repo's fetched data, so the rule cannot misfire on rust's
   `a-suggestion-diagnostics` / `d-invalid-suggestion` labels.
   tensorflow `type:docs-bug` (11) was considered and left as bug:
   all 11 also carry `type:bug`, so the priority rule already handles
   them. Dropped classes stay reported, never invented; the
   team-suggestion rule is unchanged (transparent label rule, not a
   model output); the synthetic fallback is unaffected (its ~900
   tickets clear ≥25 in all 5 categories). Sections touched: status
   line, §3.1 mapping table + final-class-set paragraph, §5
   (data_pipeline + test_pipeline), §6 chart 01 caption, §7, §8 item
   11, §9 risk, §12 item 5. The coder resumes with one
   `--offline` run from the cached raws — no re-fetch.

## 13. Token note

One verification, reused everywhere: the researcher's probe (59
requests, §3) is the only live API verification this day — the coder
fetches, the tester verifies the coder's run, nobody re-probes. The
optimizer and publisher reuse the tester's verified figures verbatim
(macro-F1, accuracy, per-class metrics, row counts); nobody recomputes
a finding from scratch — a spot-check from the committed CSVs is the
most that is ever needed. Each handoff carries its own output + the one
upstream file the next role must read (brief + plan for the coder,
report for the optimizer), not the whole history. Minimal edits: fix
clear gaps only; do not refactor working code; do not add dependencies;
do not re-run a live API fetch when the data is already verified in the
tree.
