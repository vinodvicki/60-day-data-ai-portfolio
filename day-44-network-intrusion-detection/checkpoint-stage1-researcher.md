# Checkpoint — Stage 1 Researcher (Day 44, 2026-12-21)

## What was produced
- `research_brief.md` (only project file besides this checkpoint and
  copied Day 43 config: LICENSE, .pre-commit-config.yaml).

## Verified numbers
- RT-IoT2022 (UCI id 942) live fetch: HTTP 200, 43,441,554 bytes,
  123,117 rows × 85 cols, CC BY 4.0 on the UCI page, DOI
  10.24432/C5P338. Normal 12,507 (10.16%), attack 110,610 (89.84%),
  DOS_SYN_Hping alone 94,659. Duplicates 5,195 (excl. id);
  6 conflicting-label feature vectors; window-size tool fingerprint
  (`fwd_init_window_size==64` exactly on DOS rows).
- Rejected with evidence: UNSW-NB15 (academic-only, no
  redistribution, official page 503 / SharePoint, mirrors swapped),
  CICIDS2017 (vague licence, leakage), NSL-KDD (official download
  withdrawn), KDD99 (CC BY but 1998, ~78% duplicates).

## Known gaps / decisions for planner
- Inverted prevalence is the central caveat; FP-first metrics,
  per-category recall, prevalence scenarios, fingerprint and
  leave-one-out sensitivities are mandatory, not optional.

## Next role's first step
Planner: freeze protocol, split, threshold rule, file tree, charts
and success checklist in `plan.md`.
