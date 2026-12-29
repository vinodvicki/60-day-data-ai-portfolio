# Checkpoint — Stage 2 Planner (Day 52, 2026-12-29)

Produced: `plan.md` (only file besides this checkpoint; no code built,
nothing pushed). Plan mirrors Day 51 structure/gates; brief-vs-plan
differences are listed at the top of `plan.md` and plan wins.

Cohort decision: **disjoint Option B** — sheet `Year 2009-2010` only,
`InvoiceDate < 2010-12-01`, expected filtered 391,850 lines / 4,239
customers / 3,998 items / 18,192 invoices. Rejected full deduplicated
502 (researcher's recommendation) because its 2010–2011 sheet is
essentially the Days 10–12 transactions; disjoint cohort gives zero
transaction overlap, halves runtime/data size, and still yields an
expected 1,832 eligible test customers. Cost (sparser history, likely
lower absolute P@k) is stated in plan §2.1 and must be disclosed in
README/methods/app. Sheet 2 is never read into the cohort; a test
asserts extract max date < 2010-12-01.

Protocol locked: temporal next-basket, validation train <2010-08-01
with relevant window bounded `[2010-08-01, 2010-10-01)`, test train
<2010-10-01, window `[2010-10-01, 2010-12-01)`, test touched once.
Primary metric P@10 (P@5/R@K/NDCG@K/HitRate/coverage secondary,
K=5,10); repeats-included primary slice + new-item-only secondary
slice, never mixed; history segments 1 / 2–3 / 4+; bootstrap 1,000
seed 42 paired CIs vs popularity. Models: fixed popularity (distinct
train customers, stock-code tie-break); item–item CF cosine +
shrinkage β∈{0,25,100} × neighbours {10,20,50}, top-50 sparse store,
256-item blocks; own-code implicit ALS, 4 pre-registered configs
(f∈{16,32}, α∈{5,20}, λ∈{0.1,1.0}, c=1+α·min(count,5), 10 iters,
seed 42), labelled TruncatedSVD fallback only on non-finite/zero-P@10;
TF-IDF content (train-only modal descriptions, 1–2 grams, min_df=2,
max_features=5000) for new-item cold start + related-items comparison,
not a headline model. Tuning on validation P@10 only, all 13 configs
recorded; locked configs refit on test-train; demo serves that same
cutoff-fitted artefact set (no full-period refit). Cold customers →
popularity top-10, counted; unseen relevant items reported as recall
ceiling.

Deliverables specified exactly: Day 51-mirroring file tree
(src/{__init__,app,data_pipeline,features,metrics,model,make_charts,
requirements.txt}, 7 test files, notebook, docs/methods_and_caveats.md,
LICENSE, .gitignore incl. `data/raw/*.zip|xlsx`, pre-commit,
checkpoints, publisher_handoff.md); 13 processed CSVs and 5 charts
named in plan §6 with size budgets (raw extracts ≤2.0 MB, processed
≤1.0 MB, data/ ≤3.0 MB vs 5 MB cap); raw = 5 quarterly interaction
gzip extracts + 5 quarterly item-description-count gzip extracts
(2009Q4–2010Q4, deterministic mtime=0), workbook gitignored with
SHA-verified fetch; deps = Day 51 pins verbatim + openpyxl==3.1.5.
Runtime controls: pipeline (offline) + pytest <8 min, sparse top-N
limits, ALS ≤32 factors/10 iters, pre-registered timing fallback
ladder recorded in model_meta.csv. Gates in plan §7/§8: black/ruff/
mypy clean from inside day folder, pytest + one coverage figure
(CI floor 30), notebook 0 errors, offline byte-identical with NO
version/runtime/timestamp rows in byte-compared tables, Streamlit
smoke ≥8502 + real screenshot, orchestrator validate 11/11,
hand-validation = popularity P@10/NDCG@10 for smallest eligible
customer_id recomputed from extracts + item_catalogue.csv, root
README row/findings + CHANGELOG entry spec, UCI licence-footer visual
confirmation by publisher.

Researcher defects found (fixed in plan, no redo needed):
1. Unbounded validation next-basket ("first basket on/after cutoff")
   could land inside the test window, leaking test-period behaviour
   into tuning — plan bounds the validation window to
   `[2010-08-01, 2010-10-01)`; validation eligible counts must be
   re-measured, not copied from the brief.
2. Proposed interaction extract omits descriptions, so catalogue/
   TF-IDF could not be rebuilt offline — plan adds quarterly
   item-description-count extracts (also enables train-window-only
   modal descriptions).
3. Cleaning funnel cannot be re-derived from the post-cleaning
   extract — plan stores funnel counts as provenance constants in
   `data_source.json`, copied into `data_quality.csv` offline.
4. Licence section of UCI 502 page was truncated in the researcher's
   fetch (CC BY 4.0 corroborated indirectly) — carried as a publisher
   gate: visually confirm licence footer before push.
No other defects: hashes, overlap analysis, cleaning counts, model
choices and dependency justification verified as sound against the
brief/checkpoint and Day 51 pins.

Known gaps: validation-window eligible/segment counts and disjoint
basket-line count are unmeasured until the coder runs (plan asserts
the researcher's cohort/test counts and stop-and-reports on mismatch);
extract byte sizes are estimates until measured.

Next role first step: coder scaffolds the day folder per plan §3,
creates the venv with pinned deps (+openpyxl==3.1.5), fetches and
SHA-verifies the workbook, builds the disjoint cohort and asserts the
expected counts before writing any model code.
