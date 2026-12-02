# Day 24 — Software Adoption Trend Dashboard: Insights

All numbers below are traceable to `data/processed/new_repo_counts.csv`,
`indicators.csv`, `flagship_health.csv`, `clusters.csv`, and
`nlp_terms.csv` (fetched 2026-12-01 from the GitHub REST API). Counts are
new public repositories created per year — a flow indicator, not total
repos or market share.

## The 17 items and their 2025 new-repo counts

**Languages** (cohort total 23,540,867): JavaScript 7,322,546 (31.1%),
Python 6,865,420 (29.2%), TypeScript 4,500,427 (19.1%), Java 2,630,660
(11.2%), C# 1,080,086 (4.6%), Go 389,465 (1.7%), Kotlin 355,771 (1.5%),
Rust 243,504 (1.0%), Swift 152,988 (0.6%).

**Frameworks** (cohort total 152,211): React 65,705 (43.2%), Next.js
35,362 (23.2%), Spring Boot 13,766 (9.0%), Flask 12,057 (7.9%), Django
8,366 (5.5%), Laravel 6,747 (4.4%), Angular 5,887 (3.9%), Vue 4,321
(2.8% — lower bound, see below).

## Headline growth (YoY 2024→2025) and 3-year CAGR

| Item | YoY 2024→2025 | CAGR 2023→2025 |
|---|---|---|
| TypeScript | +99.9% | +65.8% |
| Python | +70.1% | +46.2% |
| Flask | +44.7% | +24.1% |
| Next.js | +36.2% | +17.7% |
| Rust | +27.7% | +22.1% |
| React | +26.1% | −1.8% |
| Spring Boot | +23.4% | +11.5% |
| Go | +21.9% | +20.1% |
| JavaScript | +19.2% | +12.0% |
| Laravel | +16.9% | +3.0% |
| C# | +14.9% | +7.7% |
| Java | +12.1% | +5.3% |
| Kotlin | +9.6% | +5.7% |
| Vue | +7.4% | −12.6% |
| Swift | +3.4% | −4.2% |
| Angular | −5.3% | −13.6% |
| Django | −6.4% | −10.9% |

Fastest within each group: TypeScript (+99.9%) among languages, Flask
(+44.7%) among frameworks. Slowest: Swift (+3.4%) among languages,
Django (−6.4%) among frameworks. Note the survivorship-bias caveat: YoY
rates are upper bounds on true creation growth, because repos created in
2023/2024 and deleted since are invisible to the 2023/2024 windows.

## Adoption-momentum ranking (within group)

Weights: growth 0.40, scale 0.25, release cadence 0.20, recency 0.15 —
each min–max normalised within its group. A relative ranking inside this
dashboard, not an absolute measure of adoption.

**Languages:** 1. TypeScript 78.4 · 2. Python 67.2 · 3. JavaScript 66.5 ·
4. C# 44.1 · 5. Java 37.0 · 6. Rust 33.0 · 7. Go 28.7 · 8. Kotlin 25.5 ·
9. Swift 18.4.

**Frameworks:** 1. React 74.4 · 2. Next.js 71.1 · 3. Flask 63.4 ·
4. Spring Boot 55.9 · 5. Laravel 43.2 · 6. Angular 38.7 · 7. Django 21.0 ·
8. Vue 10.8.

Momentum was computed for all 17 items — none missing. Flow and momentum
rank different items: JavaScript is #1 on 2025 flow but #3 on momentum
(TypeScript's +99.9% growth outweighs JavaScript's scale); Flask is #4
on framework flow but #3 on momentum; Django is #5 on flow but #7 on
momentum (negative growth and zero releases in the last 365 days).

## Clusters (k-means k=3, random_state=42)

Silhouette score **0.2387 — weakly separated** (below the 0.25 threshold),
so the clusters are loose groupings of this 17-item set, not a firm
taxonomy. Labels were assigned after inspecting the centroids:

- **Cluster 2 — High-volume incumbents** (centroid: log10 new repos
  2025 = 6.29, mean growth +53.8%): JavaScript, Python, TypeScript,
  React.
