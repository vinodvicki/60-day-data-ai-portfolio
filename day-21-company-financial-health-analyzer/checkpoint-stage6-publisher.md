# Checkpoint — Stage 6: Publisher (staging only)

**Date:** 2026-11-28 (America/Los_Angeles).
**Status:** STAGED FOR PUSH. No GitHub writes were attempted in this run
(staging only, per the task constraint).

## What was done

- Re-verified the remote state: head still
  `4a983b48f6255468a0543c1374ba0fa5e2db74c5` (Day 20 code commit);
  no `day-21-*` folder exists remotely.
- Downloaded the remote root `README.md` blob (SHA
  `1eb73463e8fc2c85ceacc1acc421312b020e9e5f`, 31,677 bytes) and remote
  `CHANGELOG.md` blob (SHA `0ce6bc11e2c563e3ed9f048b7b3f6c3f293cb5ec`,
  7,351 bytes) — the staged root files are built from these blobs,
  never from the local root copies.
- Ran the frozen-tree check: all 4 charts + `screenshots/dashboard.png`
  are embedded in the day README and exist on disk; every file the
  pipeline/tests/dashboard read is named in a push batch; no
  git-ignored `*_companyfacts.json` is in any batch.
- Staged everything under `~/workspace/day-21-push/`:
  `remote-README.md`, `remote-CHANGELOG.md`, `root-README-new.md` +
  `root-readme-args.json`, `CHANGELOG-new.md` + `changelog-args.json`,
  `manifest-batch1-data.txt` (11 files), `manifest-batch2-code-docs.txt`
  (32 files), `browser-upload-list.txt` (5 PNGs), `stage_day21.py`.
  Push driver `~/workspace/day-21-push-root.py` created (NOT run).
- Wrote `publisher_handoff.md` in the day folder with the exact resume
  steps, verified head, blob SHAs, test results, and PNG list.

## Gate results carried into this stage

- pytest 35/35, coverage 75.47% (threshold 30); black/ruff/mypy clean.
- Orchestrator validate 10/11 — documented false FAIL (data-size check
  counts git-ignored JSONs on disk; committed `data/` is 374 KB; CI on a
  fresh checkout will be 11/11).
- Smoke ports 8502/8503, HTTP 200 on `/` and `/_stcore/health`;
  `screenshots/dashboard.png` 1280×4814, 587,797 bytes, md5
  `efa6403e05ba9d97f0c0858c9c785b60`.
- Hand-validation: three exact diffs 0.0 (AAPL FY2024 revenue,
  NVDA FY2026 YoY growth, NVDA FY2026 Z′).

## Pending (parent action)

1. Browser-upload the 5 PNGs first.
2. Re-check head (must still be `4a983b48…`).
3. Run `~/workspace/day-21-push-root.py README.md`, then `CHANGELOG.md`,
   then push-files batch A, then batch B.
4. Verify the live page renders and check the CI run result.
