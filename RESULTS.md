# Results

Real data only: AbuseIPDB-based daily worst-offender IPv4 lists, 2 Nov 2022 to 1 Dec 2026 (1,491 days, 1,490 daily lists, one missing day carried forward; see `ASSUMPTIONS.md`). Nothing here measures wrongful blocking: the lists carry no labels for innocent users. Each table sets our number beside what the paper reports.

## Part A. Predicting which addresses get listed (P07's setup, P11's baselines)

Mean of 9 runs (March 2023, 2024, 2025 x 3 rolling iterations). Accuracy and F1 are support-weighted, as P07's recall equals its accuracy. "Caught" = share of addresses first listed in the test days that the method flagged. Paper columns: P07 Tables II to IV (PDF pages 5 and 6); P11 has no like-for-like figure. A selection of rows is shown; every row is in `outputs/tableA1.csv`.

| Method | Setting | Accuracy: P07 / ours | F1: P07 / ours | List size: P07 / ours | Caught (new only) |
| --- | --- | --- | --- | --- | --- |
| Octet-SVM | linear | 0.879 / 0.707 | 0.860 / 0.7066 | 4,160,619,776 / 1,239,307,406 | 0.7125 |
| Ex-Octet-SVM | linear | 0.879 / 0.7183 | 0.846 / 0.7181 | 4,261,412,864 / 1,190,822,855 | 0.7124 |
| Bits-SVM (A/B/C) | linear | 0.891 / 0.901 / 0.754 (cA / cB / cC) / 0.6136 | 0.866 / 0.860 / 0.766 / 0.6135 | 3,363,706,368 (ensemble) / 1,475,410,050 | 0.6204 |
| Octet-SVM | rbf, 10,000 training addresses | - / 0.7409 | - / 0.7407 | - / not computed | 0.6957 |
| Bits-SVM (A/B/C) | rbf, 10,000 training addresses | - / 0.6695 | - / 0.6692 | - / not computed | 0.6074 |
| GMM-50 | alpha = mean density over training addresses | 0.902 / 0.5483 | 0.903 / 0.4375 | 829,802 / 59,552,597 | 0.1036 |
| GMM-150 | alpha = mean density over training addresses | 0.908 / 0.5136 | 0.916 / 0.3627 | 279,589 / 43,947 | 0.0012 |
| Rule BL | /24 with at least 1 listed | 0.979 / 0.9596 | 0.979 / 0.9595 | 44,196,608 / 11,507,513 | 0.3826 |
| Rule BL | /24 with at least 5 listed | 0.508 / 0.6318 | 0.450 / 0.569 | 990,976 / 348,985 | 0.1798 |
| Rule BL | /24 with at least 50 listed | 0.437 / 0.5486 | 0.333 / 0.43 | 58,624 / 17,692 | 0.0408 |
| Historical | full history to train end | - / 0.9567 | - / 0.9565 | - / 631,015 | 0.3817 |
| Relevance decay | full history to train end, threshold 0.1 | - / 0.9539 | - / 0.9537 | - / 247,522 | 0.3463 |
| Relevance decay | full history to train end, threshold 0.5 | - / 0.9494 | - / 0.9491 | - / 134,704 | 0.2844 |
| Relevance decay | full history to train end, threshold 1.0 | - / 0.865 | - / 0.862 | - / 47,154 | 0.0 |
| Historical | 7-day slice | - / 0.9312 | - / 0.9306 | - / 73,432 | 0.0 |
| Relevance decay | 7-day slice, threshold 0.1 | - / 0.9312 | - / 0.9306 | - / 73,432 | 0.0 |
| Relevance decay | 7-day slice, threshold 0.5 | - / 0.9312 | - / 0.9306 | - / 73,432 | 0.0 |
| Relevance decay | 7-day slice, threshold 1.0 | - / 0.865 | - / 0.862 | - / 47,154 | 0.0 |

![Methods against P07 and new addresses caught](outputs/figA1_methods.png)

![Relevance decay sweep](outputs/figA2_decay_sweep.png)

## Part B. How long addresses stay listed, and how often they come back

Ours is shown at gap tolerance 0 / 1 / 2 days (how many unlisted days are ignored when joining episodes): one-day gaps are mostly list flicker, so the choice matters.

| Paper | Measure | Paper reports | Ours (0 / 1 / 2) |
| --- | --- | --- | --- |
| P01 | Share of listed addresses removed within 2 days | 42% (p.4, 6), 151 lists, 83 days | 58.1% / 36.6% / 32.6% |
| P01 | Mean days on list | 9 days on average (p.4, 6) | 6.3 d / 10.6 d / 12.7 d |
| P10 | Removed addresses listed again within about two months (60 days) | 40% re-indexed in the same list within the two months (p.7) | removed 2024: 72.8% / 56.9% / 48.3%; removed 2025: 73.4% / 50.9% / 45.2% |
| P11 | Removed addresses listed again on the same list | 29.3% of listed addresses (p.3), Jan-Nov 2016 | 59.0% / 43.4% / 39.7% |
| P11 | Share of re-listings that come within 30 days | about 91% (p.3) | removed 2023: 97.1% / 94.9% / 92.5%; removed 2024: 93.8% / 87.8% / 83.3%; removed 2025: 94.2% / 85.4% / 81.9% |
| P11 | Mean days to re-listing | 9 days on average (p.3) | removed 2023: 6.0 d / 9.8 d / 13.4 d; removed 2024: 10.0 d / 18.5 d / 24.6 d; removed 2025: 8.0 d / 18.8 d / 22.7 d |
| P08 | Addresses with 2 or more listing periods (repeat offenders) | 63.0% (p.6), 22 lists over ten years | 58.5% / 42.8% / 39.1% |
| P08 | Repeat addresses whose mean time off the list exceeds 100 weeks | most addresses (p.9) | 0.8% |
| P10 | First-week addresses on the list in under half of the following 55 days | 43% of IPs stay on under half the crawls (p.5, 7) | 2022-23: 62.0%; 2023-24: 48.4%; 2024-25: 47.5%; 2025-26: 55.9% |
| P10 | First-week addresses never removed in the following 55 days | 30% (p.7) | 2022-23: 8.6%; 2023-24: 19.4%; 2024-25: 28.0%; 2025-26: 21.4% |
| P09 | Unique addresses listed, 1 Dec to 20 Jul | 1,572 (PA Analyst) to 361,004 (DShield) per scan feed (p.5) | 2022-23: 310,984; 2023-24: 232,078; 2024-25: 967,398; 2025-26: 486,265 |

![Time on list](outputs/figB1_time_on_list.png)

## Part C. What every paper reports

`outputs/reported_results.csv`: 19 rows, page references, arithmetic checks.

## Read before using

- Our resolution is one day; P01 and P10 crawl every 8 hours.
- One list family, not the 22 to 2,093 lists of the papers; windows differ (P08: ten years, P11: ten months).
- History methods score high on accuracy partly by construction: the random benign addresses were never listed, so a history rule never flags them. The "Caught (new only)" column is the one that separates the methods.
- Benign addresses for Part A are random never-listed routable addresses, not popular sites as in P07, so the two sets of accuracies are not the same test.
