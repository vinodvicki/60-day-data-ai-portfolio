# Day 38 — Checkpoint Stage 1: Researcher

**Date:** 2026-12-15. **Role:** researcher only. No code built, nothing
pushed to GitHub, no other files created. No example solutions/notebooks
fetched — source, documentation and licence pages only.

## 1. What was produced

- `day-38-property-price-estimation-model/research_brief.md` — verified
  primary source + licence handling, leakage exclusion list, outlier
  policy, price-band recommendation, metrics, baselines/models/log-target,
  caveats, fallbacks, data-size plan, exact dependency pins, coder
  anchors, planner decisions.
- `day-38-property-price-estimation-model/checkpoint-stage1-researcher.md`
  (this file).
- Probe downloads went to `/tmp` only (`ames.txt`, `ames_doc.txt`,
  `openml42165.json`, small probe files); nothing committed by this stage.
  Read first: portfolio `AGENTS.md`, Day 37 `research_brief.md` /
  `checkpoint-stage1-researcher.md` (format), Day 08 / Day 35 / Day 37
  `requirements.txt` + `pyproject.toml`, root `requirements-dev.txt`.

## 2. Verified numbers (one lean probe pass, 2026-12-15, no key)

- **PRIMARY — Ames Housing, JSE original:**
  `https://jse.amstat.org/v19n3/decock/AmesHousing.txt` HTTP 200,
  **960,807 bytes**, tab-delimited, SHA-256
  `6cfe6cb525ba437de428653a1040e2aed7d696640bf75203786a6d7a0e67cfcc`;
  measured **2,930 rows × 82 cols** (23 nominal / 23 ordinal / 14 discrete
  / 20 continuous + `Order`, `PID` identifiers, per documentation).
  Target `SalePrice`: median **$160,000**, mean $180,796, min $12,789,
  max $755,000, no missing. Sales Ames, Iowa 2006–2010 (2010 partial,
  n=341). Old `ww2.amstat.org/...` URL redirects to the same file.
- **Documentation:** `https://jse.amstat.org/v19n3/decock/DataDocumentation.txt`
  HTTP 200, 19,653 bytes; article `.../v19n3/decock.pdf` HTTP 200,
  377,943 bytes (De Cock 2011, JSE 19(3), DOI 10.1080/10691898.2011.11889627).
  `.xls` variant HTTP 200 but 3,001,856 bytes — rejected (size/parser).
- **Licence:** no CC/public-domain licence stated in the documentation
  file (read in full). JSE data-archive guidelines
  (`https://jse.amstat.org/v1n1/datasets.html`, HTTP 200) require
  contributors to secure permissions to "make the data freely available
  to all". Brief §2.3: use with full attribution, never claim CC0/CC-BY,
  no sublicensing, drop `PID` from committed outputs; commit-vs-gitignore
  the raw file is planner decision #1 (960,807 B < 1 MB cap either way).
- **Outliers verified:** exactly **5 rows `Gr Liv Area` > 4,000** sq ft,
  matching De Cock's documented recommendation to remove them
  (3 Partial $160k–$185k, 1 Abnorml $745k, 1 Normal $755k) → primary
  modelling n=2,925.
- **Fixed price bands measured:** `<$100k / $100–150k / $150–200k /
  $200–300k / ≥$300k` = **237 / 1,016 / 801 / 638 / 238** (full sample);
  quintile edges ≈ $124k/$146.5k/$178.7k/$230k. Recommendation: fixed
  bands + 5-fold OOF predictions so every band keeps n≥237 (brief §5.2).
- **Leakage exclusions:** `Order`, `PID`, `SalePrice`, `Sale Type`,
  `Sale Condition`, `Mo Sold`, `Yr Sold`, `Misc Val` (brief §4, with
  reasons); preprocessing fit on training folds only; structural `NA`
  (no pool/alley/fence…) encoded as category, `Lot Frontage` 490 true NA.
- **Rejected with evidence:** OpenML 42165 `house_prices` API HTTP 200
  but `licence: "NA"` and it is the 1,460-row Kaggle competition split;
  Kaggle mirrors (competition rules, inconsistent labels); OpenIntro
  `ames.csv` HTTP 200 / 957,590 B derived copy, licence page HTTP 406 —
  not verified, not primary.
- **Fallbacks verified:** UCI Real Estate Valuation (id 477, CC BY 4.0,
  414 rows × 6 features, TWD/ping target, data.csv HTTP 200 / 21,553 B);
  sklearn California Housing (20,640 block groups, 1990, target capped
  $500,001 — last resort only, corrupts top band).
- **Pins to reuse:** Day 37 stack verbatim + `scikit-learn==1.9.1` +
  `scipy==1.18.1` (Day 35; sklearn 1.9.1 in all 16 prior ML days incl.
  Day 08/Day 35). Full list brief §9. No new dependency.

**Recommendation:** JSE Ames txt as primary; exclude 5 documented
>4,000 sq ft outliers; fixed dollar price bands on 5-fold OOF predictions;
median + $/sq-ft baselines vs Ridge / RandomForest /
HistGradientBoosting on log1p target, metrics in dollars per band
(MAE/RMSE/MAPE/median-APE/bias/within-±10–20%); caveat-first historical
2006–2010 Ames framing, not an appraisal; data ≈1.5 MB total.

## 3. Known gaps / defects

- Licence is "freely available with attribution", **not** an explicit
  open licence — the one residual risk in this day. Mitigations in brief
  §2.3 (attribution, no CC claim, PID dropped, optional git-ignore-raw
  route). If Victor/planner want zero licence ambiguity, the only clean
  alternative is UCI CC BY 4.0, at the cost of 414 rows / 6 features /
  non-USD unit-area target — a scope change, not a swap.
- No model was trained in this stage, so no error figures exist yet;
  band counts/anchors are descriptive measurements of the probe file,
  to be re-asserted by the coder on fetch (hash in brief §2.1).
- OpenIntro licence unverified (HTTP 406 on its data page); it is not
  relied on for anything.
- Temporal/neighbourhood generalisation will be worse than random-fold
  OOF error (crisis-era drift, spatial leakage) — brief requires the
  sensitivities and the wording, magnitudes unknown until coder runs.

## 4. Next role's first step

Planner: read `research_brief.md`, fix the six decisions in brief §11
(raw-file commit vs git-ignore; headline population; ordinal/part-whole
encoding rules; model/log-target design; sensitivity set; calculator
inputs + chart list), then write `plan.md` with exact file tree +
success checklist. No re-searching of sources.
