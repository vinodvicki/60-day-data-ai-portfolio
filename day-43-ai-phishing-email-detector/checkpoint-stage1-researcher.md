# Checkpoint — Stage 1 Researcher (Day 43, 2026-12-20)

## What was produced
- `research_brief.md` (only project file besides this checkpoint and
  copied Day 42 config: LICENSE, .pre-commit-config.yaml, pyproject,
  requirements, .gitignore with `data/raw/cache_*`).

## Verified numbers
- Nazario `phishing-2023`: 419 mbox messages, 7.5 MB;
  `phishing-2024`: 403 incl. 1 folder-internal placeholder, 15 MB.
  Licence CC BY 4.0 verified in source README.txt + LICENSE.txt.
- SpamAssassin `20030228_easy_ham` 2,500, `hard_ham` 250, `spam` 500.
  No licence granted; copyright remains with senders (readme.html) —
  no CC claim anywhere.
- UCI SMS Spam CC BY 4.0 verified but SMS not e-mail (fallback only);
  Kaggle composite rejected (auth + licence laundering).

## Known gaps / decisions for planner
- Era/source confound (ham 2002–03 vs phishing 2023–24) is the central
  caveat; plan must include hard_ham FP slice, 2023→2024 sensitivity,
  spam transfer check. Redacted truncated extracts only in repo.

## Next role's first step
Planner: freeze file tree, split rule, threshold rule, chart list and
§8 checklist in `plan.md`.
