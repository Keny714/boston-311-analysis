# Forecasting longer-running requests

At opening, predict whether administrative closure will take longer than the historical median for the request category. Medians were fixed on July 1, 2023 using observed closures before that day. Categories needed 30 such observations. These medians describe the available closed cases. Training starts after that calibration period and uses labels ascertainable before July 1, 2024. Testing covers July–December 2024, with sufficient follow-up to cross the applicable threshold. A request that stays open beyond its threshold counts as long. Two inconsistent closed cases with missing timestamps were excluded from eligibility.

Inputs are category, recorded neighborhood, weekday, season, opening hour and same-category arrivals from the prior seven days still open at the time. Backlog excludes simultaneous openings and older unresolved cases. Historical snapshots lack an edit log for category and location, so opening-time availability of their final recorded values is an assumption. No closure outcome, target deadline or demographic estimate is a predictor.

<!-- results:start -->
On July–December 2024 Lagan data (153,696 test requests), gradient boosting reached 0.797 ROC-AUC, 75.7% precision and 83.7% recall at a 0.50 cutoff. 60.7% of requests ran long, so flagging everything gives 60.7% precision and 100% recall.

Boosted/category-only ROC-AUC for Lagan — July–December 2024 0.797/0.686, 2025 0.792/0.668 (N=276,093), 2026 0.812/0.707 (N=191,706). Creatio 2026 category targets scored 0.573/0.493 (N=7,007). July–November rolling AUC was 0.585–0.638. Category coverage fell from 18.7% to 9.0%. Ranking gains were clearer in July–September, when baseline AUC fell below the boosted interval. In October–November it was inside. These intervals describe boosted AUC, not paired differences.

Employee Generated tickets account for 57.6% of midnight openings and 40.1% at 09:00. Opening hour may partly capture how tickets are created. This source mix alone cannot establish how much of the hour effect it explains.

### Primary Creatio evaluation

Category medians use at least 30 Creatio closures before April 2026 and remain fixed. Training expands from April using cases closed before each month or already past threshold. Coverage is the share of valid categorized openings with a calibrated median, before excluding deadlines beyond month-end or export. December is provisional and favors short thresholds. No summary includes that fold. Intervals use 500 opening-week bootstrap samples conditional on the fit. Few weeks make them imprecise. Lower Brier is better.

| Month | Train | Valid openings | Test | Median coverage | Long or miss rate | Category AUC | Boost AUC [95%] | Category Brier | Boost Brier |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-07 | 7264 | 13287 | 2338 | 18.7% | 63.3% | 0.494 | 0.616 [0.580, 0.655] | 0.234 | 0.227 |
| 2026-08 | 9795 | 15392 | 2318 | 16.1% | 63.9% | 0.558 | 0.599 [0.590, 0.612] | 0.229 | 0.228 |
| 2026-09 | 12263 | 15559 | 2321 | 16.1% | 58.9% | 0.527 | 0.585 [0.539, 0.636] | 0.244 | 0.245 |
| 2026-10 | 14755 | 17517 | 1832 | 11.2% | 67.0% | 0.583 | 0.590 [0.529, 0.637] | 0.219 | 0.231 |
| 2026-11 | 16738 | 19519 | 1608 | 9.0% | 66.7% | 0.620 | 0.638 [0.603, 0.660] | 0.217 | 0.212 |
| 2026-12 provisional | 18475 | 7902 | 597 | 9.6% | 66.3% | 0.676 | 0.715 [0.673, 0.715] | 0.210 | 0.197 |

#### Separate diagnostic — missed recorded SLA

The snapshot has no target history. We cannot verify whether target_close_date was assigned at opening or later edited. Neither the target date nor the assigned SLA window enters the predictors. Only valid targets elapsed before month-end and export count. A late close or a case still open beyond its target counts as a miss. Retrospective scores may reflect revised deadlines.

