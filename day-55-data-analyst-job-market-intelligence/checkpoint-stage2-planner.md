# Checkpoint — Stage 2 Planner (Day 55, 2027-01-01)

Produced: `plan.md` (987 lines) + scaffolded empty directory tree
(`data/raw`, `data/processed`, `docs`, `notebooks`, `outputs/charts`,
`screenshots`, `src`, `tests`) + `.gitignore` with the exact raw path
`data/raw/jobicy_snapshot.json` gitignored, so the coder's single
snapshot traversal lands gitignored. No analysis code, no fetch, no
push. Plan mirrors Day 54 structure/gates; 12 brief-vs-plan
differences are listed at the top of `plan.md` and plan wins.

Locked in plan: Jobicy `industry=data-science` one-pass universe
(never widened; stop if universe n < 30); funnel S0 raw → S1 unique
id → S2 title+description present → S3 description ≥200 chars (skill
denominator), n reported at every stage; title-only role priority
AE > BI Analyst > Data Scientist > Data Analyst > Data Engineer >
ML/AI Engineer > Other Analyst > Other data role, with tightened
BI/AE rules (BI Data Architect and Head of Analytics Engineering →
Other) and a management guard. **Analyst family = DA + BI Analyst +
Other Analyst** (composition always shown); headline is family skill
demand vs Data Scientist, DA-only (probe n=4) is counts + Wilson CI
inset only, BI/AE at n≤2 "present, not measurable", family n<10
fallback to universe headline. Thin rules: scope n<10 counts+CI
only, 10–19 small, difference claims only n≥10 both + non-overlapping
Wilson 95% intervals.

Frozen 30-skill lexicon in plan §4.2 (exact regex + flags, committed
as `data/lexicon.csv` input; description-only matching; R/SAS
case-sensitive context patterns, Excel/Spark verb traps tightened,
Go explicitly excluded, SAS included), illustrative reference
profile §4.3 (have 10 / learning 9 / none 11, labelled not Victor's
CV), gap ranked analyst-family-first by Wilson lower bound.
Geo = multi-label eligibility tokens; salary disclosed-only,
complete USD-yearly headline (median/IQR midpoint, role stats
suppressed n<8, no FX/annualising, BLS table dropped as
secondary-read). SQL via stdlib sqlite3, 3 documented queries.

Exact schemas for 9 processed tables (postings, posting_skills
(S3 x 30 cross-join), role_summary 10 rows,
skill_summary 300 rows, cooccurrence 435 pairs, geo, salary, gap
30 rows, data_quality funnel) with stable sort tie-breaks, fixed
float formatting, and no env/version/timestamp rows in byte-compared
tables; 5 charts with locked thin-data fallbacks; notebook and
7-tab dashboard sections; src modules (roles/lexicon/metrics/
sql_queries/data_pipeline/make_charts/app); tests per file; gates:
black/ruff, mypy strict from day folder, pytest coverage floor 30
(target ≥70, single figure), offline rebuild byte-identical 9/9,
Streamlit smoke 8502+ with real screenshot, hand validation of
R/SAS/Spark/Excel hits + one Wilson/share/median, orchestrator
validate 11/11. Attribution + historical-snapshot caveats wording
locked verbatim in plan §2.1/§2.4.

Researcher defects: none blocking; 12 items resolved in plan
(family definition, title+description circularity, pooled gap
ranking, BLS secondary read, salary validity silence, probe
exact-string geo counts, snapshot-date labelling, raw-size validator
conditional exemption).

Coder first step (exact): create `.venv`, install Day 54 pins minus
scikit-learn/scipy (§7.3), author `data/lexicon.csv` +
`data/reference_profile.csv` verbatim from plan §4.2/§4.3, build
`src/roles.py`/`lexicon.py`/`metrics.py`/`sql_queries.py` with unit
tests, then `data_pipeline.py` and the single Jobicy fetch — in
that order, lexicon frozen before any snapshot text is seen.
