# Day 43 data — provenance, layout, licences

All real (`synthetic: false`), fetched live once on 2026-12-20. Exact
URLs, SHA-256 of downloads, cleaning counts and licences:
[`data_source.json`](data_source.json).

## Sources

| Source | URL | Licence |
|---|---|---|
| Nazario phishing 2023/2024 | `https://monkey.org/~jose/phishing/phishing-2023` (+`-2024`) | CC BY 4.0, attribution Jose Nazario (verified in source README/LICENSE) |
| SpamAssassin easy/hard ham, spam | `https://spamassassin.apache.org/old/publiccorpus/20030228_*.tar.bz2` | **No licence granted**; copyright remains with original senders; offered for spam-filter testing, never send into a live system |

Era confound: phishing 2023–24 vs ham 2002–03. See README caveats.

## Raw extracts (committed, redacted, each <1 MB)

- `raw/nazario_phishing_extract.csv` — 718 rows.
- `raw/spamassassin_ham_extract_part{1,2,3}.csv` — 2,704 rows total
  (split so each file is <1 MB).
- `raw/spamassassin_spam_extract.csv` — 470 rows, transfer check only.

Columns: `msg_id,label,source,year,subject,text,sender_domain_hash,
has_html,has_attachment`. Redaction: URLs→`urltoken`, e-mail
addresses→`emailtoken`, 4+ digit runs→`numtoken`, corpus-identity
artefacts removed; subject ≤160 chars, body ≤1,200 chars; recipient
headers dropped. Raw mbox/tar downloads are git-ignored
`raw/cache_*` and are not committed.

## Processed (deterministic; `--offline` rebuilds byte-identically)

`split_assignments.csv` (2,052/685/685, group-disjoint),
`model_metrics.csv`, `validation_predictions.csv`,
`test_predictions.csv`, `threshold_sweep.csv`, `calibration_bins.csv`,
`subgroup_metrics.csv`, `error_cases.csv`, `top_terms.csv`,
`model_vocab.csv` (term/idf/coefficient for dashboard scoring),
`engineered_model.csv`, `feature_summary.csv`,
`sensitivity_metrics.csv`.