- **Cluster 0 — Fast risers** (centroid: log10 new repos 2025 = 4.32,
  mean growth +18.5%): Go, Rust, Next.js, Spring Boot, Flask, Django,
  Laravel, Angular, Vue. Note the label describes the cluster average:
  Django (−6.4%) and Angular (−5.3%) inside it shrank on flow.
- **Cluster 1 — Steady niche** (centroid: log10 new repos 2025 = 5.80,
  mean growth +10.0%): Java, C#, Kotlin, Swift.

## Flagship-health highlights

- **Stars:** React 253,006 (most), Vue 212,564, Go 140,022, JavaScript
  124,114; fewest C# 18,478. Group medians: languages 78,505, frameworks
  96,755. **Forks:** React 51,900 (most); group medians: languages
  14,521, frameworks 33,154.
- **Issues per 1k stars** (maintenance-load proxy): dotnet/runtime 460.4
  (highest by far), Swift 137.2, Python 119.4, Rust 103.1, Go 71.3,
  TypeScript 47.3, Next.js 28.9, Java 18.1, Kotlin 10.5, JavaScript 10.4,
  Angular 9.7, React 6.5, Django 5.8, Vue 3.0, Laravel 0.4, Flask 0.1
  (lowest). The spread itself is a finding, not an error.
- **Recency:** 15 of 17 flagships are "active" (pushed within the last 30
  days); 14 of them pushed on the reference date itself or the day before
  (Laravel pushed 6 days before). Flask is "quiet" (32 days since push);
  Vue is "stale" (782 days — the legacy Vue 2 repo, see below).
- **Release cadence (last 365 days):** JavaScript 65, Angular ≥69 (lower
  bound — exactly 100 releases returned), Next.js ≥12 (lower bound),
  Spring Boot 24, Laravel 21, Rust 16, Swift 11, Kotlin 8, TypeScript 5,
  React 31, Vue 0, Flask 1. **Zero releases:** Python, Java, Go, Django
  publish no GitHub Releases at all (the API returns an empty list) —
  their cadence is 0 and their NLP corpora are description + topics only.

## NLP: what the release notes talk about (descriptive only)

Corpus: 1,004 documents, 81,190 tokens across all 17 flagships. Top 15
terms overall: `https` (7,034), `com` (6,422), `https com` (5,833),
`rust` (2,182), `spring` (1,937), `node` (1,639), `nodejs` (1,450),
`com nodejs` (1,388), `nodejs node` (1,310), `dotnet` (1,244), `issues`
(1,198), `lang` (1,050), `rust lang` (1,042), `react` (970), `boot`
(966). The top three are URL fragments from links inside release
bodies — a corpus artefact of the frozen tokenisation, disclosed here.

Top terms per item (with corpus size): JavaScript — `node` (1,623),
`nodejs` (1,449), `https` (1,434); 108 docs / 14,598 tokens. Rust —
`rust` (2,182), `https` (1,064), `lang` (1,042); 104 / 14,271. Spring
Boot — `spring` (1,937), `boot` (964), `spring boot` (960); 80 / 13,287.
React — `https` (1,022), `com` (1,003), `react` (964); 105 / 8,325. C#
— `dotnet` (1,244), `https` (805), `com` (802); 90 / 8,215. Angular —
`angular` (731), `https` (719), `com` (364); 77 / 6,303. TypeScript —
`typescript` (875), `issues` (422), `https` (368); 67 / 4,566. Kotlin —
`https` (333), `com` (327), `https youtrack` (327); 36 / 4,277. Vue —
`closes` (223), `vue` (77), `ssr` (51); 78 / 3,209. Laravel —
`laravel` (426), `laravel laravel` (207), `com` (206); 104 / 1,847.
Flask — `flask` (106), `https` (88), `com` (71); 44 / 1,199. Next.js —
`https` (36), `vercel` (35), `com` (34); 27 / 923. Swift — `swift` (77),
`https` (7), `blog` (6); 64 / 136. Django — `framework` (2), `web` (2),
`apps` (1); 10 / 13. Java — `jdk` (2), `openjdk` (2), `development` (1);
4 / 12. Go — `language` (3), `programming` (2), `programming language`
(2); 5 / 6. Python — `language` (1), `programming` (1), `programming
language` (1); 1 / 3.