| Month | Train | Valid openings | Test | Median coverage | Long or miss rate | Category AUC | Boost AUC [95%] | Category Brier | Boost Brier |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-07 | 10616 | 13287 | 12504 | 18.7% | 25.2% | 0.828 | 0.842 [0.829, 0.854] | 0.123 | 0.125 |
| 2026-08 | 23840 | 15392 | 14186 | 16.1% | 23.1% | 0.846 | 0.865 [0.859, 0.871] | 0.110 | 0.110 |
| 2026-09 | 39188 | 15559 | 14485 | 16.1% | 20.6% | 0.816 | 0.846 [0.832, 0.865] | 0.111 | 0.106 |
| 2026-10 | 54813 | 17517 | 15080 | 11.2% | 28.2% | 0.596 | 0.717 [0.676, 0.772] | 0.323 | 0.170 |
| 2026-11 | 71637 | 19519 | 17287 | 9.0% | 22.7% | 0.842 | 0.822 [0.796, 0.846] | 0.121 | 0.124 |
| 2026-12 provisional | 90748 | 7902 | 5947 | 9.6% | 21.1% | 0.796 | 0.803 [0.795, 0.803] | 0.116 | 0.118 |

### Annual holdouts — pooled and mixed Creatio targets are diagnostics only

| Source | Year | First eligible opening | Last evaluated opening | Training N | Warmup N | Candidate N | Invalid or uncategorized | Short follow-up | Test N | Pooled-target N |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Creatio | 2026 | 2026-01-01 | 2026-12-13 | 3,170 | 0 | 104,149 | 61 | 96 | 103,992 | 96,985 |
| Lagan | 2025 | 2025-01-01 | 2025-12-31 | 468,948 | 0 | 276,093 | 0 | 0 | 276,093 | 4,821 |
| Lagan | 2026 | 2026-01-01 | 2026-11-08 | 745,142 | 0 | 191,730 | 0 | 24 | 191,706 | 3,577 |

| Source | Year | Subset | Test N | Long N | Category-only AUC | Boosted AUC |
| --- | --- | --- | --- | --- | --- | --- |
| Creatio | 2026 | Category-specific target | 7,007 | 3,897 | 0.493 | 0.573 |
| Creatio | 2026 | Diagnostic — All | 103,992 | 66,492 | 0.581 | 0.595 |
| Creatio | 2026 | Diagnostic — Excluding parking | 92,099 | 61,509 | 0.592 | 0.617 |
| Creatio | 2026 | Diagnostic — Parking only | 11,893 | 4,983 | 0.500 | 0.609 |
| Creatio | 2026 | Diagnostic — Pooled target | 96,985 | 62,595 | 0.579 | 0.595 |
| Creatio | 2026 | Diagnostic — Unseen categories | 81,322 | 49,764 | 0.500 | 0.540 |
| Creatio | 2026 | Diagnostic — Unseen non-parking | 69,429 | 44,781 | 0.500 | 0.562 |
| Creatio | 2026 | Diagnostic — Unseen parking | 11,893 | 4,983 | 0.500 | 0.609 |
| Lagan | 2025 | All | 276,093 | 166,118 | 0.668 | 0.792 |
| Lagan | 2025 | Category-specific target | 271,272 | 162,340 | 0.667 | 0.794 |
| Lagan | 2025 | Excluding parking | 215,461 | 118,181 | 0.647 | 0.783 |
| Lagan | 2025 | Parking only | 60,632 | 47,937 | 0.500 | 0.736 |
| Lagan | 2025 | Pooled target | 4,821 | 3,778 | 0.546 | 0.591 |
| Lagan | 2025 | Unseen categories | 1,449 | 1,343 | 0.500 | 0.597 |
| Lagan | 2025 | Unseen non-parking | 1,449 | 1,343 | 0.500 | 0.597 |
| Lagan | 2025 | Unseen parking | 0 | 0 | Unavailable | Unavailable |
| Lagan | 2026 | All | 191,706 | 128,925 | 0.707 | 0.812 |
| Lagan | 2026 | Category-specific target | 188,129 | 126,056 | 0.707 | 0.813 |
| Lagan | 2026 | Excluding parking | 139,083 | 83,492 | 0.657 | 0.797 |
| Lagan | 2026 | Parking only | 52,623 | 45,433 | 0.500 | 0.722 |
| Lagan | 2026 | Pooled target | 3,577 | 2,869 | 0.592 | 0.675 |
| Lagan | 2026 | Unseen categories | 20 | 17 | 0.500 | 0.314 |
| Lagan | 2026 | Unseen non-parking | 20 | 17 | 0.500 | 0.314 |
| Lagan | 2026 | Unseen parking | 0 | 0 | Unavailable | Unavailable |

