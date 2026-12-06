# Day 29 — Road Accident Risk Dashboard: Insights


**Window:** 2025-12-03 → 2026-12-02 (12 months, data as of 2026-12-02, accessed 2026-12-06).
**Total crashes:** 84,509 · **persons injured:** 50,388 · **persons killed:** 223 ·
**populated grid cells:** 905 · **hotspot cells (z ≥ 2.0 and ≥ 5 crashes):** 46.

## Top-10 hotspot cells (incident summaries)

1. Cell (40.755, -73.985) — 514 crashes, 267 injured, 0 killed, z = 4.96, most common street: W 42 ST
2. Cell (40.695, -73.985) — 476 crashes, 241 injured, 1 killed, z = 4.52, most common street: TILLARY ST
3. Cell (40.755, -73.995) — 467 crashes, 180 injured, 1 killed, z = 4.41, most common street: W 34 ST
4. Cell (40.685, -73.975) — 403 crashes, 201 injured, 0 killed, z = 3.66, most common street: FLATBUSH AVE
5. Cell (40.715, -73.995) — 397 crashes, 191 injured, 2 killed, z = 3.59, most common street: CANAL ST
6. Cell (40.745, -73.985) — 394 crashes, 233 injured, 0 killed, z = 3.56, most common street: 5 AVE
7. Cell (40.795, -73.945) — 365 crashes, 228 injured, 0 killed, z = 3.22, most common street: E 106 ST
8. Cell (40.805, -73.935) — 364 crashes, 193 injured, 1 killed, z = 3.21, most common street: E 125 ST
9. Cell (40.845, -73.935) — 364 crashes, 230 injured, 3 killed, z = 3.21, most common street: AMSTERDAM AVE
10. Cell (40.745, -73.975) — 361 crashes, 226 injured, 0 killed, z = 3.17, most common street: E 34 ST

## Temporal shape

- **Peak hour:** 16:00 with 5,243 crashes across the window (weekday and weekend combined).
- **Peak day:** Friday with 13,036 crashes.
- **Monthly trend:** worst month 2026-10 (7,829 crashes); quietest full month 2026-02 (6,494 crashes); the final month 2026-12 is a stub ending 2026-12-02 (397 crashes).

## Context

- **Top contributing factor:** Driver Inattention/Distraction — 9,558 crashes (11.31% of all crashes). "Unknown factor" share (Unspecified / Does Not Apply): 62.65%.
- **Top vehicle type:** Station Wagon/Sport Utility Vehicle — 25,052 crashes (29.64%).
- **Top street:** BELT PARKWAY (Brooklyn) — 976 crashes, 877 injured, 4 killed.
- **Borough with the most crashes:** Brooklyn — 26,953 crashes (31.89%). Borough shares are labels only, not per-capita rates.
- **Severity split:** pedestrians 9,251 injured / 102 killed; cyclists 4,719 injured / 8 killed; motorists 32,572 injured / 74 killed.
- **Crashes without coordinates:** 2,570 (3.04%) are excluded from the map and hotspot counts but stay in every other metric.

## Finding 1 — Persistent hotspots cluster on a few corridors

The top hotspot cell (40.755, -73.985) holds 514 crashes at z = 4.96, and the top street overall is BELT PARKWAY (976 crashes). Recurring crashes concentrate in a small number of cells and streets rather than spreading evenly across the city — 46 of 905 populated cells clear the hotspot rule.

## Finding 2 — Crashes spike in the evening peak and on Fridays

The 16:00 hour is the busiest (5,243 crashes) and Friday is the worst day (13,036 crashes). The monthly total moves between 6,494 and 7,829 crashes across full months, so timing — not just place — is a lever for enforcement and signal timing.

## Finding 3 — Driver Inattention/Distraction dominates, but a large share is unknown

Driver Inattention/Distraction accounts for 11.31% of crashes, yet 62.65% of crashes carry an "Unspecified" / "Does Not Apply" factor, so no causal claim can rest on the factor ranking alone. Pedestrians bear a disproportionate share of the severe outcomes: 102 of 223 people killed were pedestrians.

## Recommendation

A road-safety analyst should investigate the top-10 hotspot cells first — starting with (40.755, -73.985, W 42 ST) and BELT PARKWAY — with site visits and signal / enforcement reviews timed around the 16:00 peak. The evidence supports prioritising places and times, not blaming a single cause: the unknown-factor share is too large for a factor-led intervention.

## Limitations

- One 12-month window only, NYC only; data as of 2026-12-02 (NYPD reporting lag ~4 days).
- No trained prediction: the hotspot z-score is a descriptive flag on one year of data.
- Grid cells are ≈1.1 km, not exact addresses; incident summaries name the most common street in a cell, not a pinpointed address.
- "Unspecified" factor is unknown, not a cause; borough shares are not per-capita rates; NYPD data is as reported.
