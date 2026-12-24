# Checkpoint — Stage 4 Tester (Day 47, 2026-12-24)

## What was produced

- `test_report.md` — full gate results, hand validation,
  headline verification, escalation adjudication, defects D1–D3.
- `checkpoint-stage4-tester.md` — this file.
- `screenshots/dashboard.png` overwritten with tester's own
  full-page capture (791,708 B, 770×6600).
- No code/docs/data edited; no GitHub; root README/CHANGELOG/
  day-log untouched.

## Verified numbers

- Verdict: **CONDITIONAL PASS (option a)** — ship sample
  findings with published bias/uncertainty caveat + plan-gate
  amendment; no redesign/re-fetch/modulo-digit change.
- pytest **38 passed, coverage 76.88%** (`--cov=src
  --cov-fail-under=30`); black/ruff clean; mypy clean 11 files
  (inside day folder); py_compile OK — all in coder's `.venv`
  (Python 3.12.3), nothing installed.
- Offline rebuild (`PYTHONHASHSEED=12345`): all 18 processed
  files + `data_source.json` sha256-identical before/after.
- Notebook 32 cells, 0 errors. Sizes: max data file 186,706 B,
  `data/` 441,286 B. Privacy: 13-column allowlist header, no
  name/address/phone/lat-long in any committed CSV.
- Smoke: fresh port **8504** (free before/after), `/` 200,
  `/_stcore/health` 200 `ok`, clean log, screenshot 791,708 B
  inspected full-page (banner first, KPIs 174,133/26,272/
  2,637/5,463/53.8%/68.7%/85), server killed, port free.
- Hand metric: critical share 91,984/170,910 = 53.8201% from
  raw counts = processed 0.538201, diff 0.
- All README/insights headline figures verified against
  committed CSVs (list in test_report.md); caveat-first, no
  safety ranking.
- Escalation: Queens diff −1.785 pp vs cluster-robust SE
  1.175 pp (delta) / 1.173 pp (CAMIS bootstrap B=20,000);
  95% interval [22.22, 26.83] contains exact 26.30%; z=1.52
  (1.60 FPC-adj). Caribbean +1.081 pp, SE 0.719 pp, interval
  [3.47, 6.28] contains exact 3.72%. Only 2/51 diffs >1 pp;
  cluster-constant dims (borough/cuisine) large, within-cluster
  dims tiny (type max 0.448, critical max 0.077). Centered
  bootstrap: P(borough max >1 pp)=0.76 at this design —
  gate mis-calibrated, draw ordinary.

## Known gaps / defects

- D1 (major, process): 1.785 pp > plan 1.0 pp gate —
  adjudicated as gate mis-calibration; needs orchestrator
  amendment + optimizer to publish SE/interval quantification
  in methods/README/insights (docs only).
- D2 (minor): README.md:53 + data/README.md:93 say
  inspections gzip 83,205 B; actual 83,887 B. Fix figures.
- D3 (minor, cosmetic): chart 03 y-labels truncated mid-word;
  not a blocker.

## Next role's first step

Optimizer: read `test_report.md` §"Escalation adjudication";
add the cluster-robust SE/interval wording (Queens SE ≈1.2 pp,
exact inside 95% interval; Caribbean SE ≈0.7 pp) to
`docs/methods_and_caveats.md` with short form in README/
insights, fix D2 sizes, optionally D3 labels; re-run pytest +
mypy after doc edits; do not re-fetch or change the sample.