These holdouts assess prediction and do not revise the neighborhood equity estimates.

[Calibration plot](later_calibration.png) · [Full metrics, including precision, recall and Brier score](later_holdout_metrics.csv)

The fitted models used 309,824 training requests. Parking subsets slice the same test predictions.

| Model | Test subset | Rows | Precision | Recall | AUC | 95% AUC interval | Average precision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Predict all long | All | 153,696 | 0.607 | 1.000 | 0.500 | 0.500 to 0.500 | 0.607 |
| Predict all long | Excluding parking | 122,030 | 0.581 | 1.000 | 0.500 | 0.500 to 0.500 | 0.581 |
| Predict all long | Parking only | 31,666 | 0.706 | 1.000 | 0.500 | 0.500 to 0.500 | 0.706 |
| Category only | All | 153,696 | 0.676 | 0.804 | 0.686 | 0.681 to 0.692 | 0.765 |
| Category only | Excluding parking | 122,030 | 0.663 | 0.742 | 0.691 | 0.682 to 0.701 | 0.766 |
| Category only | Parking only | 31,666 | 0.706 | 1.000 | 0.500 | 0.500 to 0.500 | 0.706 |
| Logistic regression | All | 153,696 | 0.710 | 0.830 | 0.717 | 0.711 to 0.723 | 0.772 |
| Logistic regression | Excluding parking | 122,030 | 0.712 | 0.778 | 0.745 | 0.736 to 0.754 | 0.798 |
| Logistic regression | Parking only | 31,666 | 0.706 | 0.994 | 0.516 | 0.492 to 0.539 | 0.722 |
| Gradient boosting | All | 153,696 | 0.757 | 0.837 | 0.797 | 0.791 to 0.802 | 0.846 |
| Gradient boosting | Excluding parking | 122,030 | 0.745 | 0.822 | 0.802 | 0.797 to 0.808 | 0.844 |
| Gradient boosting | Parking only | 31,666 | 0.793 | 0.884 | 0.745 | 0.720 to 0.770 | 0.851 |
<!-- results:end -->

The category-only baseline looks up the training-set long rate by category with an overall training-rate fallback. The constant baseline flags every request. ROC-AUC intervals use percentile bounds from 500 opening-week resamples. Calibration uses equal-count score deciles with ties in opening order. See [calibration](calibration.csv), [cutoff precision and recall](cutoffs.csv), [hour and source long rates](hour_source_diagnostic.csv), [neighborhood metrics](neighborhood_metrics.csv), and [permutation importance](permutation_importance.csv).

### Annual holdout design

For each source, the model uses the original opening-time features and fits only on earlier openings whose labels were already knowable at the split. Historical category medians use closures observed before calibration ends. Calibration ends July 2023 for Lagan and October 2025 for Creatio. The yearly holdouts start on January 1 for the displayed annual comparisons. Creatio calendar features use Boston local time and backlog uses elapsed time. Creatio categories use their own labels.

A category needs at least 30 historical closures to use its own historical median. Sparse or unseen categories use the source-wide historical median for the target, and an unseen category receives the overall training rate from the category-only baseline. Those fallback outcomes test a broader definition of long. The audit shows fallback usage. The performance table separates requests scored against their category median from those using the pooled median. The parking rows use Lagan Parking Enforcement or Creatio Illegal Parking, and the non-parking rows exclude that source-specific label.

Tests exclude missing categories, invalid opening or closure chronology, contradictory closure status, and openings whose target horizon extends past their export cutoff. The 2026 exports are partial. Calibration bins use equal-width probability intervals, with marker size varying by bin frequency. Future changes in classification or administrative practice can alter the scores.
