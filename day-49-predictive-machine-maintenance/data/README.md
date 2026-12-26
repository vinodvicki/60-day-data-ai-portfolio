# Data — Day 49 Predictive Machine Maintenance

**Read this first.** This project uses the AI4I 2020 dataset: synthetic,
simulated milling-process records, not measurements from real machines. No
result here describes any real machine, factory, or failure rate, and nothing
here is a deployable maintenance system. The data have no timestamp and no
machine identity: this is contemporaneous classification — does this operating
state coincide with a failure label? — not forecasting, remaining-useful-life
estimation, or early warning with lead time. Three of the five failure modes
(heat dissipation, power, overstrain) are deterministic published rules on the
input features, so high model scores largely mean the model recovered the
simulator's rules. The documented-rule baseline is reported beside every ML
result.

## Provenance

- Dataset: AI4I 2020 Predictive Maintenance Dataset, UCI Machine Learning
  Repository dataset 601, S. Matzka (2020), DOI 10.24432/C5HS5C,
  licence **CC BY 4.0**. Introductory paper: Matzka (2020), *Explainable
  Artificial Intelligence for Predictive Maintenance Applications*, Proc.
  AI4I, 69-74, DOI 10.1109/AI4I49448.2020.00023.
- Download URL: https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip
- Fetched (UTC): 2026-12-26T14:10:39Z; zip 522,170 bytes;
  `ai4i2020.csv` 522,048 bytes, SHA-256 `dc6630cd9b1f0f853922fad78a1b6436570d3f1ec863f1dd5c4340ac56bc8a8e`,
  committed byte-for-byte as extracted in `data/raw/ai4i2020.csv`.
- Modifications: none to raw values; derived columns only in processed
  files. Attribution: Matzka / UCI as above. The project MIT `LICENSE`
  covers code only and does not relicense this CC BY 4.0 dataset.
- `data_source.json` records counts, header, rule-column match and known
  discrepancies. Its top-level `synthetic: false` means no locally
  generated fallback data was used; the AI4I dataset itself is synthetic
  simulated records (`dataset.synthetic: true`).

## Columns and leakage rules

`UDI` and `Product ID` are identifiers (never features; retained in
prediction/priority outputs for traceability only). Features are `Type`
plus air/process temperature, rotational speed, torque and tool wear, plus
three disclosed engineered rule quantities in engineered variants
(`temp_diff_K`, `power_W`, `overstrain_ratio`). Target is `Machine failure`
as published (339/10,000 = 3.39%). Mode columns TWF/HDF/PWF/OSF/RNF are
never features; post-hoc per-mode analysis only.

## Verified discrepancies (disclosed, data not repaired)

- Mode positives: TWF 46 (51 documented), HDF 115, PWF 95, OSF 98,
  RNF 19 (5 documented).
- Type counts L 6,000 / M 2,997 / H 1,003 vs documented 50/30/20.
- `Machine failure` is not exactly the OR of modes: 9 failures with no
  mode, 18 mode-flagged non-failures (all 18 RNF), 24 rows with >=2 modes,
  mode positives sum to 373 > 339.
- CSV header `UDI` vs UCI feature table `UID`.
- Computed HDF/PWF/OSF rule flags exactly equal the published columns on
  all 10,000 rows (asserted in the pipeline).

## Regeneration

`.venv/bin/python src/data_pipeline.py` re-fetches and rebuilds;
`--offline` rebuilds all 13 processed CSVs byte-identically from the
committed raw CSV with no network and does not touch `data_source.json`
or the raw file. Score-bearing processed files use 10 decimal places so
hand-recomputed PR-AUC from committed scores matches within 1e-4 (6 dp
created calibrated-score ties, diff 1.26e-4); other processed floats 6 dp.
