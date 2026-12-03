# Ethics and Limitations — Student Dropout Risk Explorer (Day 26)

**Status:** first-class deliverable, Day 26 of the 60-day Data + AI
portfolio. This sheet travels with every number in the project: it is
linked from the README, rendered in short form on the dashboard
(always visible), reproduced in full as the notebook's final section,
and summarised in `outputs/insights_summary.md`. No dropout rate,
classifier metric, fairness gap, or flagged count in this project may
be presented without its limitation context within one screen or
section of it.

**Purpose.** The risk indicator in this project is a prompt for early
support — a way for a student-support officer to decide whom to check
in with first. It is never a judgement about a student, never a basis
for penalising, screening, or stereotyping anyone, and never a
decision on its own.

## The 10 items

### 1. One institution, one dataset, one year

The data covers 4,424 students enrolled in undergraduate degrees at
**one higher-education institution in Portugal**, in a dataset created
in 2021 (UCI Machine Learning Repository, dataset 697). Nothing here
generalises to other countries, institutions, or years. The dashboard
is a case study of those 4,424 students, not "why students drop out".

### 2. `Enrolled` is a censored outcome

794 students (17.95%) were still enrolled at the end of the normal
course duration — neither graduated nor dropped out. The binary
dropout indicator folds `Enrolled` in with `Graduate` as "not
dropout". That folding is a choice, not a fact about those students:
the three-class confusion matrix is reported alongside every binary
metric so the folding is visible, not hidden.

### 3. Semester performance is measured after enrolment

First- and second-semester performance (approved units, grades) is
only known after enrolment. The full-feature model is therefore an
**early-warning** tool, not an enrolment-time forecast. The
enrolment-only variant (logistic regression AUC 0.834, dropout
recall 0.542) shows what is knowable at enrolment; the full variant
(AUC 0.929, recall 0.768) shows how much earlier warning the semester
data adds. Neither variant predicts a student's future from
enrolment alone.

### 4. Macro variables are cohort-level context, not personal risk factors

Unemployment rate, inflation rate, and GDP have only 9–10 distinct
values across all 4,424 rows — they describe the cohort's economic
backdrop, not any individual student. They are excluded from both
model variants and are shown only as a cohort-context footnote, never
as personal risk factors.

### 5. Group gaps are descriptive, not causal

The gender gap (male 45.1% vs female 25.1% dropout), the age gap
(17–19: 21.0% vs 25+: ~55%), and the scholarship (12.2% vs 38.7%)
and debtor (62.0% vs 28.3%) gaps describe **who drops out more often
in this data**. They do not show why, and they must never be used to
penalise, screen, or stereotype a student. The fairness gaps
(demographic-parity and equal-opportunity differences) are descriptive
disparities in the data and in the model — they show where the
indicator performs differently, not why.

### 6. Thin groups must not carry a rate

No dropout rate is reported for any group with n < 30. Marital-status
widower (n=4), legally separated (n=6), and facto union (n=25) are
pooled as "other" (n=35); the 20 non-Portuguese nationalities are
pooled as "non-Portuguese" (n=110); course 33 (n=12) is omitted from
the course rate table with its n stated. In the test-scope fairness
panel, international-yes (n=26 in test) and special-needs-yes (n=10
in test) are omitted with their n stated. Every fairness rate is
reported with its n, never a bare percentage.

### 7. No identifiable students

The data contains no names, no student identifiers, and no contact
details — only anonymised demographic, socio-economic, and academic
attributes. No personal data beyond the published anonymised
attributes is used. A risk score must never be attached to an
identifiable student from this project.

### 8. No causal identification

Every finding in this project is an **association**. Approving zero
units in semester 1 is associated with a 79.4% dropout rate; it does
not cause dropout, and intervening on that one number is not a
treatment. The dashboard asks what support a flagged student may
need — it does not prescribe action against any student.

### 9. The flag is in-sample for the re-trained model

The shipped indicator (logistic regression, full variant) is
re-trained on all 4,424 students, and the 1,221 flagged students are
its output on that same cohort — so the flag's 88.12% observed
dropout rate is in-sample. The test-set metrics (test n=885) are the
generalisation evidence, and they are shown beside the flag.

### 10. Fairness gaps are not proof of bias

A demographic-parity or equal-opportunity gap is a descriptive
disparity in the data and the model. It is never presented as proof
of bias in the institution, and never as a reason to act against any
group. The largest gaps in this project are for tuition status
(parity 0.721) and age band (parity 0.388) — both track the observed
dropout gaps closely, which is what a model trained on this data
does. The panel reports both gaps side by side and never collapses
them into one number.

## Where each limitation is disclosed

| Surface | Form |
|---|---|
| `ETHICS_AND_LIMITATIONS.md` (this file) | Full text, canonical |
| `README.md` | Limitations section, full text + link here |
| `outputs/insights_summary.md` | Short form, all 10 items |
| `notebooks/analysis.ipynb` | Final section, all 10 items |
| Streamlit dashboard (`src/app.py`) | Ethics panel, short form, always visible |

## Attribution

Data: UCI Machine Learning Repository, Predict Students' Dropout and
Academic Success dataset (Realinho, Martins, Machado & Baptista,
2021), DOI 10.24432/C5MC89, downloaded 2026-12-03. Students enrolled
in undergraduate degrees at one higher-education institution in
Portugal. Licensed under CC BY 4.0.
