# 60-Day Data Analytics + AI Portfolio

[![CI](https://github.com/vinodvicki/60-day-data-ai-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/vinodvicki/60-day-data-ai-portfolio/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/vinodvicki/60-day-data-ai-portfolio/blob/main/LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)

**60 days. 60 projects. 20 industries.** One publishable, end-to-end
real-world data + AI project per day, built to the roadmap source document
held locally (`60_Day_Data_Analytics_AI_GitHub_Project_Roadmap_0_4qxt.pdf`,
**not committed to this repo**).

Each day: define one decision-maker, one practical problem and 2–3 questions →
obtain public or synthetic data (with source, date range and terms noted) →
prepare and validate → analyse with metrics and charts (baseline before ML/AI)
→ deliver a notebook, dashboard or small working demo → explain with 3–5
findings, business implications, limitations and next actions → publish clean
code, README, requirements, charts and example results.

> A one-day project means a functional first release, not a production system.
> Never commit private, confidential or identifiable data — or credentials.

## Progress

| Day | Project | Sector | Status |
|---|---|---|---|
| [01](day-01-crypto-market-intelligence/) | Crypto Market Intelligence Dashboard — BTC vs ETH vs SOL over 366 daily observations (2025-11-05 → 2026-11-05) | Crypto | ✅ Done (2026-11-05) |
| [02](day-02-crypto-risk-volatility-analyzer/) | Crypto Risk & Volatility Analyzer — BTC vs ETH vs SOL over 366 daily observations (2025-11-06 → 2026-11-06) | Crypto | ✅ Done (2026-11-06) |
| [03](day-03-crypto-market-anomaly-detector/) | Crypto Market Anomaly Detector — 54 flagged days (baseline rules + Isolation Forest) over 366 daily observations (2025-11-07 → 2026-11-07) | Crypto | ✅ Done (2026-11-07) |
| [04](day-04-youtube-video-performance-analyzer/) | YouTube Video Performance Analyzer — 244 videos, 143 channels, median 611 views/day, 2.20% engagement | Social media | ✅ Done (2026-11-08) |
| [05](day-05-social-media-sentiment-analyzer/) | Social Media Sentiment Analyzer — 1,462 comments on 12 videos, 40.6% positive (rule-based model), validation accuracy 0.617 | Social media | ✅ Done (2026-11-09) |
| [06](day-06-viral-content-trend-explorer/) | Viral Content Trend Explorer — 472 videos, 406 channels, AI & ML and SQL accelerating, Python fading | Social media | ✅ Done (2026-11-10) |
| [07](day-07-disease-prevalence-dashboard/) | Disease Prevalence Dashboard — 6 chronic conditions, 2,956 counties (2023), national diabetes 12.05%, West Virginia highest at 15.88% | Healthcare | ✅ Done (2026-11-11) |
| [08](day-08-hospital-readmission-risk-model/) | Hospital Readmission Risk Model — 101,766 encounters, logistic ROC-AUC 0.6612, HistGB 0.6761, both calibrated (Brier 0.0971 / 0.0956 vs 0.1006 baseline) | Healthcare | ✅ Done (2026-11-12) |
| [09](day-09-healthcare-resource-demand-forecast/) | Healthcare Resource Demand Forecast — 8-week Holt-Winters forecast 3.03% → 13.87%, mean RMSE 0.4693 vs seasonal naïve 0.8244, 161 weeks NSSP + bed utilisation 72.5% | Healthcare | ✅ Done (2026-11-13) |
| [10](day-10-retail-sales-intelligence-dashboard/) | Retail Sales Intelligence Dashboard — UCI Online Retail, 527,795 cleaned lines, £10.28m revenue; Nov 2011 peak £1.46m (2.86× Feb), top 222 customers 47.94% of revenue, Holt-Winters 8-week forecast £3.06m (mean RMSE £55,505 vs naïve £62,801) | Retail | ✅ Done (2026-11-14) |
| [11](day-11-inventory-demand-forecast/) | Inventory Demand Forecast — UCI Online Retail, 527,795 cleaned lines, 5,241,272 units over 52 full weeks; top-20 SKU 4-week forecast 69,194 units, aggregate 627,508, reorder total 97,314; moving average wins overall (WAPE 44.16% vs naïve 44.33%), aggregate naïve 8.25% | Retail | ✅ Done (2026-11-15) |
| [12](day-12-customer-segmentation-engine/) | Customer Segmentation Engine — UCI Online Retail, 527,795 cleaned lines, 4,334 customers; RFM + KMeans (k = 2, silhouette 0.4330): Champions 1,661 drive 84.9% of attributed revenue (£7,436,335.44), Hibernating 2,673 hold 15.1%; SBC↔KMeans agreement 51.5%, pytest 28/28 | Retail | ✅ Done (2026-11-16) |
| [13](day-13-election-campaign-finance-tracker/) | Election Campaign Finance Tracker — FEC 2024 cycle, 4,376 candidates with totals, $6,503.1M candidate receipts; Harris & Biden $1,175.2M each, ActBlue $3,821.2M, PA $2,525.2M (HQ effect), pytest 32/32 | Politics, Elections & Public Policy | ✅ Done (2026-11-19) |
| [14](day-14-voter-turnout-analytics/) | Voter Turnout Analytics — 2024 national VEP turnout 64.30% (156.8M ballots ÷ 243.8M VEP), −1.69 pp vs 2020; Wisconsin 76.66% highest, Hawaii 50.26% lowest; felon-share r = −0.40, pytest 31/31 | Politics, Elections & Public Policy | ✅ Done (2026-11-21) |
| [15](day-15-political-news-coverage-analyzer/) | Political News Coverage Analyzer — 75 RSS articles (NYT 10, Fox News 24, NPR 10, BBC News 31; WSJ and CNN n=0), Other 42.7% of the corpus; mean language sentiment −0.240 to +0.048, no outlet difference beyond chance (Kruskal-Wallis p=0.553), sample-review agreement 55.0%, pytest 38/38 | Politics, Elections & Public Policy | ✅ Done (2026-11-22) |
| [16](day-16-crop-yield-prediction/) | Crop Yield Prediction — USA maize yield 2000–2025 (26 years), Ridge best model held-out RMSE 0.540 t/ha; naive "last year's yield" wins at 0.287 t/ha; heat days strongest weather driver, pytest 21/21 | Agriculture & Farming | ✅ Done (2026-11-23) |
| [17](day-17-drought-impact-analyzer/) | Drought Impact Analyzer — growing-season DSCI vs detrended maize yield r = −0.61, p = 0.0009 (n = 26 years); 2012 worst drought year (DSCI 200.4, yield 2.24 t/ha below trend); Davis County, IA hardest-hit county, pytest 34/34 | Agriculture & Farming | ✅ Done (2026-11-24) |
| [18](day-18-agricultural-commodity-price-analyzer/) | Agricultural Commodity Price Analyzer — IMF benchmark prices via FRED, 417 months (1992–2026): maize peaks May (index 1.037), wheat −69.65% worst drawdown, 76 shock months; annual weather/drought join finds no significant association (all p > 0.46); Holt-Winters maize forecast RMSE $23.38/t vs naïve $41.74/t, pytest 31/31 | Agriculture & Farming | ✅ Done (2026-11-25) |
| [19](day-19-credit-card-fraud-detection/) | Credit Card Fraud Detection — 284,807 transactions, 492 frauds (0.17%); random forest PR-AUC 0.824 vs logistic regression 0.700; cost-optimal threshold 0.10 at $785.58 per 10,000 transactions, pytest 33/33 | Banking, Finance & Economics | ✅ Done (2026-11-26) |
| [20](day-20-inflation-cost-of-living-dashboard/) | Inflation & Cost of Living Dashboard — BLS CPI via FRED, Mar 2006 – Oct 2026 (248 months): prices +69.0% since Mar 2006, $100 basket now $168.99; housing +80.0%, food +79.4%, medical +79.1% vs apparel +15.0%; real hourly pay +12.2%, pytest 41/41 | Banking, Finance & Economics | ✅ Done (2026-11-27) |
| [21](day-21-company-financial-health-analyzer/) | Company Financial Health Analyzer — SEC EDGAR 10-K filings, FY2019 to the latest filed year (46 company-years): NVIDIA revenue 18.4x since FY2019 (USD 11.7B → USD 215.9B, 51.6% CAGR); net margins NVIDIA 55.6%, Microsoft 40.3%, Walmart 3.1%; Altman Z′ Safe for NVIDIA (5.26) and Walmart (3.28), Grey zone for Apple (2.59), Microsoft (2.06), Amazon (1.87); J&J not classifiable (no operating-income tag), pytest 35/35 | Banking, Finance & Economics | ✅ Done (2026-11-28) |
| [22](day-22-github-open-source-trends-analyzer/) | GitHub Open-Source Trends Analyzer — GitHub REST API, fetched 2026-11-29, 10 flagship repos (100 calls, all HTTP 200): momentum rust-lang/rust 95.3, nodejs/node 95.1, vercel/next.js 94.4; react most stars (252,931) but 9th on momentum (73.0), tensorflow last (61.2) with 1 release in 12 months; total stars 1,438,725, 258 releases in 12 months, pytest 25/25 | Technology & Software | ✅ Done (2026-11-29) |
| [23](day-23-ai-powered-bug-report-classifier/) | AI-Powered Bug Report Classifier — GitHub REST API, fetched 2026-11-30, 9 flagship repos (45 calls, all HTTP 200): 680 labeled issues kept, bug (323) vs feature (46) after the ≥25-example rule; accuracy 0.919, macro-F1 0.790, bug F1 0.955 / feature F1 0.625; calibration gap 0.228, pytest 24/24 | Technology & Software | ✅ Done (2026-11-30) |
| [24](day-24-software-adoption-trend-dashboard/) | Software Adoption Trend Dashboard — GitHub REST API, fetched 2026-12-01, 17 items (9 languages + 8 frameworks; 34 core + 51 search calls, all HTTP 200): TypeScript +99.9% YoY (CAGR +65.8%), momentum 78.4; Flask +44.7%; React momentum 74.4; k-means k=3 silhouette 0.2387 (weakly separated), pytest 65/65 | Technology & Software | ✅ Done (2026-12-01) |
| [25](day-25-student-performance-analytics/) | Student Performance Analytics — UCI Student Performance dataset (Cortez & Silva, 2008), 1,044 subject-records from 662 students (366 distinct in both files, 382 merged rows), two Portuguese secondary schools, 2005–2006: pass 77.97% (Mathematics 67.09%, Portuguese 84.59%); G2–G3 r = +0.91, absences–G3 r = −0.05 (p = 0.14, not significant); past failures strongest behavioural signal (0 failures 12.06 vs 3 failures 6.80); at-risk rule flags 258 (24.71%); logistic regression + decision tree early-warning AUC 0.972 / 0.970, pytest 51/51 | Education | ✅ Done (2026-12-02) |
| [26](day-26-student-dropout-risk-explorer/) | Student Dropout Risk Explorer — UCI dropout dataset, 4,424 students, 32.12% dropout; LR full AUC 0.929, dropout F1 0.821; high-risk band 1,221 students (27.60%) with 88.12% observed dropout; tuition parity gap 0.721 | Education | ✅ Done (2026-12-03) |
| [27](day-27-education-inequality-dashboard/) | Education Inequality Dashboard — Urban Institute Education Data Portal (NCES CCD finance / enrolment / EDFacts grad-rates + Census SAIPE), 6 states × 2015–2019, 10,659 district-years: funding–graduation demeaned r = −0.109, OLS funding coef −0.144 pp per $1,000 (95% CI −0.238 to −0.051, p = 0.0025, R² = 0.41); Q5–Q1 gap −4.6 pp; LR full AUC 0.706 vs funding-only 0.529, pytest 50/50 | Education | ✅ Done (2026-12-04) |
| [28](day-28-taxi-demand-hotspot-prediction/) | Taxi Demand Hotspot Prediction — NYC TLC yellow taxi, September 2026, 3,870,742 pickups, 100,653 non-zero zone-hours: top zone Upper East Side South (237) 172,832 pickups; top-10 share 33.1%, Manhattan 87.4%; busiest zone-hour East Village (79) Sep 13 01:00, 794 pickups; hotspots 1,410 of 189,360 (0.74%); forecast test week Sep 24–30: hour-of-week profile MAE 493.66 vs seasonal naive 557.39, flat-mean 2,455.25; pytest 50/50 | Transport & Logistics | ✅ Done (2026-12-05) |
| [29](day-29-road-accident-risk-dashboard/) | Road Accident Risk Dashboard — NYC Open Data, NYPD Motor Vehicle Collisions – Crashes, 2025-12-03 → 2026-12-02: 84,509 crashes, 50,388 injured, 223 killed; 905 grid cells, 46 hotspots; top cell W 42 ST 514 crashes, 267 injured, 0 killed; peak hour 16:00 (5,243), peak day Friday (13,036); top factor Driver Inattention/Distraction 11.31%, pytest 49/49 | Transport & Logistics | ✅ Done (2026-12-06) |
| [30](day-30-public-transportation-delay-analyzer/) | Public Transportation Delay Analyzer — live MBTA V3 API morning snapshot 2026-12-07, 2,593 joined predictions, 2,231 with computable delay: Orange most reliable (98.56% on-time, score 93.8), Red least (2.01% on-time, mean +40.1 min, score 1.0); overall on-time 48.27%, mean delay +16.78 min; worst stop Broadway +42.0 min; pytest 29/29 | Transport & Logistics | ✅ Done (2026-12-07) |
| [31](day-31-air-quality-intelligence-dashboard/) | Air Quality Intelligence Dashboard — EPA AirData daily PM2.5, 2023–2024, 12 California sites, 8,062 observed site-days: Bakersfield dirtiest (13.34 µg/m³), Oakland cleanest (6.27 µg/m³), gap 7.07 µg/m³ / 22.7 AQI points; December worst month both years (2024: 18.74 µg/m³); San Bernardino coverage only 31.74%; pytest 64/64 | Climate & Environment | ✅ Done (2026-12-08) |
| [32](day-32-heatwave-risk-analyzer/) | Heatwave Risk Analyzer — NOAA nClimDiv summer heat 1995–2024 + CDC/ATSDR SVI 2022, 3,098 CONUS counties: Yuma County, AZ highest risk (HRI 0.9420), Imperial, CA hottest summer (106.15 °F); top 20 concentrated in Texas (15); 515 counties (16.6%) high–high; CONUS summers warmed +0.42 °F/decade, pytest 41/41 | Climate & Environment | ✅ Done (2026-12-09) |
| [33](day-33-weather-impact-on-business-sales/) | Weather Impact on Business Sales — NOAA nClimDiv monthly tmax + precipitation (vintage 20261207) vs Census retail sales via FRED: national RSXFS 417 months (1992-02–2026-10) + California MSRS 92 months (2019-01–2026-08): null result on both pairs — national tmax r = 0.08 [−0.01, 0.18], n = 393 ex-pandemic; CA tmax YoY r = 0.01 [−0.23, 0.25], n = 68; pytest 38/38 | Climate & Environment | ✅ Done (2026-12-10) |
| [34](day-34-hotel-revenue-performance-dashboard/) | Hotel Revenue Performance Dashboard — Antonio, de Almeida & Nunes (2019) hotel bookings via TidyTuesday, 119,390 bookings (Resort 40,060 + City 79,330, arrivals 2015-07–2017-08): 255,040 occupied room-nights, ADR 103.05 (currency units as recorded); Resort 119,887 room-nights, ADR 97.60, cancellation 27.8%, City 135,153, ADR 107.92, cancellation 41.7%; occupancy/RevPAR not observed (occupancy-index references Resort 183 / City 224, labelled scenario only); cancelled bookings 154,217 room-nights / 16,727,237.12 at booked rate; seasonal-naive MAPE 11.6% / 18.2%, worse than t−1; pytest 42/42 | Hospitality | ✅ Done (2026-12-11) |
| [35](day-35-hotel-reservation-cancellation-predictor/) | Hotel Reservation Cancellation Predictor — Antonio, de Almeida & Nunes (2019) hotel bookings via TidyTuesday, 119,390 bookings (Resort 40,060 + City 79,330, arrivals 2015-07–2017-08), leakage-free temporal split (train <2017, test Jan–Aug 2017 n=40,687): gradient boosting ROC-AUC 0.846, PR-AUC 0.805, Brier 0.155 vs prevalence baseline 0.387/0.238; logistic 0.832; booking-time sensitivity 0.793; Non Refund deposit 99.4% did-not-stay flagged as recording/process signal, not behaviour; risk tiers 12.4%→92.2% observed; pytest 27/27 | Hospitality | ✅ Done (2026-12-12) |
| [36](day-36-hotel-competitor-rate-intelligence/) | Hotel Competitor Rate Intelligence — Antonio, de Almeida & Nunes (2019) hotel bookings via TidyTuesday, 119,390 bookings (Resort 40,060 + City 79,330, arrivals 2015-07–2017-08): achieved (not published/scraped) realised ADR Resort 97.60 (index 94.7 vs combined two-property market = 100), City 107.92 (104.7), combined 103.05 (currency units as recorded; two properties in different markets, not a comp set, no RevPAR/ARI); seasonality flips the ranking (Resort Aug index 120.5, Jan 72.4; City Nov 123.4, Aug 77.3); channel parity vs Direct TA/TO 79.5/88.6 crude, Corporate Resort 45.3 crude → 67.2 month-standardised (gross rates only); Sep–Dec 2017 ADR scenario by pre-registered backtest winner (seasonal-naive-with-drift, pooled MAPE Resort 6.91%, City 10.57% tie-rule), scenario not promise; pytest 32/32 | Hospitality | ✅ Done (2026-12-13) |
| [37](day-37-housing-affordability-dashboard/) | Housing Affordability Dashboard — Zillow ZHVI/ZORI + U.S. Census Bureau ACS 1-year 2021–2025 + FHFA HPI, 51 states (50 + DC) annual panel (255 rows) + U.S./top-25 metros monthly 2015–2026: 2025 median state price-to-income 4.10 years (Hawaii 7.89 highest, West Virginia 2.80 lowest); median-state rent-to-income 19.89% vs 18.73% in 2021 (Florida 27.70% highest); 2021→2025 median-state ZHVI +16.54% vs income +22.84% and gross rent +34.65% nominal, price-to-income rose in 29/51 states; FHFA−ZHVI growth gap median +6.47 pp (Vermont +18.42, California −2.46); metro price-to-rent 2026-10 U.S. 15.87 (San Francisco 27.29 highest, Chicago 13.96 lowest); screening ratios only, not mortgage affordability; pytest 30/30 | Housing | ✅ Done (2026-12-14) |
| [38](day-38-property-price-estimation-model/) | Property Price Estimation Model — Ames Housing (De Cock 2011, Ames Assessor via JSE; freely available with attribution, no CC claim), 2,925 sales 2006–2010 (all sale conditions minus 5 documented >4,000 sq ft outliers), leakage deny-list, 5-fold OOF: Ridge on log1p(SalePrice) won with MAE $13,044.34, RMSE $19,455.32, MAPE 7.996891%, median APE 5.363232%, bias −$613.14, 93.504274% within ±20%, R² 0.938641 (median baseline $55,737.44, $/sq-ft $38,429.73, RandomForest $15,663.23, HistGradientBoosting-log $13,686.53); error by price band is the headline — winner MAE $12,858.18 (<$100k, n=237) → $28,034.15 (≥$300k, n=236), bias +$8,688 → −$11,156 (regression to the mean); historical Ames sample in nominal period dollars, not a valuation/appraisal; pytest 32/32 | Housing | ✅ Done (2026-12-15) |
| [39](day-39-mortgage-affordability-scenario-calculator/) | Mortgage Affordability Scenario Calculator — Freddie Mac PMMS via FRED (30-yr 7.23%, 15-yr 6.51%, 2026-12-10) x Zillow ZHVI Dec-2025 typical prices + Census ACS 2025 median incomes, 51 states, 20% down, labelled tax 1.10%/insurance 0.35% assumptions: only 17/51 states clear the 28% front-DTI guidepost, median state 32.73%, WV 22.41% to HI 62.76%/CA 59.38% (income needed $216,665 vs $102,159); reference home PITI $2,268.06/mo, DTI 33.29%, 28% ceiling ~3.51x income; stress rate +1pp 7 states clearing, +2pp 1, combined 0; tornado term/down/price/rate/HOA/tax/insurance; rate elasticity 0.705; scenario arithmetic, not lending advice; pytest 41/41 | Housing | ✅ Done (2026-12-16) |
| [40](day-40-electricity-consumption-forecast/) | Electricity Consumption Forecast — SMARD (Bundesnetzagentur) Germany total load, hourly 2024-01-01–2026-12-16 (1,081 days): seasonal ridge (trend + day-of-week + annual Fourier + holidays) wins 26-origin 28-day backtest, WAPE 3.25% daily total / 3.35% daily peak vs naïve 7.84%/7.92%, Holt–Winters 4.39%/4.13%; forecast peak 72.4 GW 2027-01-13 ~11:00 Berlin (80% 69.1–76.3 GW); calendar seasonality only, no weather; pytest 26/26 | Energy | ✅ Done (2026-12-17) |
| [41](day-41-solar-energy-generation-analyzer/) | Solar Energy Generation Analyzer — SMARD measured PV feed-in (filter 4068, excludes self-consumption) vs ERA5/Open-Meteo weather for 5 cities, 2024-01-01–2026-12-17 (1,082 Berlin days): radiation r = 0.970, cloud −0.636, temperature 0.770; modelled yield at assumed PR 0.80 Munich 2.900 vs Hamburg 2.518 kWh/kWp/day (+15.2%); realised yield 54.75 → 59.63 → 65.92 GWh per kWh/m² (2026 partial); ridge wins chronological holdout, WAPE 9.17% vs OLS 12.78% / seasonal-naïve 29.99%; pytest 36/36 | Energy & Sustainability | ✅ Done (2026-12-18) |
| [42](day-42-ev-charging-infrastructure-gap-analyzer/) | EV Charging Infrastructure Gap Analyzer — AFDC/NLR WA public stations (3,263 stations, 9,223 ports) x WA DOL registered EVs by county (Nov 2026, 296,925 county sum / 305,661 state file) + OFM population + TIGERweb boundaries, 39 counties: median county 49.44 ports per 1,000 EVs vs state aggregate 30.17 (King 27.92, 47.9% of EVs); shortfall to median benchmark 6,231 ports (King 3,062, 90.8% in five counties); priority composite Garfield #1 on paper (small base), Mason #2/first substantive (11.59, zero DCFC); ridge-Fourier wins 35-month holdout WAPE 6.88%, forecasts 596,023 EVs Nov 2028 (scenario, aggressive extrapolation), +8,762 ports to hold state ratio; coverage is not demand met; pytest 36/36 | Energy & Sustainability | ✅ Done (2026-12-19) |
| [43](day-43-ai-phishing-email-detector/) | AI Phishing Email Detector — Nazario phishing 2023–24 (CC BY 4.0, 718 kept) vs SpamAssassin ham 2002–03 (no licence, copyright with senders, 2,704 kept), era/source confound front and centre, not a production filter: TF-IDF logistic regression wins validation PR-AUC 0.9896 (lexicon baseline test 0.523, prevalence 0.210); threshold 0.470 from validation FPR≤1% rule; test (685) precision 0.959, recall 0.979, FPR 1.11% (TP141 FP6 TN535 FN3), PR-AUC 0.9977; hard-ham FPR 10.42% vs easy-ham 0.20%; calibration ECE 0.100 (ranking, not probability); only 25.5% of 2003 spam flagged on transfer; pytest 29/29 | Cybersecurity | ✅ Done (2026-12-20) |
| [44](day-44-network-intrusion-detection/) | Network Intrusion Detection — RT-IoT2022 (UCI, CC BY 4.0), 123,117 flows but 85.1% exact duplicates after dropping identifiers/ports (DOS flood 94,659 flows = 57 patterns); 18,262 distinct patterns, stratified split: HistGradientBoosting wins validation PR-AUC 0.99927 (simple baseline 0.74061, prevalence 0.34539); threshold 0.379 from validation FPR≤1%; test precision 0.984, recall 0.995, FPR 0.88% (TP1258 FP21 TN2370 FN6), PR-AUC 0.99962; Wipro bulb FPR 6.82% vs MQTT 0.12%; unseen ARP recall 70.7%; scenario precision 0.534 at 1% prevalence, 0.102 at 0.1%; benchmark ≠ production IDS; pytest 26/26 | Cybersecurity | ✅ Done (2026-12-21) |
| [45](day-45-login-activity-anomaly-detector/) | Login Activity Anomaly Detector — **synthetic only** (seed 42, 400 pseudonymous users, RFC 5737 TEST-NET IPs, fictional regions; no real IdP estimate, circularity caveat): 84,605 events, scored prevalence 2.416%, causal per-user-history features (current `auth_result` excluded), rules R1–R7 vs logistic/IsolationForest/HistGradientBoosting; HistGB wins validation PR-AUC 0.962342 (rules 0.271700); threshold 0.040582 (val-B FPR≤1%, Platt on val-A); test precision 0.667304, recall 0.933155, FPR 0.010404 (TP349 FP174 TN16551 FN25), PR-AUC 0.944028, 305.87 alerts/10k; T3 unusual-hour recall 61/84 vs T1 90/90, T2 69/69, T4 61/61, T5 68/70, episodes 208/231; held-out spraying S1 491/507, shift S2 0.626/0.858, unseen-user S3 0.707/0.921; scenario precision 0.697 @2.5%, 0.311 @0.5%, 0.082 @0.1%, 0.009 @0.01%; pytest 33/33 | Cybersecurity | ✅ Done (2026-12-22) |
| [46](day-46-city-complaint-intelligence-dashboard/) | City Complaint Intelligence Dashboard — NYC Open Data 311 (erm2-nwe9), November 2026 cohort fetched 2026-12-23, 332,631 requests exact + deterministic 5% sample n=16,621 (validation max diff 0.363 pp): NYPD+HPD 71.2% of volume; Illegal Parking 17.2%, HEAT/HOT WATER 13.4% (case variants merged); sample median response 0.29d, p90 8.74d (valid closed only, censoring caveat); backlog 37,295 (11.2%), HPD 53.0% of backlog; Brooklyn 32.0% of counts (counts ≠ rates, no population denominator); pytest 30/30 | Public services | ✅ Done (2026-12-23) |
| [47](day-47-restaurant-food-safety-inspection-analytics/) | Restaurant Food Safety Inspection Analytics — NYC Open Data DOHMH (43nn-pn8j), Jan 2025–Nov 2026, active establishments only, 174,133 citation rows exact + deterministic 10% CAMIS-cluster sample n=2,637 establishments / 5,463 inspections (validation max diff 1.785 pp Queens, cluster-robust SE 1.175 pp, exact 26.30% inside 95% interval [22.22, 26.83]; gate amended to max standardized diff ≲2, observed 1.73): critical 53.8% of applicable citations (exact) vs 79.4% of coded sample inspections with ≥1 Critical (grains kept apart); top code 10F 14.1%, top-10 codes 64.6% of rows; repeat code 68.7% pooled, 54.9%/80.4%/93.4% at 2/3/4+ inspections; poor Cycle Initials re-inspected median 85 days, 27.7% within 60 days, 259 censored; counts ≠ rates, no safety ranking; pytest 38/38 | Public services | ✅ Done (2026-12-24) |
| [48](day-48-emergency-service-coverage-analyzer/) | Emergency Service Coverage Analyzer — NYC Open Data FacDB (ji82-xba5, listed Jul 2026) 219 firehouses + 35 FDNY ambulance stations as separate layers, never pooled (31 excluded rows counted: 25 NYCHHC + 6 legacy), vs DOHMH MODZCTA (pri4-ifjk) 178 areas, 2018 ACS population 8,443,636 on 2010 boundaries; straight-line centroid-to-nearest-listed-station proxy only — not travel distance, response time or safety, no worst-served ranking: population-weighted median proxy fire 0.56 km vs EMS 1.73 km, ≤1.0 km population share 82.6% (6,978,229) vs 19.2% (1,619,308), >2.0 km band 1.3% (107,494, 4 areas) vs 42.6% (3,600,289, 88 areas); assigned-population median per station 31,125 (72/219 firehouses assigned zero areas) vs 176,211, single Staten Island EMS station assigned 474,101; pytest 33/33 | Public services | ✅ Done (2026-12-25) |
| [49](day-49-predictive-machine-maintenance/) | Predictive Machine Maintenance — **synthetic AI4I 2020** (UCI 601, Matzka 2020, CC BY 4.0; simulated milling records, not real machines, no timestamp/machine identity — contemporaneous classification, not forecasting or remaining-useful-life): 10,000 records, failures 339 (3.39%, never-alert accuracy 96.61% catches nothing); three of five failure modes are deterministic published rules, so ML scores largely measure rule recovery — **the rules beat the ML primary at its operating point**: rules strict (HDF/PWF/OSF) test TP 60, FP 0, FN 8, precision 1.000, recall 0.882 of 68 test failures vs random-forest primary test PR-AUC 0.887013 (random baseline 0.034, bootstrap 95% CI [0.806, 0.954]) and at validation-chosen threshold 0.242146 TP 55, FP 3, FN 13, precision 0.948, recall 0.809; alert budget top 5% (100 of 2,000) precision@5% 61/100 = 0.610, recall@5% 61/68 = 0.897 (rules: precision 1.000 with only 60 alerts); engineered features barely help logistic regression (test PR-AUC 0.413 vs 0.409 raw); per-mode primary recall HDF 25/26, PWF 13/15, OSF 18/20, TWF 0/7, RNF 0/0 (unpredictable by construction); Platt calibration did not improve held-out Brier (0.008686 vs 0.008204); documentation discrepancies disclosed, not repaired; pytest 42/42, coverage 83.10% | Manufacturing | ✅ Done (2026-12-26) |
| [50](day-50-supply-chain-delivery-delay-predictor/) | Supply Chain Delivery Delay Predictor — Cargo 2000 airfreight (UCI 382, Metzger 2015, CC BY 4.0; one forwarder, five months, anonymised — "late" = outgoing-leg effective total > planned total, route-map overrun not customer lateness), 3,942 shipments, 28.03% late, booking-time planned features only (all actual durations excluded, leakage-guard tested; DataCo CC BY 4.0 evaluated first, file host HTTP 403, Olist/LaDe rejected on NC licences): hop count is not a risk signal (hops≥2 rule test PR-AUC 0.276 < prevalence 0.280), planned stage mix is — random forest (CV-selected) test PR-AUC 0.564 [0.506, 0.628], ROC-AUC 0.727, DLV planned share top feature; shortest-planned quartile late 41.4% vs longest 22.8%, median late overrun 2,766 min; precision@10% 59/79 = 0.747, @5% 30/39 = 0.769; validation threshold 0.210 (5:1 cost assumption) TP166 FP262 FN55 TN306, precision 0.388 recall 0.751; calibration Brier 0.1685→0.1684 Platt; mitigation ideas as hypotheses to A/B test; pytest 28/28, coverage 86.87% | Supply chain | ✅ Done (2026-12-27) |
| [51](day-51-manufacturing-defect-analysis/) | Manufacturing Defect Analysis — Steel Plates Faults (UCI 198, Buscema, Terzi & Tastle 2010, CC BY 4.0; faults only, no defect-free plates or production denominator, no timestamps — shares among recorded faults, never defect rates), 1,941 recorded faults, 7 types: Other_Faults catch-all largest at 673 (34.67%), Bumps 402, K_Scatch 391, top-3 75.53%, largest named Bumps + K_Scatch 40.86%; fault mix by steel type Cramér's V 0.586 (A300 Bumps 35.91%, K_Scatch 0.13% = 1; A400 K_Scatch 33.51%), steel/thickness confounded (median 70 vs 40); histogram gradient boosting (CV-selected on train) test macro-F1 0.787 [0.728, 0.831] vs majority dummy 0.074, weakest Bumps F1 0.658, dominant confusion Bumps ↔ Other_Faults; raw-14 ablation test 0.808 (derived indexes do not clearly earn their keep); anomaly review queue descriptive only (12/389 flagged, no ground truth); inspection-signature triage, no causal claims, not production QC; pytest 27/27, coverage 86.90% | Manufacturing | ✅ Done (2026-12-28) |
| [52](day-52-e-commerce-product-recommendation-engine/) | E-commerce Product Recommendation Engine — Online Retail II (UCI 502, Chen 2012, DOI 10.24432/C5CG6D, CC BY 4.0; **disjoint 2009–2010 cohort only** — sheet `Year 2009-2010`, `InvoiceDate < 2010-12-01`, zero transaction overlap with Days 10–12; one UK wholesale gift-ware retailer, identified customers only, purchase ≠ preference, offline P@k ≠ online uplift), 385,427 cleaned lines / 4,239 customers / 3,998 items / 18,192 invoices, median basket 16 distinct items; temporal next-basket holdout (train <2010-10-01, first basket Oct–Nov 2010, pre-Christmas seasonality inflates popularity), 1,742 eligible: test P@10 popularity 0.075832 vs item-item CF (β=25, 10 neighbours, validation-locked) 0.152985 (+0.077153, bootstrap 95% CI [0.070149, 0.085077]) vs own-code implicit ALS (f=32, α=5, λ=0.1) 0.162629 (+0.086797 [0.079964, 0.094835]), NDCG@10 0.092850 / 0.175012 / 0.197128; new-item discovery slice (1,622 eligible) item-item leads P@10 0.060296 vs ALS 0.055179 vs popularity 0.029038; catalog coverage@10 0.002607 (popularity) vs 0.225756 / 0.225235; cold customers 701/2,443 (28.69%) get popularity fallback, unseen relevant items 4.10% cap recall; CF vs TF-IDF related-items Jaccard@10 mean 0.209; not a production recommender; pytest 26/26, coverage 83.26% | E-commerce | ✅ Done (2026-12-29) |
| [53](day-53-customer-churn-prediction/) | Customer Churn Prediction — Iranian Churn (UCI 563, 2020, DOI 10.24432/C5JW3Z, CC BY 4.0; **telecom, not e-commerce** — roadmap suggested Online Retail / e-commerce reviews, but Day 52 already used Online Retail II and retail has no churn label, so a constructed inactivity label would import right-censoring and an arbitrary window; one Iranian operator, months 1–9 behaviour, 3-month planning gap, recorded churn by month 12, calendar dates unpublished, label 0 = not churned by month 12, ≥3-month survivors only, 314 duplicate rows grouped in every split/fold, never deduped), 3,150 customers, 495 churners (15.71%); duplicate-grouped holdout (train 2,517/395, test 633/100, tuning/calibration/thresholds OOF-in-train only, test once): HistGradientBoosting headline (learning_rate 0.1, max_leaf_nodes 31, min_samples_leaf 50; OOF PR-AUC 0.945180 vs logistic C=10 0.756417) test PR-AUC **0.971431** vs prevalence baseline 0.157978, complains/non-active rule 0.692733 (difference +0.278698, bootstrap 95% CI [0.186424, 0.374153]), logistic calibrated 0.787634; ROC-AUC 0.994250, Platt-calibrated Brier 0.020984, ECE 0.013651; alert top 10% (k=64) precision 0.984375, recall 0.630000; ablation without `Status` OOF 0.945180 → 0.930363 (no collapse), adding undisclosed-formula `Customer Value` +0.002382; **0.971 is unusually separable — a property of this file's aggregates, not production performance, uplift, or a causal effect**; pytest 30/30, coverage 83.95% | Telecom | ✅ Done (2026-12-30) |
| [54](day-54-ai-product-review-insights/) | AI Product Review Insights — Women's E-Commerce Clothing Reviews (Kaggle `nicapotato` v1, 2018, CC0: Public Domain as granted by the uploader over anonymised data from an unnamed retailer, "Anonymous but real source"; **roadmap deviation** — the roadmap suggested UCI Online Retail / public reviews, but Online Retail has invoice lines only, no review text or ratings, so this day uses public reviews and recommends nothing and predicts no churn; downloaded 2026-12-31 via the AWS S3 mirror, raw 8,483,448 B SHA-256 `bd93cc51…e36ee0` pinned and gitignored by exact path, mirror byte-identity to Kaggle v1 unverified beyond row/schema assertions), 23,486 reviews, text corpus 22,641 (845 empty-text excluded from text analysis only; 4–5★ is 77.06% of the corpus, 82.24% of all rows recommended — positivity skew): original lexicon (101 positive / 102 negative, authored before validation, never tuned, Review Text only, no `recommend*`) vs rating bands (n=19,818, 3★ mixed separate) accuracy **0.858412, below the always-positive majority baseline 0.880412**, coverage 0.926834, covered accuracy 0.926176, macro-F1 0.680071, balanced accuracy 0.614761, negative precision 0.765351 / recall 0.294515 (48.2% of 1–2★ reviews read lexicon-positive); vs Recommended IND (n=22,641) accuracy 0.800627 vs always-recommend 0.818868, macro-F1 0.636265; TF-IDF (1–2 grams, 4,000 features) + joint KMeans k=10 locked a priori (seed 42), silhouette **0.010263** (4,000-review subsample; k12 diagnostic 0.010638) — themes overlap and are descriptive constructs, not discovered truths: largest T1 "Tops: fabric and look, mixed-to-negative" n=5,879, mean 3.808811, 17.09% 1–2★, vs T10 "Compliments received" n=731, mean 4.808482, 98.22% recommended; worst priority cell (n≥100) T1×Dresses n=652, 21.78% 1–2★, mean 3.622699, strength T10×Dresses n=255, 99.22% recommended, mean 4.847059; one anonymised retailer, one undated snapshot, self-selected reviewers — themes describe these reviews only, not the market or current products, nothing causal, no returns/sales/churn estimate, not production; pytest 33/33, coverage 82.77% | E-commerce | ✅ Done (2026-12-31) |
| [55](day-55-data-analyst-job-market-intelligence/) | Data Analyst Job Market Intelligence — Jobicy public Jobs API snapshot retrieved 2027-01-01 ("Data Science & Analytics", remote only, holiday week 2026-12-25–2027-01-01; terms permit storing/redistributing/AI skill extraction with Jobicy credit + per-listing links; raw 670,245 B SHA-256 pinned and gitignored by exact path, committed minimal extract + aggregates only, no description text): funnel 72 at every stage (S0=S1=S2=S3), but analyst titles are thin — Analyst family n=11 (Data Analyst 4 + BI Analyst 0 + Other Analyst 7) vs Data Scientist 10, so the headline is family-vs-DS, never a DA-only percentage (DA n=4 counts + Wilson intervals only); universe SQL 50/72, Python 49/72, family Dashboards & reporting/SQL 9/11 each and Python only 3/11, DS Python/SQL 10/10 and Machine learning 7/10 — exactly 3 differences clear both-n≥10 + non-overlapping Wilson intervals (Dashboards family-higher; Python, ML DS-higher), everything else indistinguishable at this n; eligible in USA 36/72 (multi-label eligibility, not employer location), Senior+Director 51/72, entry-level 2/72; salary disclosed 38/72, complete USD-yearly subset n=26 median midpoint $166,185, Q1 $126,250, Q3 $224,488 (disclosed-only, no conversion/annualising, role salary suppressed); gap briefing vs a labelled illustrative profile (not a CV): Data quality and Experimentation 4/11 top, ML/R/Snowflake/AWS/Spark 0/11 in family; frozen 30-skill lexicon, mention ≠ requirement, R 4/72 includes 3 documented "with R&D" false positives (family 0/11 unaffected, pattern not retuned); pytest 28/28, coverage 81.11% | Jobs | ✅ Done (2027-01-01) |
| 56–60 | See the roadmap catalog | — | Planned |

## Live demos

Dashboards are hosted on Streamlit Community Cloud (free tier), one app
per day, deployed straight from this repo — see
[docs/live-demos.md](docs/live-demos.md) for the deploy steps and the
per-day entrypoints. Apps are not yet deployed; the table in
docs/live-demos.md records each live URL as it goes up.

Day 1 headline findings (live CoinGecko data (Powered by CoinGecko), 366 daily observations, 2025-11-05 → 2026-11-05):
BTC −20.7%, ETH −26.2%, SOL −38.5% total return; max drawdowns −44.7% /
−56.2% / −62.9%; BTC–ETH daily-return correlation 0.906. Full detail in
[Day 1](day-01-crypto-market-intelligence/) →
[`outputs/insights_summary.md`](day-01-crypto-market-intelligence/outputs/insights_summary.md).

Day 2 headline findings (live CoinGecko data (Powered by CoinGecko), 366 daily observations, 2025-11-06 → 2026-11-06):
BTC −26.8%, ETH −34.7%, SOL −45.1% total return; max drawdowns −44.7% /
−56.2% / −62.9%, none recovered by 2026-11-06; BTC–ETH daily-return
correlation 0.908; Sharpe −0.49 / −0.41 / −0.65; one-day VaR 95% −3.4% /
−4.7% / −5.3%. Full detail in
[Day 2](day-02-crypto-risk-volatility-analyzer/) →
[`outputs/insights_summary.md`](day-02-crypto-risk-volatility-analyzer/outputs/insights_summary.md).

Day 3 headline findings (live CoinGecko data (Powered by CoinGecko), 366 daily observations, 2025-11-07 → 2026-11-07):
54 unusual days flagged out of 1,005 flaggable days (37 by the z-score
rules, 39 by the Isolation Forest, 22 by both; Jaccard 0.41); 10 High /
23 Medium / 21 Low severity; most extreme day 2026-08-20 (ETH +17.5%,
return z = 10.8, volume 3.8× its 30-day average); on 30 planted anomalies
the two methods together found 30 of 30 (recall 1.00, precision 0.974).
Full detail in
[Day 3](day-03-crypto-market-anomaly-detector/) →
[`outputs/insights_summary.md`](day-03-crypto-market-anomaly-detector/outputs/insights_summary.md).

Day 4 headline findings (live YouTube Data API v3 data, 244 videos from 143 channels, fetched 2026-11-08):
median 611 views/day, median engagement 2.20%; best topic AI & ML 914 views/day (n=68, solid groups n≥10); best length Long 15–30 min 851 views/day (n=41); top quartile 3,124 vs 380 views/day, engagement 2.01% vs 2.32% (reach ≠ engagement); best weekday Wednesday 878 views/day (n=34). Full detail in
[Day 4](day-04-youtube-video-performance-analyzer/) →
[`outputs/insights_summary.md`](day-04-youtube-video-performance-analyzer/outputs/insights_summary.md).

Day 5 headline findings (live YouTube Data API v3 data, 1,462 top-level
comments on 12 videos, fetched 2026-11-09, 16 quota units):
40.6% positive, 52.6% neutral, 6.8% negative as classified by our own
rule-based lexicon model — but 55.3% of comments matched no lexicon word
and are neutral by default; AI & ML the most negative topic (13.3%
negative, n=294); 59.0% of comments matched no theme; human validation
(n=120) accuracy 0.617, macro-F1 0.613. Full detail in
[Day 5](day-05-social-media-sentiment-analyzer/) →
[`outputs/insights_summary.md`](day-05-social-media-sentiment-analyzer/outputs/insights_summary.md).

Day 6 headline findings (live YouTube Data API v3 data, 472 recently
published data/AI videos in two 30-day cohorts, 236 per window, fetched
2026-11-10, 1,019 quota units): AI & Machine Learning accelerating
(+6.36 pp, +24.2%, 77 vs 62 videos) and SQL accelerating (+3.81 pp,
+20.9%, 52 vs 43); Python fading (−8.05 pp, −21.6%, 69 vs 88); Career /
BI & Visualisation / General Data Analytics insufficient data; velocity,
backtest and sentiment snapshot all empty by consequence — no recent
video aged ≥ 7 days (all 10 query-windows truncated at 50, recent window
effectively Nov 8–9 vs Oct 8–10); median engagement 1.49%. Full detail in
[Day 6](day-06-viral-content-trend-explorer/) →
[`outputs/insights_summary.md`](day-06-viral-content-trend-explorer/outputs/insights_summary.md).

Day 7 headline findings (live CDC PLACES county data, 6 chronic conditions, 2,956 counties in 2023 and 3,144 in 2022, fetched 2026-11-11):
national diabetes 12.05% (2023) vs 11.97% (2022); West Virginia the highest state for diabetes (15.88%), COPD (10.63%), heart disease (8.73%) and obesity (40.63%); diabetes spans 4.9% (Madison County, ID) to 27.1% (Greene County, AL); heart disease fell on the median matched county (−0.50 pp, 86.3% of counties down) while diabetes rose (+0.10 pp); Kentucky and Pennsylvania have no 2023 rows in the source release and Loving County, TX is suppressed, so national 2022→2023 moves are partly compositional. Full detail in
[Day 7](day-07-disease-prevalence-dashboard/) →
[`outputs/insights_summary.md`](day-07-disease-prevalence-dashboard/outputs/insights_summary.md).

Day 8 headline findings (live UCI Diabetes 130-US Hospitals 1999–2008 data, 101,766 encounters, fetched 2026-11-12):
101,766 raw encounters, 11,357 readmitted within 30 days (11.16%); 1,652
expired/hospice exclusions leave 100,114 modelled, split patient-grouped
train 80,090 / test 20,024 with 0 patient overlap. Logistic regression
ROC-AUC 0.6612, PR-AUC 0.2071, Brier 0.0971, calibration slope 0.913 /
intercept −0.161; HistGradientBoosting ROC-AUC 0.6761, PR-AUC 0.2293, Brier
0.0956, slope 1.070 / intercept +0.143 — both beat the prevalence-only
baseline (ROC-AUC 0.5, PR-AUC 0.1116, Brier 0.1006 at test prevalence
0.1135), but at threshold 0.5 both models barely flag anyone (sensitivity
0.0128 / 0.0088), so they rank patients modestly and their probabilities
are roughly calibrated, not decision-ready. Discrimination is weakest for
the oldest patients (age [90-100) ROC-AUC 0.5079 logistic / 0.5611 HistGB)
and strongest at [20-30) (0.7531 / 0.7991); strongest odds ratios:
swing-bed admission 5.32, Hematology specialty 3.38, psychiatric hospital
3.00. Full detail in
[Day 8](day-08-hospital-readmission-risk-model/) →
[`outputs/insights_summary.md`](day-08-hospital-readmission-risk-model/outputs/insights_summary.md).

Day 9 headline findings (live CDC NSSP ED-visit data, 25,116 rows, 161 weeks, fetched 2026-11-13; HHS bed capacity 81,713 rows, 2020-01-01 → 2024-04-27):
Holt-Winters 8-week forecast of national Combined respiratory ED share rises 3.03% → 13.87% (weeks ending 2026-11-07 → 2026-12-26; bands Moderate, Moderate, High, High, Surge, Surge, Surge, Surge), final-week 80% interval 12.76–14.91% and 95% interval 12.08–15.38%; latest observed week 2.3% (2026-10-31), observed max 10.4% (2023-12-30) — the final two forecast weeks exceed the observed max and are read as a severe-season scenario. Backtest (3 rolling origins): Holt-Winters mean RMSE 0.4693 vs seasonal naïve 0.8244, 80%-interval coverage 75.0% vs 91.67% against the ≈80% target. Historically Low 89 / Moderate 35 / High 19 / Surge 18 of 161 weeks; top states Hawaii 7.0%, Florida 3.4%, Louisiana 2.9%, Washington 2.8%, Texas 2.6%; bed utilisation averaged 72.5% (max 78.9%) and was 74.95% in its final week (2024-04-27). Full detail in
[Day 9](day-09-healthcare-resource-demand-forecast/) →
[`outputs/insights_summary.md`](day-09-healthcare-resource-demand-forecast/outputs/insights_summary.md).

Day 10 headline findings (UCI Online Retail, Chen 2015, dataset 352, CC BY 4.0; 541,909 rows fetched 2026-11-14, 527,795 cleaned lines, Dec 2010 – Dec 2011):
Total revenue £10,283,243.98 across 19,776 orders (AOV £519.99; 4,334 identified customers; repeat rate 65.27%). November 2011 is the peak month at £1,457,745.53 — 2.86× February 2011 (£508,952.87) — and September–November together are 34.96% of annual revenue. The UK is 85.18% of revenue; non-UK orders average £814.03 per order against £489.24 in the UK. RFM + KMeans (k = 4, silhouette 0.616): the top 222 customers (5.12%) drive 47.94% (£4,200,055.35) of identified revenue, while 1,066 lapsed customers (24.60%) last bought 247.5 days ago on average. Holt-Winters (additive trend, no seasonality) 8-week forecast totals £3,061,051.48 (2011-12-05 → 2012-01-23) and beats the naïve baseline in the backtest (mean RMSE £55,504.52 vs £62,800.78). Full detail in
[Day 10](day-10-retail-sales-intelligence-dashboard/) →
[`outputs/insights_summary.md`](day-10-retail-sales-intelligence-dashboard/outputs/insights_summary.md).

Day 11 headline findings (UCI Online Retail, Chen 2015, dataset 352, CC BY 4.0; 541,909 rows fetched 2026-11-15, 527,795 cleaned lines, Dec 2010 – Dec 2011):
5,241,272 units over 52 full weeks; the top 20 SKUs by revenue are forecast to sell 69,194 units over the 4 weeks starting 2011-12-05 (aggregate 627,508, naïve repeating week 52's 156,877 units), with a total order-up-to of 97,314 units (69,194 forecast + 28,120 safety stock) at 95%/90% service levels, assuming zero on-hand and a 1-week lead time. On the Christmas-ramp holdout the 4-week moving average is best overall (WAPE 44.16% vs naïve 44.33%, Holt 45.52%, gradient boosting 65.51%, Croston-SBA 80.30%); per cluster, moving average wins smooth (34.03%) and erratic (47.26%), Holt wins intermittent (52.35%) and naïve wins lumpy (29.74%), while naïve wins the aggregate at 8.25%. Demand is mostly lumpy: of 3,897 SKUs with any demand, 1,932 (49.6%) are lumpy and only 137 (3.5%) smooth; the two lumpy SKUs hold 38,073 units of the reorder total and are flagged review-manually. Full detail in
[Day 11](day-11-inventory-demand-forecast/) →
[`outputs/insights_summary.md`](day-11-inventory-demand-forecast/outputs/insights_summary.md).

Day 12 headline findings (UCI Online Retail, Chen 2015, dataset 352, CC BY 4.0; 541,909 rows fetched 2026-11-16, 527,795 cleaned lines, Dec 2010 – Dec 2011):
RFM + KMeans with k re-derived (k = 2, silhouette 0.4330; k = 3: 0.3374, k = 4: 0.3339) — KMeans decides segment assignment, RFM scores only name and explain: Champions 1,661 customers (38.3%) drive 84.9% (£7,436,335.44) of attributed revenue, while Hibernating 2,673 (61.7%) hold 15.1% (£1,324,731.21); £1,522,177.33 (14.80%) of cleaned revenue has no CustomerID and is unattributed. The SBC cross-check agrees with KMeans for only 51.5% of multi-order customers (1,458 of 2,829), and the RFM-score rule would disagree with KMeans for 2,830 of 4,334 customers — the methods genuinely see different groups. One tailored action per segment: VIP retention for Champions (£7,436,335.44 to protect), one low-cost reactivation email for Hibernating (£1,324,731.21 already lapsed). Tests 28/28 pass. Full detail in
[Day 12](day-12-customer-segmentation-engine/) →
[`outputs/insights_summary.md`](day-12-customer-segmentation-engine/outputs/insights_summary.md).

Day 13 headline findings (FEC 2024 cycle bulk data + openFEC API, retrieved 2026-11-19; 5,332 candidates, 4,376 with totals; 10,102 non-candidate committees):
Candidates raised $6,503.1M and spent $6,728.3M; Harris and Biden each report $1,175.2M (18.07%) and share principal committee C00703975, so the total counts their shared ~$1.18B twice, while the median candidate raised $814. Individuals gave $3,734.5M (59.4%) of the $6,286.0M raised by the 2,259 candidates with a published itemized/unitemized split, 32.8% of it small-dollar (≤ $200). Non-candidate committees raised $22,724.6M, led by ActBlue at $3,821.2M (16.8%). PA leads the state table at $2,525.2M (38.8%) — the Biden/Harris HQ effect, not Pennsylvania donors. Read the $1,373.5M cash total with care: $775.8M (56.5%) is one filing (Norris, P40010415) that fails the cash-identity check; excluding it, candidate cash is $597.7M. Tests 32/32 pass, coverage 51.82%. Full detail in
[Day 13](day-13-election-campaign-finance-tracker/) →
[`outputs/insights_summary.md`](day-13-election-campaign-finance-tracker/outputs/insights_summary.md).

Day 14 headline findings (UF Election Lab VEP turnout, 1980–2024, retrieved 2026-11-21; 1,196 long rows, 52 jurisdictions):
2024 national VEP turnout 64.30% (156,766,239 ballots ÷ 243,803,423 VEP), down 1.69 pp from 65.99% in 2020; the 2022 midterm was 46.12%, down 3.93 pp from 50.05% in 2018. Wisconsin leads 2024 at 76.66%, Hawaii trails at 50.26%; 7 states rose vs 2020, 44 fell (median change −1.68 pp). Presidential-year national turnout ranged 55.28% (2000) to 65.99% (2020); midterm years 36.61% (2014) to 50.05% (2018). Demographic associations are descriptive only: noncitizen share vs turnout r = −0.07, p = 0.639 (n = 51, no clear association); ineligible-felon share r = −0.40, p = 0.003 (moves with turnout; association only). Five outlier rows are reported as filed, never dropped. Tests 31/31 pass, coverage 65.20%. Full detail in
[Day 14](day-14-voter-turnout-analytics/) →
[`outputs/insights_summary.md`](day-14-voter-turnout-analytics/outputs/insights_summary.md).

Day 15 headline findings (outlet RSS feeds, 2026-11-08–2026-11-22; 75 articles: NYT 10, Fox News 24, NPR 10, BBC News 31; WSJ and CNN contributed none — their feeds served only items outside the window):
Corpus-wide, the largest topic shares went to Other (42.7%, 32 of 75) and Technology & AI (22.7%, 17 of 75), then Elections & campaigns (9.3%, 7 of 75); the largest single cell is BBC News × Other at 61.3% (19 of 31, Wilson 95% CI 43.8%–76.3%). Mean language sentiment (VADER compound, title + description text only) was NYT −0.046, Fox News −0.127, NPR −0.240 and BBC News +0.048, and every outlet's 95% CI includes 0. The topic distribution does not differ across outlets beyond chance (chi-square χ²=31.94, p=0.234; collapsed p=0.091; permutation p=0.2214), nor does mean sentiment (Kruskal-Wallis H=2.09, p=0.553). The sample review agreed on 55.0% (11 of 20 articles) — the honest measure of the frozen keyword dictionary. Sentiment is language tone only, never factual bias. Tests 38/38 pass, coverage 56.35%. Full detail in
[Day 15](day-15-political-news-coverage-analyzer/) →
[`outputs/insights_summary.md`](day-15-political-news-coverage-analyzer/outputs/insights_summary.md).

Day 16 headline findings (FAO via Our World in Data maize yields + Open-Meteo ERA5 weather, Iowa/Illinois centroids, retrieved 2026-11-23; 26 annual rows, 2000–2025):
USA maize yield rose from 8.59 t/ha (2000) to 11.71 t/ha (2025), with the 2012 drought year lowest at 7.73 t/ha. Ridge regression is the best of three models on the held-out years 2020–2025 (RMSE 0.540 t/ha, 8.61 bu/acre), ahead of Random Forest (0.592) and OLS (0.785) — but no model beats the naive one-step baseline of last year's yield (RMSE 0.287 t/ha); all beat the train-mean baseline (1.479). The year trend dominates (r = +0.83); among weather drivers, heat hurts most (heat days standardised coefficient −0.49; July mean temperature r = −0.39) while July and June rainfall are mildly positive (r ≈ +0.23). Drivers are associations, not causation; the weather is a 2-state Corn Belt proxy for the national yield series. 2024 yield hand-validated at 11.253324 t/ha (179.28 bu/acre), diff 0.0. Tests 21/21 pass, coverage 47.58%. Full detail in
[Day 16](day-16-crop-yield-prediction/) →
[`outputs/insights_summary.md`](day-16-crop-yield-prediction/outputs/insights_summary.md).

Day 17 headline findings (U.S. Drought Monitor REST API, retrieved 2026-11-24; 1,357 weekly DSCI rows per state, 5,226 county-years, 201 counties; yield FAO via Our World in Data + weather Open-Meteo ERA5, 2000–2025):
Growing-season mean DSCI (Iowa + Illinois average) vs detrended maize yield: r = −0.61, p = 0.0009, R² = 0.38 (n = 26) — each extra 100 DSCI points is associated with about 0.76 t/ha (12 bu/acre) less yield; the raw-yield correlation is far weaker (r = −0.30, p = 0.14) because the technology trend (+0.116 t/ha/yr) masks the signal. Rain totals alone do not explain yield: growing-season precipitation anomaly r = +0.27, p = 0.18; July rain alone r = +0.24, p = 0.23. 2012 is the case study: DSCI 200.4, rain −183 mm (−31%), yield 7.73 t/ha, 2.24 t/ha below trend; worst-hit county that year was Massac County, IL (73.9% in D2+ drought). The 15 hardest-hit counties by 26-year mean D2+ share are all in Iowa — Davis County tops the ranking (12.7%; worst year 2023, 67.3%) — and the worst county-year is Woodbury County, IA in 2023 (97.7% in D2+). The AR(1) 2026 DSCI forecast is 50.2 (interval 1.8–98.5), barely beating the naive last-year forecast on the 2025 backtest (error 8.8 vs 9.3). Iowa 2012 growing-season mean DSCI hand-validated at 204.153846, diff 0.0. Tests 34/34 pass, coverage 51.84%. Full detail in
[Day 17](day-17-drought-impact-analyzer/) →
[`outputs/insights_summary.md`](day-17-drought-impact-analyzer/outputs/insights_summary.md).

Day 18 headline findings (IMF Primary Commodity Prices via FRED, retrieved 2026-11-25; 417 monthly observations per commodity, 1992-01 → 2026-09; weather Open-Meteo ERA5 + drought U.S. Drought Monitor, Iowa/Illinois, 2000–2025):
Seasonality is small and pre-harvest: maize peaks in May (index 1.037) and troughs in September (0.968), wheat peaks in May (1.031) and troughs in August (0.983), soybeans peak in June (1.042) and trough in October (0.942) — amplitudes 0.069 / 0.048 / 0.099. The shocks dwarf the seasons: worst drawdowns wheat −69.65% (Mar 2008 → Nov 2016), maize −63.21% (May 1996 → Jul 2000), soybeans −50.99% (Aug 2012 → May 2019); 76 shock months flagged (maize 21, wheat 30, soybeans 25), largest single-month move wheat −26.0% (Oct 2008). Named windows, maize: 2007–08 food-price crisis +73.85%, 2012 US drought +15.49%, 2020 COVID trough −14.67%, 2022 Russia–Ukraine war spike +14.71%. The annual weather/drought join finds no significant association: all 9 correlations |r| ≤ 0.15, all p-values above 0.46; the maize OLS regression on DSCI + precipitation anomaly has R² = 0.016. The 2012 drought shows in the monthly data (maize +22.0% in July 2012) but the 2012 annual mean rose only +2.26% YoY; that year the Corn Belt averaged DSCI 200.4 with rain −183 mm (−31%), and Massac County, IL had 73.9% of its area in severe+ drought. Holt-Winters maize forecast (Oct 2026 → Sep 2027): $239.56/t rising to $252.31/t in May 2027, backtest mean RMSE $23.38/t vs $41.74/t seasonal-naïve. Maize price for 2012-09 hand-validated at $320.705906/t, diff 0.0. Tests 31/31 pass, coverage 33.33%. Full detail in
[Day 18](day-18-agricultural-commodity-price-analyzer/) →
[`outputs/insights_summary.md`](day-18-agricultural-commodity-price-analyzer/outputs/insights_summary.md).

Day 19 headline findings (ULB / Worldline credit-card transactions via the Hugging Face mirror, retrieved 2026-11-26; 284,807 transactions, 492 frauds, 0.1727%):
Random forest wins on PR-AUC (0.824 vs 0.700 for logistic regression) — but logistic regression wins on ROC-AUC (0.968 vs 0.944), so the metric choice decides the ranking. At threshold 0.50 the forest is precise but leaky (precision 0.972, recall 0.703 — 104 of 148 test frauds caught, 3 false alarms, $9,762.19 missed), while logistic regression catches more fraud (recall 0.878, 130 of 148) but flags 1,806 legitimate transactions (precision 0.067). The majority baseline is the accuracy trap: 99.83% accurate, zero fraud caught, $19,311.89 missed — the most expensive option at $2,260.21 per 10,000 transactions. Dropping the forest's threshold to 0.10 is cheapest overall: recall 0.838 (124 of 148), precision 0.765 (38 false alarms), $785.58 per 10,000 transactions; best F1 (0.855) sits at threshold 0.30. Fraud rate hand-validated at 0.1727485631%, diff 0.0. Tests 33/33 pass, coverage 64.50%. Full detail in
[Day 19](day-19-credit-card-fraud-detection/) →
[`outputs/insights_summary.md`](day-19-credit-card-fraud-detection/outputs/insights_summary.md).

Day 20 headline findings (BLS CPI via FRED, retrieved 2026-11-27; 248 months, Mar 2006 – Oct 2026; headline CPI history back to 1947):
Prices are up 69.0% since Mar 2006 (CPI 199.70 → 337.48); the fixed $100 basket from Mar 2006 costs $168.99 in Oct 2026 and the purchasing power of $1 (1982–84 dollars) has fallen to $0.30. Inflation peaked at 8.98% year on year in Jun 2022; the latest readable year-on-year rate is 3.72% (Sep 2026) — the Oct 2026 rate is undefined because BLS published no Oct 2025 CPI (2025 lapse in appropriations). Essentials outran the average: housing +80.0%, food at home +79.4% and medical care +79.1% since Mar 2006, against apparel +15.0% and education +29.9%; energy is the live driver at +20.4% year on year (Sep 2026). Nominal hourly pay rose 89.6% ($20.04 → $38.00) but real pay only 12.2% ($10.04 → $11.26 in 1982–84 dollars), and real pay fell 0.54% year on year in Sep 2026. Energy YoY, real hourly pay and medical-care cumulative change hand-validated, diff 0.0. Tests 41/41 pass, coverage 64.88%. Full detail in
[Day 20](day-20-inflation-cost-of-living-dashboard/) →
[`outputs/insights_summary.md`](day-20-inflation-cost-of-living-dashboard/outputs/insights_summary.md).

Day 21 headline findings (SEC EDGAR 10-K filings, retrieved 2026-11-28; 46 company-years, FY2019 to the latest filed year — FY2026 for Apple, Microsoft, NVIDIA and Walmart, FY2025 for Amazon and J&J):
NVIDIA revenue grew 18.4x since FY2019 (USD 11.7B → USD 215.9B, 51.6% CAGR, +65.5% in FY2026) with the highest margins in the group (gross 71.1%, operating 60.4%, net 55.6%); Microsoft is second on margins (67.9% / 46.8% / 40.3%) and Walmart last (24.2% / 4.2% / 3.1%). Long-term debt to equity is below 0.7x for all six; current ratios cluster just above 1.0x except NVIDIA (3.91x) and Walmart (0.79x). Altman Z′ (book-equity variant) puts NVIDIA (5.26) and Walmart (3.28) in the Safe band and Apple (2.59), Microsoft (2.06) and Amazon (1.87) in the Grey zone; nobody is in the Distress zone and J&J has no Z′ (no operating-income tag). Free cash flow: Apple USD 136.1B, NVIDIA USD 96.7B, Microsoft USD 67.0B — but Amazon only USD 7.7B after USD 131.8B of capital expenditure. Tests 35/35 pass, coverage 75.47%. Full detail in
[Day 21](day-21-company-financial-health-analyzer/) →
[`outputs/insights_summary.md`](day-21-company-financial-health-analyzer/outputs/insights_summary.md).

Day 22 headline findings (GitHub REST API, fetched 2026-11-29, unauthenticated, 10 flagship repos; 50 core + 50 search calls, all HTTP 200):
Maintenance momentum (fixed-weight formula 0.30 push recency + 0.25 release cadence + 0.25 issue responsiveness + 0.20 contributor breadth, always shown with all four sub-scores) concentrates in the runtimes and the Rust toolchain: rust-lang/rust 95.3, nodejs/node 95.1 and vercel/next.js 94.4 top the ranking — all pushed within the last day and all with 12+ stable releases in the last 12 months. Stars and maintenance diverge: react/react has the most stars (252,931) but ranks 9th on momentum (73.0), and tensorflow/tensorflow is second on stars (201,827) but last on momentum (61.2) with 1 stable release in 12 months (v2.21.0, 268 days ago). vscode shipped the most releases (70, one every ~5 days) and opened 8,214 issues in 90 days; nodejs shipped 63 releases and keeps a small open queue (626 open of 21,262 total, 97.1% closure). pytorch is the broadest ecosystem (top-10 share 35.6% of top-100 contributions) and rust has the largest contributor base (9,087), but the top-contributor tables are bot-heavy (tensorflower-gardener 60,620, bors 49,317, k8s-ci-robot 27,325). Median days to close is a thin-sample estimate (n=0–8 closed non-PR issues in the newest 100; react and tensorflow have n=0, so no median). Total stars 1,438,725; 258 stable releases in 12 months; mean lifetime issue closure rate 0.9179. Node's latest "stable" release is the tag v27.0.0-alpha.0.2.0 because GitHub marks it prerelease=false. Tests 25/25 pass, coverage 63.97%. Full detail in
[Day 22](day-22-github-open-source-trends-analyzer/) →
[`outputs/insights_summary.md`](day-22-github-open-source-trends-analyzer/outputs/insights_summary.md).

Day 23 headline findings (GitHub REST API, fetched 2026-11-30, unauthenticated, 9 flagship repos; 45 core calls, all HTTP 200):
680 labeled issues kept from 4,500 fetched; the final class set is bug (323) vs feature (46), decided only by the ≥25-example rule at build time (dropped performance 13, documentation 13, question 6). A TF-IDF + logistic-regression classifier scores accuracy 0.919 and macro-F1 0.790 on the 74-issue test set: bug F1 0.955 (precision 0.940, recall 0.969, n=65) against feature F1 0.625 (precision 0.714, recall 0.556, n=9), confusion 63/2/4/5, and 5-fold CV 0.9458 ± 0.0127 against a majority baseline of 0.468 and a MultinomialNB baseline of 0.656. Confidence is over-stated, not under-stated: the max calibration gap is 0.228, 31.1% of test predictions sit at ≥0.80 confidence, and none falls below 0.50, so the "uncertain — needs human triage" flag never fires on the test set. The rule-based team suggestion (transparently labelled, not a model output) covers 55.3% of issues (204/369) and 0% for react, tensorflow and nodejs. Tests 24/24 pass, coverage 59.02%. Full detail in
[Day 23](day-23-ai-powered-bug-report-classifier/) →
[`outputs/insights_summary.md`](day-23-ai-powered-bug-report-classifier/outputs/insights_summary.md).

Day 24 headline findings (GitHub REST API, fetched 2026-12-01, unauthenticated, 17 items: 9 languages + 8 frameworks; 34 core + 51 search calls, all HTTP 200):
New-repo creation flow in 2025 totals 23,540,867 for languages and 152,211 for frameworks, and it is concentrating: the top two languages (JavaScript 31.1% + Python 29.2%) hold 60.3% of language flow and the top two frameworks (React 43.2% + Next.js 23.2%) hold 66.4% of framework flow. TypeScript is the fastest riser among languages (+99.9% YoY 2024→2025, CAGR +65.8% over 2023→2025) and leads the within-group adoption-momentum ranking at 78.4 (weights 0.40 growth / 0.25 scale / 0.20 release cadence / 0.15 recency); Flask is the fastest framework (+44.7% YoY, CAGR +24.1%) while React leads frameworks on momentum at 74.4. Flow and momentum disagree: JavaScript is #1 on 2025 flow but #3 on momentum, and Django is #5 on flow but #7 on momentum (negative growth, no releases in 12 months). K-means (k=3, random_state=42) gives a silhouette score of 0.2387 — weakly separated — with clusters High-volume incumbents (JavaScript, Python, TypeScript, React), Fast risers (Go, Rust, Next.js, Spring Boot, Flask, Django, Laravel, Angular, Vue) and Steady niche (Java, C#, Kotlin, Swift). Flagship health: React has the most stars (253,006); issues per 1k stars range from 0.1 (Flask) to 460.4 (dotnet/runtime); 15 of 17 flagships are active, Flask is quiet (32 days since push) and Vue is stale (782 days — the legacy Vue 2 repo, its 4,321 topic count a lower bound). Release notes are descriptive only: the pooled top terms are URL fragments (https 7,034; com 6,422) and Python, Java, Go and Django publish no GitHub Releases at all. TypeScript CAGR hand-validated at 0.657502, diff 0.0; Python YoY +70.1% re-checked, diff 0.0 pp. Tests 65/65 pass, coverage 57.50%. Full detail in
[Day 24](day-24-software-adoption-trend-dashboard/) →
[`outputs/insights_summary.md`](day-24-software-adoption-trend-dashboard/outputs/insights_summary.md).

Day 25 headline findings (UCI Machine Learning Repository, Student Performance dataset, Cortez & Silva, 2008; DOI 10.24432/C5TG7T, downloaded 2026-12-02):
1,044 subject-records from 662 students in two Portuguese secondary schools, 2005–2006 — 395 Mathematics + 649 Portuguese, 366 distinct students in both files (382 merged rows; the 13-attribute key is not unique within a file). Pass rate 77.97% overall (814/1,044): Mathematics 67.09% (265/395), Portuguese 84.59% (549/649); mean final grade (G3) 10.42 / 11.91 / 11.34. Past grades dominate: G2 correlates r = +0.91 with G3 (95% CI [0.90, 0.92]), G1 r = +0.81. Absences have essentially no linear relationship (r = −0.05, p = 0.14): students with 1–5 absences average 11.91 against 10.35 for 11–20 absences — any effect is at the extreme. Study time helps up to 5–10 hours a week (12.49) then flattens (12.27 above 10 hours). Past class failures are the strongest behavioural signal: 0 failures average 12.06, 3 failures 6.80 (ANOVA F = 68.43, eta² = 0.165). 53 students (5.1%) scored G3 = 0 — all sat the first period, but 20 also scored 0 in the second period; the fail rate is 22.03% with them, 17.86% without. The at-risk rule (failed, or G2 < 10 with 10+ absences, or 2+ past failures) flags 258 subject-records (24.71%), including 28 who still pass — the early-warning value. Pass/fail classifiers use only pre-final variables: logistic regression (G1+G2) accuracy 0.928, fail-F1 0.835, AUC 0.972; decision tree (max_depth=3) accuracy 0.943, fail-F1 0.864, AUC 0.970; G1-only variants weaker (AUC 0.929 / 0.911). OLS on G3: R² = 0.835 (G2 coef 0.96). Combined pass rate 77.97% hand-validated from the raw files. Tests 51/51 pass, coverage 81.11%. Full detail in
[Day 25](day-25-student-performance-analytics/) →
[`outputs/insights_summary.md`](day-25-student-performance-analytics/outputs/insights_summary.md).

Day 26 headline findings (UCI Machine Learning Repository dataset 697, Predict Students' Dropout and Academic Success, Realinho, Martins, Machado & Baptista, 2021; 4,424 students, downloaded 2026-12-03):
Dropout 1,421 (32.12%), Graduate 2,209 (49.93%), Enrolled 794 (17.95%, censored). Approving zero units in semester 1 → 79.4% dropout (n=718); a zero second-semester grade → 83.6% (n=870); tuition not up to date → 86.6% (n=528, χ²=814.76, Cramér's V=0.429). Logistic regression (full, 33 features) acc 0.893, dropout F1 0.821, AUC 0.929 (tn 572, fp 29, fn 66, tp 218) vs enrolment-only AUC 0.834 — most signal arrives after enrolment. Fairness (LR full, full scope): gender parity 0.199 / opportunity 0.071, age 0.388 / 0.271, tuition 0.721 / 0.322 (largest gap); international (p=0.49) and special needs (p=0.85) show no significant association. Risk bands: low 2,579 (5.74% observed dropout), medium 624 (31.57%), high 1,221 (27.60%, 88.12% observed dropout). Tests 55/55 pass, coverage 80.27%. Full detail in
[Day 26](day-26-student-dropout-risk-explorer/) →
[`outputs/insights_summary.md`](day-26-student-dropout-risk-explorer/outputs/insights_summary.md).

Day 27 headline findings (National Center for Education Statistics Common Core of Data / EDFacts and U.S. Census Bureau SAIPE, via the Urban Institute Education Data Portal, accessed 2026-12-04; 6 states × 2015–2019, 10,659 district-years, 2,364 districts, 28 state-years — TX 2019 and WY 2016 return 0 grad-rate rows in the source):
Within-state-year demeaned Pearson r = −0.109 (pooled −0.17); cohort-weighted OLS funding coefficient −0.144 pp per $1,000 (95% CI −0.238 to −0.051, p = 0.0025, R² = 0.41) — observational, not causal. The best-funded quintile graduates 4.6 pp less than the worst-funded (cohort-weighted; district-mean −3.3 pp, 95% CI −3.8 to −2.8); low-poverty districts graduate 93.5% vs high-poverty 84.3%. Mean within-district equity gaps: econ-disadvantaged +4.3 pp (n = 7,082), race +8.5 pp (n = 4,171). Classifiers (train 2015–2018, test 2019, n = 1,369): logistic regression full AUC 0.706 vs funding-only 0.529; decision tree full 0.726 vs funding-only 0.546 — poverty, enrolment and revenue mix add signal beyond funding alone. Fairness (LR full, test 2019): demographic-parity difference 0.9671, equal-opportunity difference 0.9617 across poverty bands. Tests 50/50 pass, coverage 71.51%. Full detail in
[Day 27](day-27-education-inequality-dashboard/) →
[`outputs/insights_summary.md`](day-27-education-inequality-dashboard/outputs/insights_summary.md).

Day 28 headline findings (NYC Taxi & Limousine Commission TLC Trip Record Data, yellow taxi, September 2026, accessed 2026-12-05; 3,870,742 pickups kept, 100,653 non-zero zone-hours, 259 zones with pickups):
Top zone Upper East Side South (237) 172,832 pickups; the top 10 zones take 33.1% of all trips and Manhattan takes 87.4%; JFK Airport (132) is #3 with 151,618. The single busiest zone-hour is East Village (79), Sun Sep 13 01:00, with 794 pickups. Only 1,410 of 189,360 zone-hours (0.74%) are in hotspot status (z-score ≥ 2.0 and pickups ≥ 50). Forecast backtest on the held-out week Sep 24–30 (n = 168 hours): citywide MAE hour-of-week profile 493.66 vs seasonal naive 557.39 vs flat-mean baseline 2,455.25 — the profile beats seasonal naive in 15 of 21 series. Labor Day (Sep 7, 95,915 trips vs 121,806 on Sep 14) distorts the following Monday's lag-168 forecast. Tests 50/50 pass, coverage 41.54%. Full detail in
[Day 28](day-28-taxi-demand-hotspot-prediction/) →
[`outputs/insights_summary.md`](day-28-taxi-demand-hotspot-prediction/outputs/insights_summary.md).

Day 29 headline findings (NYC Open Data, NYPD Motor Vehicle Collisions – Crashes, Socrata `h9gi-nx95`, accessed 2026-12-06; 12-month window 2025-12-03 → 2026-12-02, 84,509 crashes, 50,388 injured, 223 killed):
Only 46 of 905 populated grid cells (z-score ≥ 2.0 and ≥ 5 crashes) are hotspots. The top cell (40.755, −73.985, W 42 ST) holds 514 crashes, 267 injured, 0 killed, z = 4.96; the top street overall is BELT PARKWAY (Brooklyn), 976 crashes, 877 injured, 4 killed. Crashes peak at 16:00 (5,243) and on Fridays (13,036); worst full month 2026-10 (7,829). Top factor Driver Inattention/Distraction (9,558, 11.31%) with 62.65% "unknown factor" (52,621 `Does Not Apply` + 324 blank `factor_1`); top vehicle Station Wagon/SUV (25,052, 29.64%); Brooklyn takes 26,953 crashes (31.89%). Pedestrians are 102 of the 223 killed. 2,570 crashes (3.04%) have no coordinates and are excluded from the map only. Tests 49/49 pass, coverage 56.31%. Full detail in
[Day 29](day-29-road-accident-risk-dashboard/) →
[`outputs/insights_summary.md`](day-29-road-accident-risk-dashboard/outputs/insights_summary.md).

Day 30 headline findings (live MBTA V3 API morning snapshot, 2026-12-07, America/New_York; 4,383 predictions fetched, 2,593 after dedupe, 2,231 with a computable delay, join rate 86.04%):
Orange is the line to trust — 98.56% on time (892/905), reliability score 93.8 — while Red collapsed: 2.01% on time, mean delay +40.1 min, median +40.3 min, score 1.0, a 92.8-point score gap and a 96.5-percentage-point on-time gap between best and worst. Overall on-time is 48.27% with mean delay +16.78 min. The worst stops are all Red Line: Broadway +42.0 min (n=23), JFK/UMass +41.7 (n=13), Andrew +41.5 (n=24), South Station +41.5 (n=23); the best stops run 1.5–3.8 min early (Mattapan −3.8, n=8). Delay peaks at 08:00 (+42.1 min, 0.00% on time, n=270) and eases to +0.6 min by 11:00 (100% on time, n=30). The naive route×hour baseline is labelled as a same-sample baseline, not a forecast. Green lines (249 rows) have no computable delay (ADDED trips). Tests 29/29 pass, coverage 60.69%. Full detail in
[Day 30](day-30-public-transportation-delay-analyzer/) →
[`outputs/insights_summary.md`](day-30-public-transportation-delay-analyzer/outputs/insights_summary.md).

Day 31 headline findings (EPA AirData daily PM2.5, 2023–2024, accessed 2026-12-08; 847,162 + 740,924 rows downloaded, 8,062 observed site-days across 12 California sites):
Bakersfield breathes the dirtiest air (annual mean PM2.5 13.34 µg/m³, mean AQI 55.07) and Oakland the cleanest (6.27 µg/m³, mean AQI 32.41) — a gap of 7.07 µg/m³ and 22.7 AQI points. Pooled mean PM2.5 is 9.97 µg/m³ (mean AQI 45.7); 2,200 of 8,062 days (27.3%) averaged above 12.0 µg/m³, 84 days above 35.0 µg/m³, 77 days USG-or-worse. December is the worst month in both years (2023: 15.10 µg/m³; 2024: 18.74 µg/m³), but winter beats summer by only 1.58 µg/m³ — December does almost all the work. San Bernardino's record has a two-thirds hole (232/731 days, 31.74% coverage); 849 observed days (10.5%) are partial days. The single worst day was Rubidoux on 2023-07-05 (73.4 µg/m³, AQI 164). File AQI on 7,939 rows, computed on 123; cross-check 100.0%. The naive seasonal baseline (Bakersfield December 31.26 vs July 14.81 µg/m³) is labelled as a baseline, not a forecast. Tests 64/64 pass, coverage 67.56%. Full detail in
[Day 31](day-31-air-quality-intelligence-dashboard/) →
[`outputs/insights_summary.md`](day-31-air-quality-intelligence-dashboard/outputs/insights_summary.md).

Day 32 headline findings (NOAA NCEI nClimDiv v1.0.0 county monthly maximum temperature, vintage 20261207, + CDC/ATSDR Social Vulnerability Index 2022, accessed 2026-12-09; 413,364 county × year rows parsed, 3,098 CONUS counties joined):
Yuma County, Arizona, is the highest-risk county in the contiguous US (HRI 0.9420 — exposure 0.8862, SVI rank 0.9978, summer mean daily max 105.49 °F); Imperial County, CA is second (0.9206) and the hottest (106.15 °F). The top 20 are concentrated in four states: 15 in Texas, 2 in Arizona, 2 in California, 1 in New Mexico. 620 counties sit in the Very-high tier; 515 counties (16.6%) are high–high (hot and vulnerable), 1,030 mild but vulnerable, 143 hot but resilient. CONUS summers warmed +0.42 °F/decade (1995: 85.58 °F → 2024: 86.47 °F); the mean anomaly vs 1961–1990 is +0.75 °F and 2,837 of 3,098 counties are warming. The Very-high tier averages 91.20 °F summers vs 81.76 °F for the Very-low tier (gap 9.44 °F); in it, socioeconomic status (0.8527) and minority status (0.8317) dominate vulnerability, and the top-20 counties average 81.90% minority residents vs 24.90% overall. Arizona has the highest state mean HRI (0.7414), North Dakota the lowest (0.2561). Oglala Lakota County, SD (46102) has no polygon in the county GeoJSON, so the map draws 3,097 of 3,098 counties. The hot-months count is a monthly-mean proxy, NOT a count of days ≥ 90 °F. Tests 41/41 pass, coverage 69.39%. Full detail in
[Day 32](day-32-heatwave-risk-analyzer/) →
[`outputs/insights_summary.md`](day-32-heatwave-risk-analyzer/outputs/insights_summary.md).

Day 33 headline findings (NOAA NCEI nClimDiv v1.0.0 state monthly tmax + precipitation, vintage 20261207, + U.S. Census retail sales via FRED — national RSXFS + California MSRS — accessed 2026-12-10; 417 national months joined, 92 California months joined):
No weather signal strong enough to plan on — in either pair. Nationally, the same-month correlation between the tmax anomaly and RSXFS month-on-month % change is r = 0.08, 95% CI [−0.01, 0.18], n = 393 (ex-pandemic window); for the precipitation anomaly it is r = −0.04 [−0.14, 0.06]. In California, the same-month correlation between the YoY change in tmax and MSRS YoY % is r = 0.01 [−0.23, 0.25], n = 68 (ex-pandemic); for YoY precipitation change it is r = −0.07 [−0.30, 0.17]. The signal bar (|r| ≥ 0.3 AND the 95% CI excludes 0, ex-pandemic) is not cleared by either pair. Secondary hints do not change the verdict: on the robustness measure California precipitation anomaly is r = −0.36 [−0.55, −0.13], clothing sales (MSRSCA448) track YoY tmax change at r = 0.27 [0.04, 0.48], and California cold months ran −1.65 pp lower YoY % (95% CI [−3.29, −0.02], n = 14) — the one flag difference whose CI excludes 0. The placebo direction is nonzero (national pcpn lag +2 r = 0.11 [0.01, 0.21]), flagging a seasonal artefact. The seasonal-naive baseline loses to doing nothing nationally (MAE 1.13 pp vs no-change 0.81 pp). Recommendation: plan stock, staffing and promotions on calendar/season, not on monthly weather anomalies. Association, not causation; MSRS is an experimental Census product (YoY % only, not seasonally adjusted). Tests 38/38 pass, coverage 66.67%. Full detail in
[Day 33](day-33-weather-impact-on-business-sales/) →
[`outputs/insights_summary.md`](day-33-weather-impact-on-business-sales/outputs/insights_summary.md).

Day 34 headline findings (Antonio, N., de Almeida, A. & Nunes, L. (2019), *Hotel booking demand datasets*, Data in Brief 22, 41–49, CC BY 4.0, via the TidyTuesday mirror 2020-02-11; 119,390 bookings, arrivals 2015-07-01–2017-08-31 — Resort Hotel 40,060, City Hotel 79,330):
Occupied room-nights and ADR are observed; occupancy and RevPAR are not (no room inventory in the data), so the dashboard headlines what is observed and labels every proxy. Resort: 119,887 occupied room-nights, ADR 97.60 on 118,873 eligible nights, revenue proxy 11,601,914.03, cancellation 27.8%. City: 135,153 room-nights, ADR 107.92 on 133,386 eligible nights, revenue proxy 14,394,410.18, cancellation 41.7%. Combined: 255,040 room-nights, ADR 103.05, cancellation 37.0% (all money in currency units as recorded; currency not stated in the source). The occupancy index (95th-percentile day = 100, night-dates 2015-08-01–2017-08-31) uses references of Resort 183 and City 224 occupied room-nights/day; scenario occupancy/RevPAR appear only with an explicit assumed room count — e.g. Resort over that 762-day window at an assumed 190 rooms: 79.0% scenario occupancy, 75.30 scenario RevPAR (114,411 room-nights, revenue proxy 10,901,720). Cancellation leakage is large: 154,217 cancelled room-nights worth 16,727,237.12 at booked rate (proxy, not realised revenue), and the cancellation rate rises steeply with lead time — Resort 6.5% at 0–7 days (n=8,938) to 41.6% at 181+ days (n=7,744), City 12.2% (n=10,808) to 64.1% (n=16,948) — associations with slice sizes printed, not causal effects. The seasonal-naive weekly benchmark (t−52, final 52 complete weeks) is worse than a naive t−1 reference at both hotels (MAPE Resort 11.6% vs 9.4%, City 18.2% vs 9.9%); it is a labelled benchmark, not a forecasting model. Tests 42/42 pass, coverage 79.67%. Full detail in
[Day 34](day-34-hotel-revenue-performance-dashboard/) →
[`outputs/insights_summary.md`](day-34-hotel-revenue-performance-dashboard/outputs/insights_summary.md).

Day 35 headline findings (Antonio, N., de Almeida, A. & Nunes, L. (2019), *Hotel booking demand datasets*, Data in Brief 22, 41–49, CC BY 4.0, via the TidyTuesday mirror 2020-02-11; same 119,390 bookings as Day 34 — Resort Hotel 40,060, City Hotel 79,330, arrivals 2015-07-01–2017-08-31; target = booking did not result in a stay, 44,224 = 37.0%):
A leakage-free model (allow-list features; `reservation_status`, `reservation_status_date`, `assigned_room_type`, `country`, `agent`, `company` excluded) trained on arrivals before 2017 (n=78,703, prevalence 36.2%) and tested on Jan–Aug 2017 arrivals (n=40,687, prevalence 38.7%) ranks future bookings well: histogram gradient boosting ROC-AUC 0.846, PR-AUC 0.805, Brier 0.155 vs prevalence baseline PR-AUC 0.387 / Brier 0.238; logistic regression 0.832 / 0.796 / 0.156. Risk tiers separate outcomes from 12.4% observed did-not-stay (tier 0.0–0.2, 43.1% of test bookings, lift 0.32×) to 92.2% (tier 0.8–1.0, 15.3%, lift 2.38×); at the frozen validation threshold 0.18, precision 0.569 / recall 0.883. The dominant feature demands scepticism: Non Refund deposit bookings did not stay 99.4% of the time (14,494/14,587) vs No Deposit 28.4% — treated as a PMS recording/process signal to audit, never as evidence about guest behaviour or deposit policy effects. The primary score is a day-prior-to-arrival score (the dataset's extraction point); dropping the five features not known at booking creation (incl. deposit type) drops ROC-AUC to 0.793, the honest at-booking figure. Lead time is monotone (0–7 days 9.6% to 366+ days 67.7%), Direct channel 17.5% vs TA/TO 41.0%, Groups segment 61.1% — associations with slice sizes printed, not causal effects; scores are for aggregate operational planning, never for refusing an individual guest. Tests 27/27 pass, coverage 72.87%. Full detail in
[Day 35](day-35-hotel-reservation-cancellation-predictor/) →
[`outputs/insights_summary.md`](day-35-hotel-reservation-cancellation-predictor/outputs/insights_summary.md).

Day 36 headline findings (Antonio, N., de Almeida, A. & Nunes, L. (2019), *Hotel booking demand datasets*, Data in Brief 22, 41–49, CC BY 4.0, via the TidyTuesday mirror 2020-02-11; same 119,390 bookings as Days 34–35 — Resort Hotel 40,060, City Hotel 79,330, arrivals 2015-07-01–2017-08-31):
"Rate intelligence" here means achieved rates only: `adr` is the per-night rate recorded in the PMS on completed stays — not a published rack/BAR rate, not scraped or live competitor pricing (no scraping was done), and the two properties (Algarve resort vs Lisbon city) are in different markets, so the index is a rate index vs the combined two-property market (=100), never ARI/MPI/RGI, with no occupancy denominator and no RevPAR. Whole-window realised ADR (room-night-weighted, currency units as recorded): Resort 97.60 (28,270 eligible realised bookings, 118,873 room-nights, index 94.7), City 107.92 (45,149, 133,386, index 104.7), combined 103.05; including `adr ≤ 0` stays as a labelled sensitivity: 96.77 / 106.50. Seasonality flips the ranking — Resort mean monthly ADR peaks in August (174.91, index 120.5, 3 observations) and troughs in January (49.43, 72.4, 2 observations), while City is strongest relative to the combined market in November (index 123.4) and weakest in August (77.3); YoY on the 14 matched months only averages Resort +13.1%, City +20.2%. Room-type premiums vs the modal base code A at both hotels (anonymised, property-specific codes, within-hotel only): Resort H +145.1% (n=350), G +109.5% (n=937); City G +130.3% (n=313), F +91.8% (n=1,060). Channel parity vs Direct = 100 is a gross achieved-rate gap (no taxes/fees/commissions, never net revenue): TA/TO Resort 79.5 crude / 80.7 month-standardised, City 88.6 / 88.9; Corporate Resort 45.3 crude but 67.2 standardised, so arrival-month mix explains much of the crude gap; GDS exists only at City (104.6 / 107.1, n=152) and is absent, not zero, at Resort. Realised ADR is a survivor rate: City 366+ day lead-time bookings realised 110.67 vs booked 82.88 at a 71.1% did-not-stay rate — largely cancellation selection, not a pricing lever — and Non Refund realised ADR rests on 93 of 14,587 bookings (99.36% did not stay), flagged small-n. The Sep–Dec 2017 forecast is a backtested scenario, not a promise or pricing recommendation: 9-origin rolling backtest, headline seasonal-naive-with-drift at both hotels by the pre-registered pooled-MAPE rule (Resort 6.91% vs damped Holt-Winters 8.64%; City 10.57% vs 10.59%, tie rule to the simpler method), Resort 108.52 / 75.94 / 58.99 / 84.14 and City 144.51 / 134.90 / 117.28 / 117.31 with 80% backtest-residual intervals, loser published alongside. Associations only, no causal claims, no individual-guest pricing. Tests 32/32 pass, coverage 80.47%. Full detail in
[Day 36](day-36-hotel-competitor-rate-intelligence/) →
[`outputs/insights_summary.md`](day-36-hotel-competitor-rate-intelligence/outputs/insights_summary.md).

Day 37 headline findings (Source: Zillow Research ZHVI/ZORI, through 2026-10; U.S. Census Bureau ACS 1-year 2021–2025; Source: FHFA House Price Index, through 2026Q3, not endorsed/certified by FHFA; sector Housing, Phase 3 — Domain analytics + risk, Days 31–45):
In 2025 the median state price-to-income was 4.10 years of median household income across 51 states incl. DC, among the highest Hawaii at 7.89 and lowest West Virginia at 2.80. Median-state rent-to-income (median gross rent × 12 ÷ median household income) was 19.89% in 2025 vs 18.73% in 2021, Florida highest at 27.70%. From 2021 to 2025 the median state's annual-mean ZHVI grew +16.54% vs ACS income +22.84% and gross rent +34.65% (nominal), and price-to-income rose in 29 of 51 states — rent, not home values, outpaced income most. FHFA purchase-only growth exceeded ZHVI growth by a median +6.47 pp (largest gap Vermont +18.42 pp, smallest California −2.46 pp); divergence is expected, the methods differ. Metro price-to-rent (ZHVI ÷ 12×ZORI) in 2026-10 was 15.87 for the U.S., highest among the top 25 metros in San Francisco at 27.29 and lowest in Chicago at 13.96. Caveats: ZHVI is a smoothed typical home value (35th–65th percentile, all homes incl. unsold), not a median sale price; state ACS gross rent (sitting tenants, incl. utilities) and metro ZORI market rent are different concepts, never spliced or ranked together; these are screening ratios, not mortgage affordability (no rate/down payment/tax/insurance modelled) and no buy/rent advice; rent-to-income uses an all-household denominator, so it is a proxy below true renter burden and the 30% cost-burden threshold does not apply to it. Tests 30/30 pass, coverage 82.57%. Full detail in
[Day 37](day-37-housing-affordability-dashboard/) →
[`outputs/insights_summary.md`](day-37-housing-affordability-dashboard/outputs/insights_summary.md).

Day 38 headline findings (Source: Ames Housing data, Ames (Iowa) Assessor's Office, compiled by Dean De Cock (2011), *Journal of Statistics Education* 19(3), via jse.amstat.org — freely available with attribution, no Creative Commons/public-domain licence stated or claimed, no endorsement implied; sector Housing, Phase 3 — Domain analytics + risk, Days 31–45):
On 5-fold out-of-fold predictions (n = 2,925 Ames sales, 2006–2010, all sale conditions minus the 5 documented `Gr Liv Area > 4000` outliers; leakage deny-list, no tuning, no holdout), Ridge on `log1p(SalePrice)` won with MAE $13,044.34, RMSE $19,455.32, MAPE 7.996891%, median APE 5.363232%, bias −$613.14, 93.504274% within ±20%, R² 0.938641 and RMSLE 0.117057 — vs median baseline $55,737.44, $/sq-ft baseline $38,429.73, RandomForest $15,663.23, HistGradientBoosting-log $13,686.53 and raw-target HGB comparator $13,706.86. Error by price band is the headline, not the single R²: winner MAE by band (n = 237/1,016/798/638/236) was $12,858.18 / $9,148.85 / $11,184.95 / $16,097.84 / $28,034.15, with median APE 10.3% in the <$100k band vs 5.4% at ≥$300k and bias +$8,688 → −$11,156 — the cheapest homes carry roughly double the percentage error of the most expensive, while dollar error is worst at the top. Caveats: historical single-city Ames 2006–2010 sample including the housing crisis (2010 partial), nominal period dollars, no inflation adjustment — a retrospective modelling exercise, not a valuation, appraisal, listing-price, lending or tax assessment, and no prediction is a current price; banding by actual price mechanically over-predicts the bottom band and under-predicts the top (regression to the mean), so compare models on identical bands; random-fold OOF flatters generalisation (temporal-2010 MAE $14,491.79, neighbourhood-GroupKFold $14,735.93). Tests 32/32 pass, coverage 91.34%. Full detail in
[Day 38](day-38-property-price-estimation-model/) →
[`outputs/insights_summary.md`](day-38-property-price-estimation-model/outputs/insights_summary.md).

Day 39 headline findings (Freddie Mac PMMS via FRED, 154 weekly obs 2024-01-04–2026-12-10, latest 30-yr 7.23%/15-yr 6.51%; Zillow ZHVI Dec-2025 + Census ACS 2025 via Day 37 verified inputs, 51 states; 20% down, labelled tax 1.10%/insurance 0.35% of price/yr, PMI 0.50% flat below 20% down): at the current PMMS rate the typical home clears the classic 28% front-DTI guidepost in only 17 of 51 states (median state 32.73%; WV 22.41% PITI $1,145.32/mo, HI 62.76% $5,492.57/mo, CA 59.38% $5,055.52/mo with a $114,506 income gap). Reference home (median state $340,810.73/$81,760): PITI $2,268.06/mo, DTI 33.29%, lifetime interest $395,600.26; 28% max price ~3.51x income. Rate −1pp lifts clearing states to 19, +1pp cuts to 7, +2pp to 1, combined stress to 0. Tornado swings: term $629.59, down payment $591.87, price ±10% $453.61, rate ±1pp $369.29, HOA $300.00, tax ±0.5pp $284.01, insurance ±50% $99.40. 15-yr costs +$520.31/mo, interest $155,132.40; +$200/mo extra principal saves $119,218.11 and 92 months. Log-log elasticity: price 1.000 (identity check), rate 0.705 (mechanical, not causal). PMMS is a survey average, not a quote; tax/insurance/PMI are labelled assumptions; not lending advice. Tests 41/41 pass, coverage 81.99%. Full detail in [day-39-mortgage-affordability-scenario-calculator/](day-39-mortgage-affordability-scenario-calculator/).

Day 40 headline findings (SMARD Bundesnetzagentur filter 410, Germany total load, hourly 2024-01-01–2026-12-16, 1,081 Berlin days, CC BY 4.0; calendar seasonality only, no weather):
Seasonal ridge (trend + day-of-week + annual Fourier K=3 + fixed-holiday/Christmas dummies) wins the 26-origin rolling-origin 28-day backtest on both series — WAPE 3.25% daily total / 3.35% daily peak vs naïve 7.84%/7.92%, seasonal naïve 5.00%/4.88%, Holt–Winters 4.39%/4.13% (winner rule pre-registered). Forecast peak 72.4 GW on 2027-01-13 ~11:00 Berlin (80% interval 69.1–76.3 GW); Christmas trough 1,065 GWh on 2026-12-26. Wednesday heaviest day (index 1.063), Sunday lightest (0.855); January heaviest month (1.131), August lightest (0.899). Worst backtest errors are weather days (2026-12-07 cold snap ~11.5% under) — the missing temperature variable, stated plainly; movable holidays unmodelled; not for grid operation. Tests 26/26 pass, coverage 84.58%. Full detail in
[Day 40](day-40-electricity-consumption-forecast/) →
[`outputs/insights_summary.md`](day-40-electricity-consumption-forecast/outputs/insights_summary.md).

Day 41 headline findings (SMARD Bundesnetzagentur filter 4068, measured Germany PV feed-in excluding behind-the-meter self-consumption, CC BY 4.0; Open-Meteo archive ERA5 reanalysis weather, modelled, CC BY 4.0; 2024-01-01–2026-12-17, 1,082 Berlin days, 2023 SMARD warm-up for the capacity-factor proxy):
Daily feed-in vs 5-city mean radiation r = 0.970 (per year 0.981/0.977/0.978), vs daytime cloud −0.636 and temperature 0.770; in the ridge the standardised cloud coefficient is only −9.21 GWh/SD vs radiation's +120.25, so cloud adds little once radiation is in. Modelled city yield at assumed PR 0.80: Munich 2.900, Frankfurt 2.773, Berlin 2.671, Cologne 2.669, Hamburg 2.518 kWh/kWp/day — Munich +15.2% over Hamburg (≈1,059 vs ≈920 kWh/kWp annualised; PR 0.75/0.85 rescales all cities, ranking unchanged). Realised national yield rose 54.75 → 59.63 → 65.92 GWh per kWh/m² (2024/2025/2026-partial, 2026 seasonally flattered); trailing-365-day P99 hourly output grew 36.19 → 51.27 GW (+41.7%) and mean CF proxy 0.189 → 0.194 → 0.206. Chronological 80/20 holdout (test 2026-05-15–2026-12-17, seasonally narrow): ridge (radiation + cloud + temperature + trend + Fourier K=2, alpha 1.0) wins by pre-registered WAPE at 9.17% (MAE 24.36 GWh, R² 0.959, bias −10.69 GWh) vs radiation-only OLS 12.78% and seasonal-naïve lag-364 29.99% (bias −47.89 GWh — fleet growth made visible); ridge trend +14.44 GWh/day/yr ≈ 7.7% of the train mean, implied fleet growth with caveats. Mean daily feed-in 203.88 GWh, peak 524.95 GWh on 2026-05-28. Caveats: feed-in excludes self-consumption, ERA5 is modelled GHI not panel-plane, 5-city mean unweighted, PR assumed, CF is a trailing-P99 proxy not nameplate, 2026 partial, holdout seasonally narrow; not a site/production estimate. Tests 36/36 pass, coverage 76.17%. Full detail in
[Day 41](day-41-solar-energy-generation-analyzer/) →
[`outputs/insights_summary.md`](day-41-solar-energy-generation-analyzer/outputs/insights_summary.md).

Day 42 headline findings (AFDC via NLR, U.S. DOE Alternative Fuels Data Center, WA public stations fetched live 2026-12-19, 17 CSV pages; WA DOL EV registrations via data.wa.gov, ODbL 1.0, county 4,641 rows + state 119 rows, 2017-01–2026-11; WA OFM April-1 2026 population, Public Domain; Census TIGERweb generalised county boundaries; `synthetic: false`):
3,263 stations / 9,223 public ports (13 L1, 6,708 L2, 2,502 DCFC; 565 DCFC stations) assigned to 39 counties by original ray-casting point-in-polygon (3,262 inside, 0 nearest-assigned, 1 Bothell station/2 ports unassigned and kept in state totals). Latest month Nov 2026: county-sum EVs 296,925 vs state file 305,661 (246,636 BEV + 59,025 PHEV), a 2.86% gap never silently mixed. Median county coverage is 49.44 ports per 1,000 EVs (Grant 49.4382) vs a state aggregate of 30.17 — King County (142,250 EVs, 47.9% of the county fleet; 3,971 ports, 43.1%; 27.92 per 1,000 EVs but 163.8 per 100k population) is the difference; thinnest substantive coverage is Mason 11.59 (19 ports, zero DCFC), then Snohomish 16.12, Island 17.99, Kitsap 19.85; Adams 410.60 is corridor DCFC on 151 EVs, Kittitas 110.22 leads counties with ≥1,000 EVs. Shortfall to the median benchmark totals 6,231 ports (King 3,062, Snohomish 1,262, Pierce 597, Clark 430, Kitsap 306 = 90.8%; 1,235 against the aggregate benchmark). The pre-registered equal-weight priority composite ranks Garfield #1 (88.16, zero ports, 49.4%/yr CAGR from 3 to 10 EVs — small-base artefact, shortfall 1 port), Mason #2 (84.54, first substantive priority), Snohomish 73.68, Pierce 73.03, Clark/Island 69.08, Klickitat 67.11, Kitsap 66.45, King 65.79 (largest shortfall, second-slowest CAGR 18.7%/yr), Cowlitz 65.13; dropping CAGR gives Spearman ρ = 0.934, top-10 overlap 8/10, Mason #1. Chronological holdout (train 84 months 2017-01–2023-12, test 35): ridge-Fourier wins by pre-registered WAPE at 6.88% (MAE 17,360, R² 0.7917, bias −12,658) vs log-trend 7.12%, seasonal naïve 27.28%, naïve 32.24%; refit forecasts 596,023 EVs by Nov 2028 (+95.0%, approximate 95% interval 563,432–628,613; sensitivities 576,396 excluding the last 2 months and 584,242 on the county-sum series) — an aggressive extrapolation presented as a scenario, not a construction forecast. Holding today's state ratio at that forecast needs 17,985 ports (+8,762, 4,381/yr) vs a 2023–2025 survivor pace of 1,351/yr and 1,971 ports opened by Nov 2026 (2,150 annualised); annual state ratio 24.37 (Dec 2017) → 25.49 (Dec 2025) → 29.99 (Nov 2026, survivor ports). Caveats: coverage is not demand met (no utilisation, pricing, reliability, home/workplace or corridor data), AFDC completeness depends on operator reporting (3.62% last confirmed over a year ago), open-date history is survivor-biased, generalised boundaries misplace border stations, 16 counties have <1,000 EVs. Tests 36/36 pass, coverage 78.84%. Full detail in
[Day 42](day-42-ev-charging-infrastructure-gap-analyzer/) →
[`outputs/insights_summary.md`](day-42-ev-charging-infrastructure-gap-analyzer/outputs/insights_summary.md).

Day 43 headline findings (Nazario phishing corpus 2023–2024, CC BY 4.0
attribution Jose Nazario, 718 kept after dedupe; SpamAssassin ham
2002–2003, no licence granted and copyright remains with senders,
2,704 kept; SpamAssassin spam 470 transfer-only; `synthetic: false`):
TF-IDF logistic regression wins by pre-registered validation PR-AUC
(0.9896 vs TF-IDF+engineered 0.9878; lexicon baseline test PR-AUC
0.523, prevalence 0.210). Operating threshold 0.470 chosen on
validation only (lowest with FPR ≤ 1%); held-out test (685, group-
disjoint split 2,052/685/685): TP 141, FP 6, TN 535, FN 3, precision
0.959, recall 0.979, FPR 1.11%, PR-AUC 0.9977, ROC-AUC 0.9994, Brier
0.0208. False positives concentrate in hard ham (10.42%, 5/48) vs
easy ham (0.20%, 1/493) — legitimate newsletters are the deployment
risk. Calibration is poor in absolute terms (ECE 0.100; score 0.1–0.2
→ 0/179 phishing, 0.7+ → 131/131): ranking plus threshold, not a
probability. Transfer exposes the era artefact: only 25.5% (120/470)
of 2003 spam flagged, while 2023→2024 temporal sensitivity holds
(PR-AUC 0.9928). Caveats: phishing 2023–24 vs legitimate 2002–03 mail
confounds label with era/source (has_html 98.5% vs 6.0%), hand labels,
adversarial drift unmeasured; not a production filter. Tests 29/29
pass, coverage 78.65%. Full detail in
[Day 43](day-43-ai-phishing-email-detector/) →
[`outputs/insights_summary.md`](day-43-ai-phishing-email-detector/outputs/insights_summary.md).

Day 44 headline findings (RT-IoT2022 via UCI, CC BY 4.0, 123,117 flows
fetched 2026-12-21, `synthetic: false`; UNSW-NB15/CICIDS2017/NSL-KDD
rejected on licence/access, no mirror used): the benchmark is 85.1%
exact duplicates once identifiers/ports are dropped — the 94,659-flow
DOS flood is 57 distinct patterns — so the analysis population is
18,262 distinct patterns (34.5% attack) under a stratified
60/20/20 split, with row-weighted numbers alongside.
HistGradientBoosting wins validation PR-AUC 0.99927 (RandomForest
0.99908, logistic 0.96554, 6-feature simple baseline 0.74061,
prevalence 0.34539); threshold 0.379 from validation FPR ≤ 1% rule;
test (3,655 patterns) TP 1,258, FP 21, TN 2,370, FN 6, precision
0.984, recall 0.995, FPR 0.88%, PR-AUC 0.99962, ECE 0.0032.
False positives concentrate in Wipro_bulb (6.82%, 3/44) vs
MQTT_Publish 0.12% (1/828); permutation importance is dominated by
`flow_iat.min` (0.169 vs next 0.0006, device-vs-tool timing cadence);
leave-one-attack-out ARP recall drops to 70.7% while Slowloris holds
99.1%; scenario precision collapses to 0.534 at 1% attack prevalence
and 0.102 at 0.1% (~88 false alerts per 10,000 flows). Caveats: one
IoT lab, staged tools, three normal device patterns, inverted flow
prevalence, fingerprints, tiny rare categories; not a production IDS.
Tests 26/26 pass, coverage 83.40%. Full detail in
[Day 44](day-44-network-intrusion-detection/) →
[`outputs/insights_summary.md`](day-44-network-intrusion-detection/outputs/insights_summary.md).

Day 45 headline findings (**synthetic only**, seed 42, `synthetic: true`;
400 pseudonymous users, RFC 5737 TEST-NET documentation IPs, fictional
regions `region_a`…`region_h`, simulated timestamps — no number here
estimates performance on a real identity provider and no threshold
should be deployed; circularity caveat: the detector is evaluated on
the same generator family that produced its training data, and the
S1–S3 sensitivities probe that, they do not remove it): 84,605 events,
scored prevalence 2.416%, causal per-user-history features only (the
current event's `auth_result` is part of the label definition and is
excluded; only prior outcomes enter features). HistGradientBoosting
wins by pre-registered full-validation PR-AUC 0.962342 (logistic
0.822837 calibrated-score, IsolationForest 0.673976, pre-registered
rules R1–R7 0.271700, prevalence floor 0.0244); threshold 0.040582
chosen on val-B only (lowest with FPR ≤ 1%; Platt calibration on
val-A); held-out test TP 349, FP 174, TN 16,551, FN 25, precision
0.667304, recall 0.933155, FPR 0.010404, PR-AUC 0.944028, ROC-AUC
0.996989, Brier 0.003634, calibration ECE 0.001092, 305.87 alerts per
10,000 logins. Misses concentrate in T3 unusual hour (61/84; 23 of 25
false negatives) vs T1 brute force 90/90, T2 impossible travel 69/69,
T4 new device+IP 61/61, T5 success after failures 68/70; episode-level
detection 208/231. Sensitivities: S1 held-out password spraying
491/507, S2 parameter shift precision 0.626 / recall 0.858, S3
unseen users 0.707 / 0.921. Prevalence decides whether analysts drown:
scenario precision 0.697 at 2.5%, 0.311 at 0.5%, 0.082 at 0.1%, 0.009
at 0.01%, while false alerts (≈104/10,000) dominate alert volume.
Tests 33/33 pass, coverage 77.03%. Full detail in
[Day 45](day-45-login-activity-anomaly-detector/) →
[`outputs/insights_summary.md`](day-45-login-activity-anomaly-detector/outputs/insights_summary.md).

Day 46 headline findings (NYC Open Data, 311 Service Requests from
2020 to Present, erm2-nwe9, November 2026 cohort — 332,631 requests
created 2026-11-01–2026-11-30, status as of the 2026-12-23 fetch,
`synthetic: false`; exact full-cohort SoQL aggregates for
volume/mix/backlog plus a deterministic 5% sample
(`unique_key % 20 = 0`, n=16,621) for response-time, backlog-age and
grid distributions, validated against exact shares with a maximum
difference of 0.363 pp): two agencies carry the month — NYPD and HPD
together are 71.2% of exact volume — and two complaint types lead
the mix, Illegal Parking at 17.2% and HEAT/HOT WATER at 13.4%
(case variants merged and disclosed; November is heating-season
onset, so this cohort describes November, not a typical month).
Sample median response among validly closed requests is 0.29 days
with p90 8.74 days, but that flatters slow agencies: still-open
requests have no response time yet, so it must be read beside %
still open and backlog age (censoring). The exact backlog at fetch
is 37,295 requests (11.2% of the cohort), and HPD alone holds
53.0% of it. Brooklyn accounts for 32.0% of requests by count —
counts are not rates, as no population denominator is used and
reporting propensity shapes the map. Tests 30/30 pass, coverage
70.14%. Full detail in
[Day 46](day-46-city-complaint-intelligence-dashboard/) →
[`outputs/insights_summary.md`](day-46-city-complaint-intelligence-dashboard/outputs/insights_summary.md).

Day 47 headline findings (NYC Open Data, DOHMH New York City
Restaurant Inspection Results, 43nn-pn8j, inspections dated Jan
2025–Nov 2026, extract as of 2026-12-24, active establishments
only, `synthetic: false`; exact full-window aggregates for
volume/mix/citations plus a deterministic 10% CAMIS-cluster sample
(`camis::number % 10 = 0`, n=2,637 establishments / 5,463
inspections) for inspection-grain grades, repeats, re-inspection
timing and closures): this describes inspection-system patterns in
aggregate — it does not rank restaurants, boroughs or cuisines by
safety and does not estimate foodborne-illness risk, because
scores/grades are point-in-time visit results under
outcome-dependent re-inspection (B/C only from re-inspections,
pending states censor recent months, closed restaurants drop out
of the rolling extract, counts are not rates). Validation max
difference is 1.785 pp (Queens sample citation share 24.52% vs
exact 26.30%), above the original 1.0 pp gate but within
cluster-robust sampling uncertainty (Queens SE 1.175 pp, exact
share inside the 95% interval [22.22, 26.83], only 2 of 51 diffs
>1 pp, max standardized diff 1.73; gate amended to ≲2, residual
deterministic-modulo caveat published). Monthly citation rows rose
from 6,652 (Jan 2025) to a 9,539 peak (Aug 2026) at 3.28–3.91
citations per distinct CAMIS. Critical share is 53.8% of 170,910
applicable citations (exact, citation grain) vs 79.4% of 5,256
coded sample inspections carrying ≥1 Critical citation — different
quantities, never averaged; top code 10F is 14.1% of rows and the
top-10 codes are 64.6%. Repeat codes affect 68.7% of sample
establishments with ≥2 inspections pooled, honestly stratified at
54.9% / 80.4% / 93.4% for 2 / 3 / 4+ inspections. Poor Cycle
Initials (score ≥14, n=997 with full follow-up) wait: 27.7%
re-inspected within 60 days, median 85 days among 738 observed
pairs, 259 censored. Tests 38/38 pass, coverage 76.88%. Full
detail in
[Day 47](day-47-restaurant-food-safety-inspection-analytics/) →
[`outputs/insights_summary.md`](day-47-restaurant-food-safety-inspection-analytics/outputs/insights_summary.md).

Day 48 headline findings (NYC Open Data, DCP Facilities Database
ji82-xba5 listed Jul 2026 + DOHMH Modified Zip Code Tabulation
Areas pri4-ifjk, fetched 2026-12-25, `synthetic: false`; 219
firehouses and 35 FDNY ambulance stations analysed as two separate
layers and never pooled, with 31 excluded rows counted — 25 NYCHHC
emergency-medical-station rows whose role as ambulance bases is
undocumented plus 6 legacy rows — against 178 MODZCTAs holding
8,443,636 residents, 2018 ACS 5-year population on 2010
boundaries): every distance is a straight-line (haversine) proxy
from an area's geometric centroid to the nearest listed station
point — not a travel distance, not a response time, and not a
measure of service quality or safety, so longer-proxy areas are
never labelled 'uncovered' or 'unsafe' and no worst-served ranking
is published; a station point says nothing about staffing,
apparatus/ambulances available or call volume. The
population-weighted median proxy is 0.56 km for fire vs 1.73 km
for EMS (means 0.66 vs 2.18 km; EMS longer arithmetically given
about one-sixth as many listed stations, not a measure of EMS
performance). 82.6% of population (6,978,229/8,443,636) sits in an
area whose centroid is ≤1.0 km from a listed firehouse vs 19.2%
(1,619,308/8,443,636) for EMS, and the >2.0 km band holds 1.3%
for fire (107,494 people, 4 areas) vs 42.6% for EMS (3,600,289
people, 88 areas) — project-chosen descriptive cut points, no
FDNY/NFPA standard implied. Whole-area centroid assignment (not a
catchment or workload) gives a median assigned population per
station of 31,125 for fire (72 of 219 firehouses assigned zero
areas) vs 176,211 for EMS, and the single Staten Island EMS
station is assigned all 12 Staten Island areas (474,101
residents). Including the 25 excluded NYCHHC rows (deduplicated,
51 stations) would move the EMS weighted median to 1.49 km and
the >2.0 km share to 37.6% — the qualitative contrast survives,
but every EMS figure is definition-sensitive. Tests 33/33 pass,
coverage 73.20%. Full detail in
[Day 48](day-48-emergency-service-coverage-analyzer/) →
[`outputs/insights_summary.md`](day-48-emergency-service-coverage-analyzer/outputs/insights_summary.md).

Day 49 headline findings (AI4I 2020 Predictive Maintenance Dataset,
UCI Machine Learning Repository dataset 601, S. Matzka (2020), DOI
10.24432/C5HS5C, licence CC BY 4.0, downloaded 2026-12-26; **synthetic,
simulated milling-process records — not measurements from real
machines**, so no result describes any real machine, factory or
failure rate and nothing here is a deployable maintenance system;
the data have no timestamp and no machine identity, so this is
contemporaneous classification, not forecasting,
remaining-useful-life estimation or early warning with lead time):
failures are 339 of 10,000 records (3.39%; a never-alert model is
96.61% accurate and catches nothing, so accuracy is never the
headline), and three of the five failure modes (heat dissipation,
power, overstrain) are deterministic published rules on the input
features, so high ML scores largely mean the model recovered the
simulator's rules. On the held-out test split (2,000 records, 68
failures) **the published rules beat the ML primary at its operating
point**: rules strict (HDF or PWF or OSF rule) scores TP 60, FP 0,
FN 8 — precision 1.000, recall 0.882 — while the primary model
(random forest, engineered/rule-recovery features, chosen by
validation PR-AUC 0.847 vs logistic raw 0.407 / engineered 0.424)
reaches test PR-AUC 0.887013 (bootstrap 95% CI [0.806, 0.954];
random baseline 0.034) and at the validation-chosen threshold
0.242146 scores TP 55, FP 3, FN 13 — precision 0.948, recall
0.809; the forest approximates the rules, it does not beat knowing
them. Inspecting the primary model's top 5% of test records (100
of 2,000) catches 61 of 68 failures: precision@5% 61/100 = 0.610,
recall@5% 0.897 (top 1%: 19/20, precision 0.950), whereas rules
strict holds precision 1.000 with only 60 alerts. Engineered
features barely help logistic regression (test PR-AUC 0.413
engineered vs 0.409 raw, identical config); per-mode primary
recall is HDF 25/26, PWF 13/15, OSF 18/20, TWF 0/7, RNF 0/0 —
random failures and part of tool-wear failure are unpredictable
by construction, so a near-perfect score would indicate leakage,
not skill. Platt calibration (fitted on validation) did not
improve held-out Brier (calibrated 0.008686 vs uncalibrated
0.008204), the operating threshold minimises a labelled
illustrative 10:1 missed-failure:false-inspection cost (an
assumption, not measured cost data), and the top-50 priority list
(48/50 post-hoc failures) ranks anonymous simulated records — a
demonstration artefact, not a maintenance work-order list.
Documentation discrepancies (TWF 46 vs 51 documented, RNF 19 vs 5,
Type mix, `Machine failure` not exactly the OR of modes) are
disclosed, not repaired. Tests 42/42 pass, coverage 83.10%. Full
detail in
[Day 49](day-49-predictive-machine-maintenance/) →
[`outputs/insights_summary.md`](day-49-predictive-machine-maintenance/outputs/insights_summary.md).

Day 50 headline findings (Cargo 2000 Freight Tracking and Tracing,
UCI dataset 382, Metzger 2015, DOI 10.24432/C5559K, CC BY 4.0,
downloaded 2026-12-27; real anonymised airfreight events from one
forwarder over five months — "late" means the outgoing leg overran
its route-map plan, not that a customer promise was missed, and
nothing here is a production system): 1,105 of 3,942 shipments
(28.03%) are late, median late overrun 2,766 minutes. Hop count is
not a risk signal — late rate is flat across outgoing hops and the
hops ≥ 2 rule scores test PR-AUC 0.276, below the 0.280 prevalence
baseline — while planned stage mix is: a CV-selected random forest
on booking-time planned features (every actual duration excluded,
leakage-guard tested) reaches test PR-AUC 0.564 (bootstrap 95% CI
[0.506, 0.628]), ROC-AUC 0.727, with outgoing delivery-stage share
of planned duration the dominant feature. Tight plans overrun:
the shortest-planned quartile is late 41.4% vs 22.8% for the
longest. Alert triage at small budgets works — precision@10%
59/79 = 0.747, precision@5% 30/39 = 0.769 — whereas the
validation-chosen 5:1-cost threshold alerts on 54.2% of shipments
(precision 0.388, recall 0.751), so ranked triage is the usable
operating mode. Calibration is already reasonable (Brier 0.1685,
Platt 0.1684); at 10% prevalence threshold precision would fall
to 0.153. DataCo (Mendeley, CC BY 4.0) was evaluated first but
its file host returned HTTP 403; Olist/LaDe were rejected on
non-commercial licences. Mitigation ideas (score-ranked triage,
audit tight/high-DLV-share plans, segment buffer quantiles) are
hypotheses to A/B test, not proven fixes. Tests 28/28 pass,
coverage 86.87%. Full detail in
[Day 50](day-50-supply-chain-delivery-delay-predictor/) →
[`outputs/insights_summary.md`](day-50-supply-chain-delivery-delay-predictor/outputs/insights_summary.md).

Day 51 headline findings (Steel Plates Faults, UCI dataset 198,
Buscema, Terzi & Tastle 2010, DOI 10.24432/C5J88N, CC BY 4.0,
downloaded 2026-12-28; every one of the 1,941 rows is already a
fault — there are no defect-free plates and no production
denominator, so all shares are among recorded faults, never defect
rates; no timestamps, plate, shift or machine IDs, so no
time-series or control-chart analysis; nothing here is a production
QC system): the Pareto is dominated by the heterogeneous
`Other_Faults` catch-all (673, 34.67%), ahead of Bumps (402,
20.71%) and K_Scatch (391, 20.14%) — top-3 concentration is
75.53%, but the first QC action for the top category is to
split/characterise it, not to "reduce" an undefined bucket; the
largest named types, Bumps + K_Scatch, together are 40.86%. Fault
mix differs sharply by steel type (Cramér's V = 0.586: within A300
Bumps 35.91% and K_Scatch 0.13% — a single fault — vs within A400
K_Scatch 33.51% and Bumps 10.57%), but steel type and plate
thickness are confounded (median thickness 70 vs 40), so neither
association reads in isolation and neither is causal. An
inspection-signature classifier (histogram gradient boosting,
selected by 5-fold CV macro-F1 0.808 on train only; the 7 fault
indicators never enter any feature matrix, leakage-guard tested)
reaches held-out test macro-F1 0.787 (bootstrap 95% CI
[0.728, 0.831]) vs a majority-dummy 0.074, with Bumps the weak spot
(F1 0.658; 24 of 81 Bumps called Other_Faults) — exactly where the
catch-all hurts. Dropping the 13 derived index features (raw-14)
scored higher on test (0.808), so they do not clearly earn their
keep, and the winner's probabilities are overconfident (log loss
1.022 vs random forest 0.695): use it for argmax triage, not
calibrated risk. An atypical-fault review queue (IsolationForest
flags 12/389 test faults, flagged error rate 41.7% vs 21.0%
unflagged) is descriptive only — no anomaly ground truth exists.
Tests 27/27 pass, coverage 86.90%. Full detail in
[Day 51](day-51-manufacturing-defect-analysis/) →
[`outputs/insights_summary.md`](day-51-manufacturing-defect-analysis/outputs/insights_summary.md).

Day 52 headline findings (Online Retail II, UCI dataset 502, Chen 2012,
DOI 10.24432/C5CG6D, CC BY 4.0, downloaded 2026-12-29; **disjoint
cohort** — only sheet `Year 2009-2010` with `InvoiceDate < 2010-12-01`,
so zero transactions overlap Days 10–12, at the cost of sparser
history; one UK wholesale gift-ware retailer, identified customers
only, baskets median 16 distinct items — next-basket reorder
prediction, not storefront browsing; purchase is not preference and
offline precision@k is not online uplift): on a temporal holdout
(train before 2010-10-01, first basket in Oct–Nov 2010, 1,742 eligible
customers, mean relevant basket 25.09 items, 30.41% repeats, 4.10%
unseen in train; pre-Christmas seasonality inflates the popularity
baseline), personalisation roughly doubles precision@10 — popularity
0.075832 vs item-item CF 0.152985 (paired bootstrap difference
+0.077153, 95% CI [0.070149, 0.085077]) vs own-code implicit ALS
0.162629 (+0.086797 [0.079964, 0.094835]); NDCG@10 0.092850 / 0.175012
/ 0.197128. On the new-item discovery slice (1,622 eligible) the order
flips between the personalised models: item-item CF leads P@10
0.060296 vs ALS 0.055179 vs popularity 0.029038 — ALS is the better
reorder engine, CF the better discovery/related-items engine, and
their related-items neighbours mostly disagree (mean Jaccard@10 0.209
vs description TF-IDF, the usable path for a new item with only a
description). Popularity collapses on catalog coverage@10 (0.002607
vs 0.225756 / 0.225235), personalisation already helps 1-basket
customers (ALS P@10 0.148235 vs popularity 0.061882, n=425), and cold
start is large: 701 of 2,443 test-window customers (28.69%) have no
train history and get only the popularity fallback. Tuning used
validation P@10 only (item-item β=25, 10 neighbours; ALS f=32, α=5,
λ=0.1); test was evaluated once. Tests 26/26 pass, coverage 83.26%.
Full detail in
[Day 52](day-52-e-commerce-product-recommendation-engine/) →
[`outputs/insights_summary.md`](day-52-e-commerce-product-recommendation-engine/outputs/insights_summary.md).

Day 53 headline findings (Iranian Churn, UCI dataset 563, 2020,
DOI 10.24432/C5JW3Z, CC BY 4.0, downloaded 2026-12-30; **telecom,
not e-commerce** — a deliberate deviation from the roadmap's Online
Retail / e-commerce suggestion, because Day 52 already used Online
Retail II and retail has no churn label; one Iranian operator,
3,150 sampled customers, months 1–9 aggregates, a 3-month planning
gap, recorded churn by month 12, calendar dates unpublished, so
label 0 is "not churned by month 12" and everyone sampled already
survived ≥3 months): on a duplicate-grouped holdout (train
2,517 customers / 395 churners, locked test 633 / 100; tuning,
Platt calibration, thresholds, importance and ablations all
out-of-fold inside train, test evaluated once), gradient boosting
(HistGradientBoosting, learning_rate 0.1, max_leaf_nodes 31,
min_samples_leaf 50; OOF PR-AUC 0.945180 vs logistic C = 10 at
0.756417) reaches test PR-AUC 0.971431 against the prevalence
baseline 0.157978, the transparent complains/non-active rule at
0.692733 (paired bootstrap difference +0.278698, 95% CI
[0.186424, 0.374153]) and calibrated logistic at 0.787634
(+0.183797 [0.122742, 0.254406]); ROC-AUC 0.994250, calibrated
Brier 0.020984 (uncalibrated 0.022130, difference −0.001146
[−0.003449, 0.000925], includes zero), ECE 0.013651. Contacting
the top 10% scored (k = 64) reaches 63 of 100 test churners at
precision 0.984375; the central labelled cost assumption (offer
cost 10, save rate 20%, margin 200 illustrative units) sets
threshold 0.25, alerting 113 of 633 for TP 97, FP 16 — expected
value 2,750 units only under the assumed save rate, no experiment
exists in this data. Complainers churn at 82.99% (241 customers)
and non-active at 47.31% (782) vs active 5.28% (2,368), but
removing the timing-suspect `Status` only drops OOF PR-AUC to
0.930363 and adding the undisclosed-formula `Customer Value`
(excluded from the primary model) adds just +0.002382, so the
score is not merely detecting customers already disengaging;
grouped usage permutation drop is 0.513865. The retention
waterfall (241 / 624 / 0 / 923 / 1,362) includes an empty
non-active contractual segment recorded blank, never as 0% churn.
**0.971 is too good to generalise: it is a property of this file's
aggregates, not production churn performance, uplift, or a causal
effect, and it does not transfer to retail/SaaS churn.** Tests
30/30 pass, coverage 83.95%. Full detail in
[Day 53](day-53-customer-churn-prediction/) →
[`outputs/insights_summary.md`](day-53-customer-churn-prediction/outputs/insights_summary.md).

Day 54 headline findings (Women's E-Commerce Clothing Reviews,
Kaggle `nicapotato` v1, 2018, CC0: Public Domain as granted by the
uploader over anonymised data from an unnamed retailer; downloaded
2026-12-31 via the AWS S3 mirror, raw 8,483,448 B, SHA-256
`bd93cc51…e36ee0` pinned, raw gitignored by exact path; **roadmap
deviation, deliberate** — UCI Online Retail has invoice lines only,
no review text or ratings, so this day uses public reviews; one
anonymised women's-clothing retailer, one undated snapshot uploaded
2018, self-selected reviewers, no review dates): 23,486 reviews,
text corpus 22,641 non-empty review bodies (845 empty excluded from
text analysis only), 4–5★ is 77.06% of the corpus (17,448/22,641)
and 82.24% of all rows are recommended, so every accuracy sits
beside its majority baseline. The original lexicon (101 positive /
102 negative words, negation/intensifier/diminisher rules, Review
Text only, no `recommend*` term, authored before validation and
never tuned against the labels) scores accuracy **0.858412 against
rating bands (n = 19,818; 1–2★ negative, 4–5★ positive, 3★ mixed
kept separate) — below the always-positive baseline 0.880412**,
with coverage 0.926834, covered accuracy 0.926176, macro-F1
0.680071 and balanced accuracy 0.614761; against Recommended IND
(n = 22,641) accuracy is 0.800627 vs always-recommend 0.818868
(macro-F1 0.636265). The informative figures are per-class:
negative precision 0.765351 but recall only 0.294515 — 48.2% of
1–2★ reviews read lexicon-positive (praise for fabric, low rating
for fit) — so the lexicon is a high-precision negative flag with a
published ceiling, not an accuracy headline, and sentiment is not
product quality. Ten joint TF-IDF/KMeans themes (k = 10 locked a
priori, seed 42; silhouette **0.010263** on a 4,000-review
subsample, k12 diagnostic 0.010638) overlap heavily and are
descriptive constructs with interpretive labels justified by top
terms + examples: largest is T1 "Tops: fabric and look,
mixed-to-negative" (n = 5,879, 26.0% of corpus, mean rating
3.808811, 17.09% rated 1–2★, 70.61% recommended) against T10
"Compliments received" (n = 731, mean 4.808482, 98.22%
recommended), with sizing talk split between T3 problem
(n = 3,273) and T7 true-to-size praise (n = 1,174, 92.8%
recommended). The worst priority theme × department cell
(n ≥ 100 only) is T1×Dresses (n = 652, 21.78% rated 1–2★, mean
3.622699, 64.72% recommended); the strongest is T10×Dresses
(n = 255, 99.22% recommended, mean 4.847059). Term contrast
(min df 100, counts beside every term) puts `cheap`,
`unflattering`, `disappointed`, `huge` and `returning` on the
negative side and `compliments` (959 vs 9 docs) and `versatile`
(534 vs 6) on the positive side, alongside product nouns with zero
negative-band documents that must be read with their counts.
**Caveats: themes describe these reviews only — not the clothing
market, not current products, not non-reviewing customers; the CC0
chain rests on the uploader's grant over an unnamed retailer's
anonymised data and mirror byte-identity to Kaggle v1 is unverified
beyond row/schema assertions and the pinned hash; nothing here is
causal and nothing estimates return rates, sales impact or churn;
not production.** Tests 33/33 pass, coverage 82.77%. Full detail in
[Day 54](day-54-ai-product-review-insights/) →
[`outputs/insights_summary.md`](day-54-ai-product-review-insights/outputs/insights_summary.md).

Day 55 headline findings (Jobicy public Jobs API,
`industry=data-science` "Data Science & Analytics", retrieved
2027-01-01, postings published 2026-12-25–2027-01-01; Job listings
data: Jobicy (https://jobicy.com) via its public Jobs API
(https://jobicy.com/jobs-rss-feed) — listings are a dated historical
snapshot and may be expired, check Jobicy for current status; terms
expressly permit storing, processing, redistributing and
AI-analysing listings to extract skills with Jobicy credited and
per-listing links to the original Jobicy URL, raw snapshot 670,245 B
SHA-256 pinned and gitignored by exact path by project choice, no
description text committed): the funnel is 72 at every stage
(S0 raw = S1 unique id = S2 universe = S3 skill denominator), yet
only 4 of 72 postings carry a Data Analyst title, 0 BI Analyst and
1 Analytics Engineer — so the honest headline is the **Analyst
family (n=11: Data Analyst 4 + BI Analyst 0 + Other Analyst 7)
contrasted with Data Scientist (n=10)**, with DA-only figures as
counts + Wilson intervals only (SQL and Dashboards & reporting
4 of 4, CI 51–100%; Python 2 of 4, CI 15–85%), never a bare
DA percentage. Universe skill mentions (frozen 30-skill lexicon,
description only, mention ≠ requirement): SQL 50/72 and Python
49/72 lead; in the Analyst family Dashboards & reporting and SQL
are each 9/11 while Python is only 3/11, against Data Scientist
Python/SQL 10/10 and Machine learning 7/10. Exactly **three**
differences clear the locked bar (both scopes n ≥ 10 and
non-overlapping Wilson 95% intervals): Dashboards & reporting
higher in the Analyst family in this snapshot, Python and Machine
learning higher in Data Scientist postings; every other skill,
including SQL and Statistics, is indistinguishable at this n.
Eligibility is multi-label (shares can sum >100%): eligible in USA
36/72, UK 12/72, Canada 7/72 — where applicants may be, not where
employers or jobs are. Senior+Director is 51/72 and entry-level
2/72, so this is senior, remote, holiday-week demand on one board,
not the analyst labour market. Salary is disclosed in 38/72
postings, all complete; the complete USD-yearly subset (n=26, no
currency conversion, no annualising) has median midpoint $166,185,
Q1 $126,250, Q3 $224,488 — disclosed-only, not a market salary
estimate, and Analyst-family/DS salary stats are suppressed below
n=8. Against the labelled illustrative early-career reference
profile (not Victor's CV, not any real person's skills), the top
Analyst-family gap skills are Data quality and Experimentation
(4/11 each), then Data modelling and Looker (3/11 each), while
Machine learning, R, Snowflake, AWS and Spark are 0/11 in the
family — this feed gives no analyst-family reason to learn ML
first. Known lexicon defect, documented and not retuned: universe
R 4/72 includes 3 "with R&D" false positives (1 true hit; family
R 0/11 unaffected). **Caveats: one board, one holiday week, remote
only, senior-heavy, small n with wide intervals; absence from this
feed ≠ closed; nothing here is a live vacancy list, a hiring
forecast, or career advice for a specific person.** Tests 28/28
pass, coverage 81.11%. Full detail in
[Day 55](day-55-data-analyst-job-market-intelligence/) →
[`outputs/insights_summary.md`](day-55-data-analyst-job-market-intelligence/outputs/insights_summary.md).

## Roadmap phases

| Phase | Days | Focus | Sectors |
|---|---|---|---|
| 1 | 01–15 | Data fundamentals + NLP | Crypto · Social media · Healthcare · Retail · Politics |
| 2 | 16–30 | Forecasting + ML + economics | Agriculture · Finance · Technology · Education · Transport |
| 3 | 31–45 | Domain analytics + risk | Climate · Hospitality · Housing · Energy · Cybersecurity |
| 4 | 46–60 | Product thinking + deployment | Public services · Manufacturing · E-commerce · Jobs · Sports |

## Standards (every day)

- **Problem first:** one decision-maker, one problem, 2–3 questions, stated in
  the README before any code.
- **Documented provenance:** data source, collection date, endpoint, row
  counts and licence/usage constraints in `data/README.md`.
- **Reproducible:** pinned `requirements.txt` (exact `==` versions verified
  in the build venv), `python3 src/data_pipeline.py --offline  # offline from committed data` →
  `python3 src/make_charts.py` → app runs from a clean checkout.
- **Validated:** at least one metric checked by hand, independently of the
  pipeline, and recorded in `data/README.md`.
- **At least two well-labelled visualisations** (title, axes with units,
  legend, source note) or a functional evaluation report.
- **Findings + one actionable recommendation** (analytical next step — never
  investment advice, never a price prediction).
- **Clean code:** modular `src/`, type hints + docstrings, `black` formatted
  and `ruff` clean, `mypy` clean (gradual typing; new days strict-by-default),
  offline smoke tests (`pytest`) passing with coverage measured
  (`--cov=src`, threshold in CI — see `CHANGELOG.md`).
- **No credentials, no private data, no huge raw files** committed.
  `.gitignore` excludes `.venv/`, `__pycache__/`, `.env`, `.env.*`, `*.pem`,
  `*.key`, `credentials*`, secrets — but does NOT ignore `data/` (small
  project datasets are part of the deliverable).
- **CI** (the single consolidated `.github/workflows/ci.yml`) runs lint,
  format, type-check, tests with coverage, orchestrator validation, and
  chart/notebook smoke on every push and pull request. Dependabot opens
  weekly pip updates. Pre-commit hooks (ruff, black, secret scan) run at
  commit time.

How the days are built: see [`docs/multi-agent-workflow.md`](docs/multi-agent-workflow.md)
— the 6-role workflow (researcher → planner → coder → tester → optimizer →
publisher/reviewer), its token-lean rules, and the Day 1 retrospective.

## How to run Day 1

```bash
cd day-01-crypto-market-intelligence
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python3 src/data_pipeline.py --offline  # no network; uses committed cache
python3 src/make_charts.py  # regenerate outputs/charts/*.png
streamlit run src/app.py        # dashboard at http://localhost:8501
pytest tests/ -q                # 14 offline tests
```

A live fetch (`python3 src/data_pipeline.py`) is 3 calls ≥5 s apart with a possible 60 s retry on 429.

Each later day follows the same layout (`README.md`, `requirements.txt`,
`.gitignore`, `LICENSE`, `research_brief.md`, `plan.md`, `data/`,
`notebooks/`, `src/`, `outputs/`, `screenshots/`, `tests/`).

## License

Code: MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor. Third-party CoinGecko data is **not** covered by the MIT licence; it is under separate CoinGecko terms — see `day-01-crypto-market-intelligence/data/README.md` (the redistribution question is unresolved; no legal certainty is claimed).
