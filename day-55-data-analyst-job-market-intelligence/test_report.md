# Test report — Day 55 Data Analyst Job Market Intelligence (Stage 4 Tester, 2027-01-01)

Verdict: **PASS with minor presentation defects** (below). No number,
gate, or honesty-rule failure. Nothing pushed/staged; no code edited.

## Gates re-run independently (coder `.venv`, Python 3.12.3, nothing provisioned)

| Gate | Result |
|---|---|
| pytest + coverage | PASS — 27 passed, coverage 80.49% (`--cov=src --cov-fail-under=30`; app.py 10.53%, exercised by smoke) |
| black / ruff / mypy (inside day folder) | PASS — black 17 files unchanged, ruff clean, mypy strict 17 files no issues |
| py_compile src+tests | PASS |
| Offline rebuild | PASS — `src/data_pipeline.py --offline`, funnel S0=72 S1-dropped=0 S2=72 S3=72, 9/9 processed CSVs byte-identical (SHA-256 before/after), no fetch |
| Raw pin | PASS — `data/raw/jobicy_snapshot.json` 670,245 bytes, SHA-256 `4ba1f442…5022639` matches `data/data_source.json`; gitignored by exact path only (no blanket `data/` ignore); `.venv/` ignored |
| Streamlit smoke | PASS — fresh port 8502 (free before), HTTP 200 `/`, HTTP 200 `/_stcore/health` ("ok"), clean log, server killed, port 8502 verified free after |
| Screenshot | PASS (real) — `screenshots/dashboard.png` 150,202 bytes viewed: real Streamlit app, attribution banner, 7 tabs, role chart/table match CSVs (see defect 2) |
| Charts (all 5 viewed) | PASS with minor defects 1+3 — counts/CIs/thin hatching/attribution footnotes present, bars to scale from 0 |
| Notebook | PASS — 16 cells, 8 code cells executed 1–8, 0 error outputs |
| Orchestrator validate | PASS — 11/11 (`--day 55 validate`, incl. its own pytest 27 passed) |
| Requirements | PASS — all `==` pinned, `requirements.txt` identical to `src/requirements.txt` |
| Secrets / links | PASS — secret grep clean (only variable `token` in metrics.py:85); all 5 local markdown image/link targets exist |
| Attribution/caveats | PASS — exact Jobicy attribution in README, insights, data/README, methods, app.py, notebook; caveats before findings; "View on Jobicy (snapshot listing, may be expired)", no "Apply now" |

## Numbers spot-checked from processed CSVs (all match README/insights/dashboard)

- Funnel 72 at every stage; roles Other 33, DE 11, DS 10, Other Analyst 7,
  ML/AI 6, DA 4, AE 1, BI 0; Analyst family 11 = DA 4 + BI 0 + Other Analyst 7.
- Universe SQL 50/72, Python 49/72; family Dashboards/SQL 9/11, Python 3/11;
  DS Python/SQL 10/10, ML 7/10. All 300 skill-summary shares + Wilson CIs
  recomputed independently: 0 mismatches.
- Difference claims: exactly 3 clear both-n≥10 + non-overlapping Wilson
  (Dashboards family-higher; Python, ML DS-higher). SQL and Statistics
  correctly indistinguishable.
- Geo USA 36/72, UK 12/72, Canada 7/72 (multi-label). Senior+Director 51/72,
  entry-level 2/72; Full-Time 59, Contract 11, Internship 2.
- Salary disclosed 38/72, all complete; USD-yearly n=26 median midpoint
  $166,185, Q1 $126,250, Q3 $224,487.50 (docs round to $224,488), IQR
  $98,237.50, range $72,000–$281,250 — recomputed from postings.csv exactly.
  Family (n=4) and DS (n=6) salary stats suppressed, no role salary claim.
- Gap: Data quality 4/11 and Experimentation 4/11 top, Data modelling/Looker
  3/11; ML/R/Snowflake/AWS/Spark 0/11 in family. SQL×Python co-occurrence
  41/72, Jaccard 0.707.
- Thin cells: DA-only figures are counts + CI only (SQL/Dashboards 4 of 4,
  CI 51–100%; Python 2 of 4, CI 15–85%), no bare DA %, no DA difference claim.
- R lexicon audited against raw: 4 hits = 1 true ("Python/R") + 3 false
  positives ("with R&D hubs"), exactly as documented in methods; pattern not
  retuned (frozen-lexicon rule obeyed). Universe R 4/72 overstated, family
  R 0/11 unaffected.

## Defects (all minor; none blocks optimizer)

1. **Minor — chart 03 x-axis labels overlap.** `outputs/charts/03_role_skill_heatmap.png`
   (src/make_charts.py:268-269): rotated skill labels (Stakeholder /
   Experimentation / Statistics / Data modelling / Data quality / AWS /
   Dashboards & reporting / Airflow) collide; scope labels are raw
   snake_case (`analyst_family`). Data correct, legibility reduced.
2. **Minor — dashboard Overview table is a raw dataframe dump.**
   `src/app.py:110` `st.dataframe(roles)`: columns truncated in screenshot
   ("discl…"), raw decimals, and thin-scope `salary_disclosure_rate` shown
   bare (Analytics Engineer n=1 → 1, Data Analyst n=4 → 0.75) with no CI —
   against the thin-cell presentation spirit, though no headline claim uses
   it. Screenshot also crops mid-"Filter funnel" (1400×1600, not full page).
3. **Minor — charts 02/04 x-axis runs to ~112%** and Wilson whiskers strike
   through the count labels (e.g. 50/72). Legible, wasteful scale.
4. **Accepted/known, not a defect to fix now:** R false positives (above);
   salary_summary has DS once under roles rather than duplicated per a
   literal reading of plan §6.1.7 (coder's interpretation is the sane one —
   optimizer: keep, optionally note in methods).

## Gaps / notes

- No git repo in this workspace copy, so staged-file state could not be
  checked directly; `.gitignore` contents verified instead (exact raw path,
  `.venv/`, caches, `.env`, secrets.toml; no `data/` blanket ignore).
- Dashboard tabs beyond Overview verified via code + smoke only, not
  screenshot-by-screenshot.

## Optimizer first step

Fix defect 1 (heatmap label rotation/spacing + human scope labels) and
defect 2 (format the Overview role table; suppress or CI-label thin
disclosure rates), regenerate chart 03 + screenshot, then re-run
pytest/mypy/validate before publisher. Do not re-fetch; do not retune R.
