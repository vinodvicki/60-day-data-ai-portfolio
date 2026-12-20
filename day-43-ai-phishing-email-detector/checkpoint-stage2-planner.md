# Checkpoint — Stage 2 Planner (Day 43, 2026-12-20)

## What was produced
- `plan.md` (file tree §5, pre-registered split/threshold/winner
  rules §4, gates §6, success checklist §8). No code/data yet.

## Verified numbers carried forward
- Phishing 419 (2023) + 403 (2024, incl. 1 placeholder); ham
  2,500 easy + 250 hard; spam 500 transfer-only. Licences as brief.

## Known gaps
- Exact post-dedupe counts, extract file sizes, and whether ham
  extract needs splitting are coder's to freeze in data_source.json.
  If TF-IDF+engineered does not beat TF-IDF-only on validation
  PR-AUC, simpler model ships (pre-registered tie/complexity rule).

## Next role's first step
Coder: provision venv (Day 42 pins), fetch once to git-ignored cache,
build redacted extracts + pipeline + model + charts + app + tests.