Thin corpora are visible, not hidden: Python, Go, Java, and Django have
no GitHub Releases, so their terms come from a one-line description and
a few topics only.

## Finding 1 — Flow is concentrating, not spreading

The top two languages (JavaScript + Python) hold 60.3% of 2025 language
flow and the top two frameworks (React + Next.js) hold 66.4% of framework
flow, and both pairs are still growing (Python +70.1%, TypeScript +99.9%
YoY). New-repo creation is concentrating in the incumbents plus one
fast riser (TypeScript), while the long tail (Swift, Kotlin, Rust, and
all frameworks outside React/Next.js) holds single-digit shares. Chart:
`01_trend_new_repos.png`.

## Finding 2 — Growth and momentum disagree on who is "winning"

Flow rank and momentum rank diverge in ways the single numbers hide:
JavaScript is #1 on 2025 flow but #3 on momentum; Flask is #4 on
framework flow but #3 on momentum (its +44.7% growth outweighs its small
scale); Django is #5 on flow but #7 on momentum (negative growth and no
releases in a year). The momentum score's growth weight (0.40) rewards
risers, its scale weight (0.25) rewards incumbents — read the two
together, never either alone. Chart: `02_momentum_ranking.png`.

## Finding 3 — The clusters are weak, and the release notes say so too

The silhouette score is 0.2387 — below the 0.25 "weakly separated"
threshold — so the three clusters (high-volume incumbents / fast risers /
steady niche) are loose groupings, and the "fast risers" cluster even
contains two decliners (Django −6.4%, Angular −5.3%). The NLP side
agrees the ecosystems are not cleanly separable by what they announce:
the pooled top terms are dominated by URL fragments and project names,
not by distinct technical themes. Chart: `03_cluster_scatter.png`,
`04_nlp_top_terms.png`.

## Recommendation

Before choosing a stack on the strength of these indicators, check what
they cannot prove: (1) confirm real-world usage with a second source
that is not GitHub creation flow (package downloads, job postings, or
survey data) — creation flow is dominated by forks, mirrors, and
student/homework repos; (2) for Vue specifically, read `vuejs/core`
(the Vue 3 repo) instead of the legacy `vuejs/vue` flagship used here,
and treat the 4,321 topic count as a lower bound; (3) treat the momentum
score as a shortlist, not a verdict — its weights are this dashboard's
choice, and the clusters are weakly separated.

## Vue lower-bound flag

Vue's 2025 topic count (4,321; 2.8% of the framework cohort) is a lower
bound — many Vue repos tag `vuejs`, `vue3`, or no topic at all. Its
flagship here, `vuejs/vue`, is the legacy Vue 2 repo (last pushed
2024-10-10, 782 days before the reference date; recency band "stale"),
which is why Vue's momentum score is the lowest (10.8). Read Vue's trend
with its flagship alongside it, and with `vuejs/core` for Vue 3.

## Flagships unresolved at fetch time

None. All 17 flagships returned HTTP 200 with matching `full_name`.

## Limitations (short form — full text in the README)

1. Search caps pagination at 1,000; `total_count` is an estimate — counts
   are a black-box total, never a sampled list.
2. Unauthenticated rate limits (60 core/hr, 10 search/min) and a shared
   egress IP — the committed CSVs are the frozen record.
3. Language is GitHub's Linguist heuristic — primary-language counts,
   not uses-language counts.
4. Framework identity via self-reported topics is inconsistent —
   framework counts are lower bounds with uneven coverage (Vue) and are
   **not comparable in level to language counts**.
5. Survivorship bias — deleted repos are invisible, so historical windows
   undercount and YoY growth rates are **upper bounds on true creation
   growth**.
6. Stars are a popularity proxy, not adoption.
7. 2023–2025 windows describe recent creation *flow*, not the installed
   base — charts are labelled "new repos created per year", never "total
   repos" or "market share".
8. Per-item top-10-repo medians are out of scope — flagship health is a
   single-repo view per item.
9. The NLP corpus is release notes, not code or discussion — top terms
   describe what maintainers *announce*, and corpus sizes are shown
   beside the terms.
