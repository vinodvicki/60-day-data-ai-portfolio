# Data provenance — Day 26 Student Dropout Risk Explorer

## Source

- **Provider:** UCI Machine Learning Repository, dataset 697,
  "Predict Students' Dropout and Academic Success" (Realinho,
  Martins, Machado & Baptista, 2021). DOI: 10.24432/C5MC89.
- **Endpoint used:** `https://archive.ics.uci.edu/static/public/697/data.csv`
  — one `GET`, no key, no login, no rate limit observed.
- **Downloaded:** 2026-12-03. File: 495,642 bytes,
  md5 `9471116fe2990555ad12ecb543b3f792`.
- **Licence:** CC BY 4.0. Attribution: "Data: UCI Machine Learning
  Repository, Predict Students' Dropout and Academic Success dataset
  (Realinho, Martins, Machado & Baptista, 2021), DOI 10.24432/C5MC89,
  downloaded 2026-12-03. Students enrolled in undergraduate degrees
  at one higher-education institution in Portugal."

## Fetch outcome

Live fetch succeeded on the first attempt (HTTP 200). The raw file
`data/raw/data.csv` is written byte-identical to the download, and
the pipeline verifies the md5 on every live run — a re-download whose
md5 does not match is reported, never silently accepted. No synthetic
fallback was used: `data_source.json` records `synthetic: false`.

## The zip-format trap (do not use the static zip)

The static zip (`.../static/public/697/predict+students+dropout+and+academic+success.zip`)
contains a **different-format** `data.csv`: semicolon-separated,
different header casing (`Marital status` vs `Marital Status`), and a
trailing tab in one header (`Daytime/evening attendance\t`). Same
4,424 rows and same target counts, but a different file. The pipeline
downloads the direct `data.csv` only and never parses the zip version.

## Encoding

UTF-8 **with BOM** — read with `encoding="utf-8-sig"`,
comma-separated. Reading with plain `utf-8` leaves a BOM on the first
header (`Marital Status`).

## Row counts and coverage

- **4,424 rows = 4,424 students, 37 columns** (36 features + `Target`).
  Single file, no merge, no student-ID column. 0 missing values,
  0 exact duplicate rows.
- Target: Graduate 2,209 (49.93%), Dropout 1,421 (32.12%),
  Enrolled 794 (17.95%). Binary dropout (Dropout vs Graduate +
  Enrolled): 1,421 vs 3,003 (base rate 32.12%).
- `Enrolled` is a censored outcome (still enrolled at the end of the
  normal course duration) — the binary indicator folds it in with
  Graduate as "not dropout", and the three-class view is shown
  alongside so the folding is visible.

## Processed files (frozen set)

| File | Contents |
|---|---|
| `data/processed/students.csv` | 4,424 rows, 41 columns: the 37 source columns + `dropout` (0/1) + `age_band` + `marital_pooled` + `nationality_pooled` |
| `data/processed/summaries.csv` | 46 rows: group dropout rates + 95% Wilson CIs per level (14 groupings) |
| `data/processed/inference.csv` | 9 rows: chi-square + Cramér's V for dropout vs each grouping |
| `data/processed/classifier_metrics.csv` | 4 rows: both models × both variants, test-set metrics |
| `data/processed/fairness.csv` | 152 rows: per-group observed/predicted rates + recall, both scopes, both gap metrics |
| `data/processed/risk_bands.csv` | 3 rows: low 2,579 / medium 624 / high 1,221 |
| `data/processed/at_risk.csv` | 1,221 rows: the flagged (high-band) students with risk factors |
| `data/processed/students.sqlite` | Table `students`, 4,424 rows, 41 columns (614,400 bytes) |
| `data/data_source.json` | Download date, URL, md5, row count, `synthetic: false` |

## Pooling and omissions (thin-cell rule, n < 30)

- **Marital status** (file codes 1=single, 2=married, 3=widower,
  4=divorced, 5=facto union, 6=legally separated): pooled to single
  3,919 / married 379 / divorced 91 / other 35 (widower 4 + facto
  union 25 + legally separated 6). Code 3 is **widower**, not
  divorced — a test pins the pooled counts.
- **Nationality:** pooled to Portuguese 4,314 / non-Portuguese 110.
- **Course:** 16 courses reported; course 33 (n=12) omitted with its
  n stated.
- **Fairness, test scope:** international-yes (n=26 in test) and
  special-needs-yes (n=10 in test) are omitted with their n stated;
  both are reported in full scope (n=110 and n=51).
- No fairness rate is ever reported without its n.

## Considered and rejected (do not re-open)

- **College Scorecard** (U.S. Dept. of Education API): HTTP 403
  without a key, and institution-level aggregates only — no
  student-level dropout modelling possible.
- **U.S. Census** (American Community Survey API): HTTP 302 on the
  probe query, and geography-level aggregates only — no student
  records.

## Synthetic fallback (not used — contingency only)

Trigger: the direct `data.csv` URL returns non-200 on every attempt.
File `data/raw/data_synthetic.csv` (git-ignored, seed 42, same
37-column schema, 4,424 rows calibrated to the probed distributions);
`data_source.json` records `synthetic: true` + `seed: 42`. The
synthetic file must never overwrite the real raw file.

## Commit rule for data files

Small raw data IS committed: files under 1 MB each (under 5 MB per
day folder) are part of the deliverable — `.gitignore` must NOT
exclude `data/`. Only `data/raw/data_synthetic.csv` is git-ignored.
The raw CSV (495,642 bytes), the 7 processed CSVs, and the SQLite DB
(614,400 bytes) are all committed; the day total is well under 5 MB.

## Manual validation (one metric, by hand)

Binary dropout rate, recomputed by hand from the committed
`students.csv`: 1,421 dropouts / 4,424 students = 0.3212… = **32.12%**.
(The tester re-checks one figure independently and records it in
`test_report.md`.)

## Reproducibility

```bash
python -m src.data_pipeline --live     # re-downloads, verifies md5
python -m src.data_pipeline --offline  # rebuilds from the committed raw
```

The offline run reproduces every processed file byte-identically and
never rewrites an existing live `data_source.json`.

## Versions used for this build

Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
scikit-learn 1.9.1, scipy 1.18.1, streamlit 1.67.0, requests 2.34.2
(see `requirements.txt`).
