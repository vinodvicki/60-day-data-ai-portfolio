# Checkpoint — Stage 1 Researcher (Day 51, 2026-12-28)

Produced: `research_brief.md` (only file besides this checkpoint; no data
downloaded, per researcher gate).
Verified: Steel Plates Faults (UCI 198, Buscema, Terzi & Tastle 2010,
DOI 10.24432/C5J88N, CC BY 4.0 on UCI record) selected —
https://archive.ics.uci.edu/static/public/198/steel+plates+faults.zip,
98.5 KB zip (`Faults.NNA` 292.5 KB + `Faults27x7_var` 497 B), 1,941
instances, 27 features + 7 binary fault indicators, no missing values,
donated 2010-10-25. Expected class counts (secondary literature, coder
verifies from file): Other_Faults 673, Bumps 402, K_Scatch 391,
Z_Scratch 190, Pastry 158, Stains 72, Dirtiness 55 (top 3 = 75.53%).
Rejected: SECOM (UCI 179, CC BY 4.0, DOI 10.24432/C54305) kept as
fallback only — binary pass/fail, 104/1,567 fails, anonymised, no Pareto
categories; APS Scania (UCI 421) licence ambiguity (CC BY 4.0 footer vs
embedded GPL v3) + 42.6/11.4 MB files; AI4I synthetic + Day 49 reuse;
MVTec AD CC BY-NC-SA + form; Bosch Kaggle unclear licence + gate + size.
Known gaps: no timestamps (roadmap time-series skill not satisfiable;
row order is not time), no defect-free plates/denominator (Pareto =
share among recorded faults, not defect rate), Other_Faults catch-all is
largest class, plant/dates/sampling undocumented, derived-index formulas
undocumented, features measure the fault at inspection (only steel
type/thickness/conveyor length are upstream process context).
Next role first step: planner confirms label construction (argmax after
row-sum=1 assert), leakage guard (7 indicators never features), feature
ablations and file tree in plan.md.
