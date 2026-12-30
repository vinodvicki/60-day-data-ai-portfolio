# Data — Day 53 Customer Churn Prediction

## Source and licence

Iranian Churn [Dataset]. (2020). UCI Machine Learning Repository.
DOI [10.24432/C5JW3Z](https://doi.org/10.24432/C5JW3Z), **CC BY 4.0**
data licence (code in this day folder is MIT — code licence ≠ data
licence). Donated 2020-04-08. Public zip, no key:
`https://archive.ics.uci.edu/static/public/563/iranian+churn+dataset.zip`
(the near-miss `iranian+churn.zip` 404s — do not use).

Downloaded 2026-12-30 and SHA-256 verified before any modelling:

- zip: 41,943 B, SHA-256
  `696c3a1812267980751f30d19193a1b430ac4ad76172bb089e664c96813ead66`
- member `Customer Churn.csv`: 131,728 B, SHA-256
  `90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1`

The raw file is committed byte-identical at
`data/raw/customer_churn.csv` (renamed from the zip member; bytes
unchanged, hash still verifiable). The zip itself is gitignored
(`data/raw/*.zip`). A hash mismatch in the pipeline stops the run —
it never proceeds silently and never substitutes synthetic data.
`data/data_source.json` records URL, DOI, licence, hashes, counts and
the `model_meta` block (locked configs, Platt parameters, headline).

## Windows and label definition

Per UCI's documented design: features aggregate months 1–9, a
3-month planning gap follows, and `Churn` is the operator-recorded
churn state at end of month 12. The file has no timestamps, so this
timing cannot be audited from the data itself. Label 1 = churned by
month 12; 0 = not churned by month 12 (right-censoring — not "never
churn"). No churn date, reason, or voluntary/involuntary split
exists. Everyone sampled already had ≥3 months' subscription (left
truncation; early-life churn is structurally under-represented).

## Schema

3,150 rows, 14 columns (13 features + `Churn`), 0 missing in every
column, **no customer-ID column** (row identity is positional
`row_index` 0–3149 only, never a customer ID). Prevalence:
495 / 3,150 = 15.71%.

Raw headers include double spaces in three columns; the pipeline
normalises on load and asserts the normalised set:

| Raw header | Normalised | Role | Notes |
|---|---|---|---|
| `Call  Failure` | `call_failure` | primary | count, log1p |
| `Complains` | `complains` | primary | binary 0/1 |
| `Subscription  Length` | `subscription_length` | primary | months, 3–47 |
| `Charge  Amount` | `charge_amount` | primary | ordinal 0–10, never currency; level 10 has 7 rows, 0 churners |
| `Seconds of Use` | `seconds_of_use` | primary | zero-inflated (154 zeros), log1p |
| `Frequency of use` | `frequency_of_use` | primary | log1p |
| `Frequency of SMS` | `frequency_of_sms` | primary | 603 zeros, log1p |
| `Distinct Called Numbers` | `distinct_called_numbers` | primary | log1p |
| `Age Group` | `age_group` | primary | ordinal 1–5 |
| `Tariff Plan` | `tariff_plan` | primary | 1 = pay-as-you-go (2,905), 2 = contractual (245, 6 churners) |
| `Status` | `status` | primary | 1 = active (2,368), 2 = non-active (782) |
| `Age` | `age` | dropped duplicate | deterministic recode of `age_group` (1–5 → 15/25/30/45/55), asserted |
| `Customer Value` | `customer_value` | ablation only | derived, formula undisclosed, leakage-suspect |
| `Churn` | `churn` | label | 495 positives |

## Duplicate disclosure

Exact-duplicate feature vectors: **314 rows beyond first occurrence,
162 duplicate groups, 14 with conflicting labels** (identical under
both the 12-column model-usable key and the 13-feature definition,
since `age` is deterministic — both counts are in
`data/processed/data_quality.csv`). With no ID these may be distinct
customers with identical aggregates, so they are **never deduped**;
instead identical vectors are grouped in the split and every CV fold
(disjointness asserted and tested).

## File inventory

- `raw/customer_churn.csv` — 131,728 B, the only raw file.
- `data_source.json` — provenance + `model_meta` (no versions or
  timestamps in byte-compared tables; download date lives here).
- `processed/` — exactly 16 CSVs, floats at 6 dp, deterministic row
  order: `data_quality`, `feature_summary`, `segment_churn_rates`,
  `split_summary`, `validation_tuning`, `model_metrics`,
  `threshold_metrics`, `alert_budget_metrics`, `calibration_bins`,
  `ablation_metrics`, `permutation_importance`,
  `logistic_coefficients`, `cost_sensitivity`,
  `retention_segments`, `bootstrap_ci`, `scored_test_customers`
  (633 test rows ranked by headline calibrated score; `row_index`
  is positional, not a customer ID).

Total `data/` is well under the portfolio rule (<1 MB per file,
<5 MB per day): raw ≈0.13 MB, processed ≈0.07 MB.

## Rebuild

```bash
.venv/bin/python src/data_pipeline.py            # fetch, verify, build
.venv/bin/python src/data_pipeline.py --offline  # committed raw CSV only
.venv/bin/python src/make_charts.py              # charts from processed CSVs
```

Offline rebuild produces byte-identical processed CSVs
(hash-verified in `tests/test_offline.py`).
