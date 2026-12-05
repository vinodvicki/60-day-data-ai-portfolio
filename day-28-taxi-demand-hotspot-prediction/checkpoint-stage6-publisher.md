# Checkpoint — Stage 6 (Publisher / reviewer): Day 28

**Date:** 2026-12-05. **Status:** STAGED ONLY — nothing pushed, driver
not run. Staging: `~/workspace/day-28-push/`;
driver: `~/workspace/day-28-push-root.py`.

## Verified before staging

- Remote head (re-verified live, read-only): `f934115bd9095dd54ca96ff63c7f6b9f6f43cc18`
  (Day 27 batch-b). Day-28 folder absent remotely.
- Remote blobs used: README SHA `f42c60c4b58e9b35e38e70baf11b3ec3bc369275`,
  CHANGELOG SHA `64891fd5b2e14ab339a5de67a473ffd5a0be9ae6`,
  orchestrator SHA `c9824077888ecb9da6e07bfdb18a23c6a9d372ef`.
- Frozen-tree check: 17 referenced files, **0 missing**; coverage
  EXACTLY ONCE (6 browser + 8 batch-a + 40 batch-b = 54 staged
  entries covering 54 on-disk repo files).

## Staged

- Root README (Day 28 row ✅ Done 2026-12-05, planned range → 29–60,
  headline-findings paragraph) + CHANGELOG (Day 28 section) — built
  from the remote blobs.
- `agents/orchestrator.py` as its own driver step (manifest-orchestrator.txt):
  diff vs remote confirms ONLY the Day 28 named-file exemption
  (zone_hour.csv + taxi_hotspots.sqlite, per-file cap AND day total)
  plus the Days 4/6 entries and a detail line that still prints the
  true total. Must ship with this day or CI validate fails on Day 28.
- Manifests: batch1-data (9, incl. sqlite), batch1-data-no-sqlite (8,
  driver uses this), batch2-code-docs (40, incl. vendored
  `src/static/un/world_110m.json` — valid UTF-8, so manifest route —
  and `.streamlit/config.toml`, which the README references but the
  plan §4 tree omits; recorded, not fixed).
- Browser-upload list: 4 charts + dashboard.png (md5
  d5f14fde3ab0200e0925b95884de0ecc, 533,561 bytes) + sqlite.
- push-state.json seeded with head f934115, completed: [].

## Pinned figures

pytest 50/50, coverage **41.54%** (threshold 30); validate 11/11;
black + ruff + mypy clean; notebook 17 cells, 0 errors.

## Parent's next steps

1. Browser-upload the 6 binaries FIRST (one fresh browser task).
2. Re-seed push-state.json expected_head from the live head.
3. Run the driver steps in order: README.md → CHANGELOG.md →
   orchestrator.py → batch-a → batch-b → verify.
4. Verify the live Day 28 page renders and CI goes green.

## Not touched

Day 27; Day 25 coverage mismatch; validator last-line-only pytest
output (separate follow-ups). No GitHub writes, no driver runs.
