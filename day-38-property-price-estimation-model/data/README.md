# Day 38 — Data Provenance

Historical sample: homes sold in Ames, Iowa, 2006–2010 (including the
housing-crisis period; 2010 is a partial year), prices in nominal
dollars of that period. Retrospective modelling exercise — not a
valuation, appraisal, listing-price recommendation, or lending/tax
assessment for any current property.

## Source

- **Data:** `https://jse.amstat.org/v19n3/decock/AmesHousing.txt` —
  HTTP 200, **960,807 bytes**, tab-delimited, SHA-256
  `6cfe6cb525ba437de428653a1040e2aed7d696640bf75203786a6d7a0e67cfcc`,
  **2,930 rows × 82 columns** (23 nominal / 23 ordinal / 14 discrete /
  20 continuous + `Order`, `PID` identifiers). Downloaded 2026-12-15
  by `src/data_pipeline.py`; bytes, hash and anchors asserted on fetch
  (SalePrice median $160,000, min $12,789, max $755,000, no
  missing/≤0; exactly 5 rows with `Gr Liv Area > 4000`; full-sample
  fixed-band counts 237/1,016/801/638/238; 28 neighbourhoods;
  `Lot Frontage` 490 NA).
- **Documentation (linked, not committed):**
  `https://jse.amstat.org/v19n3/decock/DataDocumentation.txt` —
  19,653 bytes, SHA-256
  `93d741d17422cca39584c6f03fd3f45194501101790bd8241e33d21c991e3eed`.
- **Article:** De Cock, D. (2011), "Ames, Iowa: Alternative to the
  Boston Housing Data as an End of Semester Regression Project",
  *Journal of Statistics Education* 19(3),
  DOI 10.1080/10691898.2011.11889627. Origin: Ames, Iowa Assessor's
  Office records for residential properties sold in Ames, IA,
  2006–2010.

## Licence wording

Source: Ames Housing data, Ames (Iowa) Assessor's Office, compiled by
Dean De Cock (2011), *Journal of Statistics Education* 19(3), via
jse.amstat.org. The Journal of Statistics Education data archive
requires contributors to make data freely available to all; no Creative
Commons or public-domain licence is stated for this dataset, and none
is claimed here. No endorsement by JSE, the ASA, Dean De Cock or the
Ames Assessor's Office is implied. The committed extract drops the
`Order` and `PID` identifier columns (see below).

The day-folder `LICENSE` (MIT, Victor) covers this project's code and
writing only; it does not license, sublicense or re-license the data.

## Committed extract and transformation

`data/raw/ames_housing_slim.txt` — **915,024 bytes**, SHA-256
`ace6d264aead865c1a1b4664af18ab9dab39d2db97599cd683d101fac472959b`,
2,930 rows × **80 columns**: all rows in source order, tab-delimited,
every source column except `Order` and `PID`, values otherwise
verbatim (the transformation is textual column dropping; provenance
for the un-slimmed source is the URL/bytes/SHA-256 above and in
`data/data_source.json`). The transient source download
(`data/raw/ames_housing_source.txt`, git-ignored by exact path) is
deleted by the pipeline immediately after slimming, so `PID` never
sits in the tree. No committed file contains `PID` or `Order`;
`record_index` (0-based position in the slim extract) is the only row
key in processed outputs.

Primary modelling population: all sale conditions minus the 5
`Gr Liv Area > 4000` outliers → **n = 2,925** (band counts
237/1,016/798/638/236). Cleaning, missing-value handling per column
and the raw→clean name mapping are recorded in
`data/processed/feature_dictionary.csv` (80 slim columns) and
`data/processed/cleaning_audit.csv`; method detail is in
`docs/methods_and_caveats.md`.

## Processed files

10 CSVs in `data/processed/` (schemas fixed in `plan.md` §5; money
2 dp, ratios/% 6 dp): `model_comparison.csv` (6 models),
`error_by_band.csv` (6 × 5 bands), `oof_predictions.csv` (2,925 rows),
`permutation_importance.csv` (76 features), `sensitivity_results.csv`
(12 rows), `subgroup_error.csv`, `predicted_band_summary.csv`,
`cleaning_audit.csv`, `excluded_outliers.csv` (5 rows),
`feature_dictionary.csv` (80 rows). Committed `data/` totals under
1.4 MB; every file is under 1 MB.

## Re-download / rebuild

```bash
python src/data_pipeline.py            # live: fetch, verify, slim, rebuild
python src/data_pipeline.py --offline  # rebuild from committed slim extract
```

Offline rebuild is byte-identical and does not touch
`data/data_source.json` (tested in `tests/test_offline.py`). If the
JSE file is unreachable after retries and no slim extract exists, the
pipeline stops and reports; no synthetic substitute is built.

## Hand validation (coder, 2026-12-15)

Recomputed independently from `data/processed/oof_predictions.csv`
with the stdlib `csv` module (not the pipeline code):

- Winner (Ridge) <$100k band MAE: n = 237, recomputed
  **$12,858.180717** vs `error_by_band.csv` $12,858.18 — diff
  **+$0.000717**, explained by OOF predictions being rounded to cents
  in the committed CSV.
- Winner <$100k band median APE: recomputed **10.346625%** vs CSV
  10.346629% — diff **−0.000004 pp** (same cent-rounding).
- Median-baseline overall MAE: recomputed **$55,737.435214** vs
  `model_comparison.csv` $55,737.44 — diff **−$0.004786**
  (cent-rounding).

Tester: please re-verify one band metric independently per plan §7.
