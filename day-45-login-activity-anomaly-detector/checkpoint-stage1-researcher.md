# Checkpoint — Stage 1 Researcher (Day 45, 2026-12-22)

## What was produced
- `research_brief.md` (only project file besides this checkpoint;
  day folder created, no code/data/README/config yet — later roles).

## Verified numbers / facts
- Day 44 structure/pins read from disk (research_brief.md, plan.md,
  pyproject.toml, requirements.txt, data/data_source.json):
  checkpoint naming is `checkpoint-stage1-researcher.md`; pins
  pandas==3.1.1 numpy==2.5.5 matplotlib==3.11.2 plotly==7.1.0
  streamlit==1.67.0 requests==2.34.2 pytest==9.2.0 pytest-cov==7.1.0
  jupyter==1.1.1 nbformat==5.11.1 scikit-learn==1.9.1 scipy==1.18.1,
  Python 3.12.3.
- RFC 5737 (verified 2026-12-22, IETF datatracker + IANA registry):
  TEST-NET-1 192.0.2.0/24, TEST-NET-2 198.51.100.0/24,
  TEST-NET-3 203.0.113.0/24 — documentation-only, should not appear
  on the public Internet. All synthetic IPs confined to these.
- Prevalence maths checked by computation: at sensitivity 0.90,
  FPR 1%, precision is 0.647 / 0.311 / 0.083 / 0.009 at prevalence
  2% / 0.5% / 0.1% / 0.01% (alerts/10k 278 / 145 / 109 / 101).
- Proposed design: 400 users, 140 simulated days
  (2025-09-01–2026-01-18), 14-day burn-in, chronological
  train 70 d / validation 28 d / test 28 d, ≈81k normal events,
  ≈2.5% anomaly prevalence in scored splits (≈416 test anomalies,
  ≈80/type), 5 primary anomaly types + held-out password-spraying
  type (test-only) + parameter-shift set (seed 1042).

## Known gaps / decisions for planner
- Synthetic-only by roadmap design (privacy + ground truth);
  circularity caveat and hard negatives are mandatory, not optional.
- Roadmap "NLP" is boilerplate: login logs have no text; brief says
  so explicitly — reason codes are explainability, not NLP.
- Planner must freeze: generator parameters, causal feature list,
  current-outcome decision point, rule set, calibration route,
  FPR budget (proposed validation FPR ≤1% + sweep), S1/S2/S3 scope.

## Next role's first step
Planner: freeze protocol, generator parameters, split, threshold
rule, file tree, charts and success checklist in `plan.md`.
