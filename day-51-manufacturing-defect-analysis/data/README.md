# Data — Day 51 Manufacturing Defect Analysis

## Source and licence

Steel Plates Faults, UCI Machine Learning Repository dataset 198,
Buscema, Terzi & Tastle (2010), DOI 10.24432/C5J88N, **CC BY 4.0**
(data licence; the project code is MIT — the two licences are
different and both apply to their respective parts).
Downloaded 2026-12-28 from
`https://archive.ics.uci.edu/static/public/198/steel+plates+faults.zip`
(100,890 B). Attribution: Buscema, Terzi & Tastle (2010), Steel Plates
Faults, UCI Machine Learning Repository, DOI 10.24432/C5J88N, CC BY 4.0.

## Warning: faults only, no denominator

Every row is already a fault. There are no defect-free plates, no
production denominator, no timestamps, no plate/shift/machine IDs, no
spec limits, severity or cost fields. Shares are shares **among
recorded faults**, never defect rates. Row order is file order, not
time. One undocumented source donated 2010-10-25; plant, line, dates
and sampling frame are undocumented.

## Raw files (committed verbatim, provenance record)

| File | Bytes | SHA-256 |
|---|---|---|
| `raw/Faults.NNA` | 299,482 | `08994f5b0185a8e6cc22afe9910fd36834990fb1ca30852ed79012a832fbff55` |
| `raw/Faults27x7_var` | 497 | `887dbfa140b48877b706865ef277550dc0203699243c600e24bfe8b090a9a953` |

Zip SHA-256 `cb8eb9859198b63f053e443513036b401746fa517ef58bd17c846c6741c93919`.
Machine-readable provenance: [`data_source.json`](data_source.json)
(`synthetic: false`). Each raw file is <1 MB and the day total is
≪5 MB, so raw data is committed per portfolio rule; `.gitignore` does
not exclude `data/`.

## Schema

Headerless whitespace matrix, 1,941 × 34, columns in
`Faults27x7_var` order: 27 features (`X_Minimum` … `SigmoidOfAreas`,
including raw spellings `Length_of_Conveyer` [sic]) then 7 binary fault
indicators (`Pastry`, `Z_Scratch`, `K_Scatch` [sic], `Stains`,
`Dirtiness`, `Bumps`, `Other_Faults`).

Label derivation: the single multiclass label is the one indicator
equal to 1, derived **only after asserting** every indicator value
∈ {0,1} and every row sum = 1 (verified: 0 violations; counts
Other_Faults 673, Bumps 402, K_Scatch 391, Z_Scratch 190, Pastry 158,
Stains 72, Dirtiness 55). The indicators are the label and never enter
any feature matrix (leakage-guard test in `tests/test_features.py`).
`TypeOfSteel_A300 + TypeOfSteel_A400 = 1` for every row. No missing
values, duplicates, or constant columns (`processed/data_quality.csv`).

## Processed tables (15, exact)

`class_summary`, `data_quality`, `split_summary`,
`process_associations`, `feature_associations`, `cv_summary`,
`ablation_summary`, `model_metrics`, `per_class_metrics`,
`confusion_matrix`, `permutation_importance`, `anomaly_flags`,
`validation_predictions`, `test_predictions`, `model_meta` — all in
`processed/`, floats at 6 dp (prediction probabilities 10 dp).

## Rebuild

```bash
python -m src.data_pipeline --offline   # from committed raw, no network
python -m src.data_pipeline             # re-download from UCI + provenance
```

The offline rebuild is byte-identical (hash-verified in
`tests/test_offline.py`).
