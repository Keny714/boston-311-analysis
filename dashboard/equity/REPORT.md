# Boston 311 neighborhood equity: methods and findings

## Question and scope

Do administrative closure times differ across Boston neighborhoods for comparable request categories? This analysis uses requests opened in 2023 and 2024, with at least 365 days of follow-up by the September 2026 source revision. The 2025/2026 data remain available for descriptive exploration, but the migration between systems and unequal vintage/coverage prevent silently extending this comparison to those years.

## Findings

<!-- results:start -->
146,641 requests across 23 neighborhoods and 3 categories, covering 24% of matched requests. Parking Enforcement accounts for 81.8% of the weight. The largest observed gap was 11.4 percentage points (East Boston 13.8%, West Roxbury 25.2%).

Cochran Q was 49.80 on 22 degrees of freedom and I-squared was 55.8%. The observed range exceeded the centered null distribution's 95th percentile of 5.2 points (median 3.5 points, empirical p=0.002). The paired East Boston to West Roxbury difference was 11.4 points (95% interval 8.0 to 14.4). This interval is unadjusted for selecting the largest observed gap.

Exploratory correlations with adjusted nonclosure were median household income approx 0.293 (p=0.174) and renter share -0.358 (p=0.094).

### All-category sensitivity

The source files contain 285 source/category labels. The mature mapped sample has 279 labels, with 145 meeting the diagnostic threshold of 30 requests in at least two neighborhoods and 16 meeting it in all 23. The fixed-effects model uses within-stratum overlap.

| Input records | Valid and mapped | Mature by day 30 | Valid passed SLA |
| --- | --- | --- | --- |
| 1,190,648 | 1,185,608 | 1,163,948 | 1,025,172 |

| Outcome | Scope | Requests fitted | Single-area rows dropped | Clusters | West minus East (pp) | 95% interval | BH q | Neighborhood contrasts with q < 0.05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| unclosed | All categories | 1,163,085 | 863 | 256 | +2.09 | -0.26 to +4.44 | 0.447 | 0 |
| unclosed | Excluding parking | 923,980 | 862 | 254 | +2.45 | -0.71 to +5.60 | 0.447 | 0 |
| missed sla | All categories | 1,024,474 | 698 | 220 | +4.26 | -0.29 to +8.82 | 0.317 | 0 |
| missed sla | Excluding parking | 780,059 | 697 | 218 | +5.55 | -0.77 to +11.86 | 0.255 | 2 |

BH correction runs separately within each outcome, scope and reference. City mean gives every neighborhood equal weight, including East Boston. Positive values mean more non-closure or missed deadlines. Intervals are pointwise. The recorded deadline may have changed after opening.

#### Against East Boston

**unclosed / All categories** (N=1,163,085). Surviving contrasts at q < 0.05 — none.

**unclosed / Excluding parking** (N=923,980). Surviving contrasts at q < 0.05 — none.

**missed sla / All categories** (N=1,024,474). Surviving contrasts at q < 0.05 — none.

**missed sla / Excluding parking** (N=780,059). Surviving contrasts at q < 0.05 — South Boston Waterfront, West End.

| Neighborhood | 30 days | 30 days without parking | SLA | SLA without parking |
| --- | --- | --- | --- | --- |
| Allston | 0.748068 | 0.446962 | 0.671911 | 0.254879 |
| Back Bay | 0.748068 | 0.446962 | 0.671911 | 0.254879 |
| Beacon Hill | 0.748068 | 0.529957 | 0.671911 | 0.307646 |
| Brighton | 0.748068 | 0.446962 | 0.671911 | 0.254879 |
| Charlestown | 0.620776 | 0.446962 | 0.317068 | 0.254879 |
| Chinatown | 0.748068 | 0.446962 | 0.671911 | 0.263701 |
| Dorchester | 0.867790 | 0.529957 | 0.877336 | 0.364853 |
| Downtown | 0.447473 | 0.446962 | 0.317068 | 0.239747 |
| Fenway | 0.447473 | 0.268984 | 0.347107 | 0.105027 |
| Hyde Park | 0.748068 | 0.529957 | 0.317068 | 0.105027 |
| Jamaica Plain | 0.703029 | 0.446962 | 0.317068 | 0.254879 |
| Longwood | 0.703029 | 0.446962 | 0.671911 | 0.133811 |
| Mattapan | 0.748068 | 0.529957 | 0.662920 | 0.254879 |
| Mission Hill | 0.748068 | 0.866450 | 0.671911 | 0.307646 |
| North End | 0.748068 | 0.529957 | 0.671911 | 0.276288 |
| Roslindale | 0.748068 | 0.529957 | 0.589182 | 0.263701 |
| Roxbury | 0.819545 | 0.978505 | 0.671911 | 0.381759 |
| South Boston | 0.748068 | 0.446962 | 0.671911 | 0.254879 |
| South Boston Waterfront | 0.748068 | 0.268984 | 0.842219 | 0.005296 |
| South End | 0.748068 | 0.514386 | 0.671911 | 0.307646 |
| West End | 0.447473 | 0.268984 | 0.317068 | 0.038684 |
| West Roxbury | 0.447473 | 0.446962 | 0.317068 | 0.254879 |

| Outcome | Scope | Neighborhood | Local N | Reference N | Gap (pp) | 95% interval | q |
| --- | --- | --- | --- | --- | --- | --- | --- |
| missed_sla | Excluding parking | South Boston Waterfront | 5202 | 48356 | +11.08 | +5.23 to +16.92 | 0.005296 |
| missed_sla | Excluding parking | West End | 4478 | 48356 | +14.09 | +4.68 to +23.50 | 0.038684 |

#### Against Equal-area city mean

**unclosed / All categories** (N=1,163,085). Surviving contrasts at q < 0.05 — none.

**unclosed / Excluding parking** (N=923,980). Surviving contrasts at q < 0.05 — Roxbury.

**missed sla / All categories** (N=1,024,474). Surviving contrasts at q < 0.05 — Dorchester, Downtown, Fenway, West End.

**missed sla / Excluding parking** (N=780,059). Surviving contrasts at q < 0.05 — Dorchester, Fenway, Mission Hill, Roxbury, West End.

| Neighborhood | 30 days | 30 days without parking | SLA | SLA without parking |
| --- | --- | --- | --- | --- |
| Allston | 0.359418 | 0.431370 | 0.559352 | 0.671763 |
| Back Bay | 0.496439 | 0.457693 | 0.749126 | 0.751131 |
| Beacon Hill | 0.584146 | 0.359850 | 0.532462 | 0.139197 |
| Brighton | 0.359418 | 0.431370 | 0.559352 | 0.767467 |
| Charlestown | 0.347213 | 0.666267 | 0.101709 | 0.475802 |
| Chinatown | 0.986934 | 0.775390 | 0.749126 | 0.972186 |
| Dorchester | 0.218766 | 0.180254 | 0.008730 | 0.002117 |
| Downtown | 0.206705 | 0.359850 | 0.010452 | 0.131616 |
| East Boston | 0.496439 | 0.326925 | 0.559352 | 0.144982 |
| Fenway | 0.074565 | 0.180254 | 0.008730 | 0.004346 |
| Hyde Park | 0.496439 | 0.326925 | 0.749126 | 0.364003 |
| Jamaica Plain | 0.889030 | 0.406467 | 0.341645 | 0.767467 |
| Longwood | 0.359418 | 0.306770 | 0.984674 | 0.051022 |
| Mattapan | 0.496439 | 0.306770 | 0.749126 | 0.131616 |
| Mission Hill | 0.218766 | 0.061748 | 0.492895 | 0.000374 |
| North End | 0.497667 | 0.268279 | 0.492895 | 0.201037 |
| Roslindale | 0.546974 | 0.180254 | 0.749126 | 0.133596 |
| Roxbury | 0.218766 | 0.013954 | 0.553456 | 0.000334 |
| South Boston | 0.347213 | 0.927761 | 0.153044 | 0.051022 |
| South Boston Waterfront | 0.810365 | 0.228091 | 0.749126 | 0.051022 |
| South End | 0.810365 | 0.703534 | 0.677761 | 0.214554 |
| West End | 0.074565 | 0.061748 | 0.008730 | 0.001002 |
| West Roxbury | 0.496439 | 0.956299 | 0.507680 | 0.982200 |

| Outcome | Scope | Neighborhood | Local N | Reference N | Gap (pp) | 95% interval | q |
| --- | --- | --- | --- | --- | --- | --- | --- |
| unclosed | Excluding parking | Roxbury | 81109 | 923980 | -2.45 | -3.83 to -1.06 | 0.013954 |
| missed_sla | All categories | Dorchester | 156251 | 1024474 | -2.18 | -3.46 to -0.90 | 0.008730 |
| missed_sla | All categories | Downtown | 26922 | 1024474 | +3.91 | +1.47 to +6.36 | 0.010452 |
| missed_sla | All categories | Fenway | 25029 | 1024474 | +2.73 | +1.21 to +4.25 | 0.008730 |
| missed_sla | All categories | West End | 6769 | 1024474 | +6.70 | +2.70 to +10.71 | 0.008730 |
| missed_sla | Excluding parking | Dorchester | 125033 | 780059 | -2.85 | -4.41 to -1.30 | 0.002117 |
| missed_sla | Excluding parking | Fenway | 18997 | 780059 | +2.91 | +1.20 to +4.62 | 0.004346 |
| missed_sla | Excluding parking | Mission Hill | 14065 | 780059 | -2.11 | -3.10 to -1.13 | 0.000374 |
| missed_sla | Excluding parking | Roxbury | 62761 | 780059 | -2.78 | -4.01 to -1.54 | 0.000334 |
| missed_sla | Excluding parking | West End | 4478 | 780059 | +8.56 | +4.23 to +12.89 | 0.001002 |

[City contrasts with intervals](city_effects.csv) · [East Boston contrasts with intervals](all_category_effects.csv). Changing the reference changes the hypothesis. Significance in one specification alone does not establish a difference between specifications.

### How dependent are the missed-deadline findings on request mix?

The main analysis tests 8 model/reference families without an across-family adjustment. These are exploratory checks. We retain eligible elapsed targets, exclude parking and drop single-area strata in every refit. We remove each source/category pair separately, then jointly remove the two that most reduce each estimate. This selection is descriptive.

| System | Area | Reference | Local N | Fit N | Gap (pp) | 95% interval |
| --- | --- | --- | --- | --- | --- | --- |
| Creatio | South Boston Waterfront | East Boston | 608 | 92864 | +5.99 | -2.22 to +14.21 |
| Creatio | West End | East Boston | 557 | 92864 | +1.47 | -3.18 to +6.12 |
| Creatio | South Boston Waterfront | City mean | 608 | 92864 | +3.01 | -4.30 to +10.32 |
| Creatio | West End | City mean | 557 | 92864 | -1.52 | -5.27 to +2.24 |
| Lagan | South Boston Waterfront | East Boston | 4594 | 687195 | +11.76 | +5.33 to +18.20 |
| Lagan | West End | East Boston | 3921 | 687195 | +15.87 | +5.70 to +26.05 |
| Lagan | South Boston Waterfront | City mean | 4594 | 687195 | +5.89 | +0.97 to +10.80 |
| Lagan | West End | City mean | 3921 | 687195 | +10.00 | +5.48 to +14.51 |

| Area | Reference | Omitted | Fit N | Original pp | Refit pp | Change pp |
| --- | --- | --- | --- | --- | --- | --- |
| South Boston Waterfront | City mean | Lagan / Traffic Signal Inspection | 763439 | +5.54 | +4.22 | -1.32 |
| South Boston Waterfront | City mean | Lagan / Pick up Dead Animal | 752820 | +5.54 | +4.74 | -0.80 |
| South Boston Waterfront | City mean | Lagan / Request for Pothole Repair | 738174 | +5.54 | +6.72 | +1.18 |
| South Boston Waterfront | City mean | Joint / Lagan / Traffic Signal Inspection + Lagan / Pick up Dead Animal | 736200 | +5.54 | +3.24 | -2.31 |
| South Boston Waterfront | East Boston | Lagan / Request for Pothole Repair | 738174 | +11.08 | +8.98 | -2.10 |
| South Boston Waterfront | East Boston | Lagan / Traffic Signal Inspection | 763439 | +11.08 | +9.73 | -1.34 |
| South Boston Waterfront | East Boston | Lagan / Improper Storage of Trash (Barrels) | 709114 | +11.08 | +11.73 | +0.65 |
| South Boston Waterfront | East Boston | Joint / Lagan / Request for Pothole Repair + Lagan / Traffic Signal Inspection | 721554 | +11.08 | +7.63 | -3.45 |
| West End | City mean | Lagan / Requests for Street Cleaning | 703866 | +8.56 | +7.12 | -1.44 |
| West End | City mean | Lagan / Request for Pothole Repair | 738174 | +8.56 | +7.22 | -1.34 |
| West End | City mean | Lagan / Tree Maintenance Requests | 760385 | +8.56 | +9.10 | +0.55 |
| West End | City mean | Joint / Lagan / Requests for Street Cleaning + Lagan / Request for Pothole Repair | 661981 | +8.56 | +5.29 | -3.27 |
| West End | East Boston | Lagan / Request for Pothole Repair | 738174 | +14.09 | +9.48 | -4.62 |
| West End | East Boston | Lagan / Requests for Street Cleaning | 703866 | +14.09 | +12.43 | -1.66 |
| West End | East Boston | Lagan / Tree Maintenance Requests | 760385 | +14.09 | +14.78 | +0.69 |
| West End | East Boston | Joint / Lagan / Request for Pothole Repair + Lagan / Requests for Street Cleaning | 661981 | +14.09 | +6.87 | -7.22 |

The strongest individual reductions against East Boston come from Lagan pothole reports. The two leading categories explain part of each gap, especially in West End. Both source-specific contrasts are larger in Lagan. Both Creatio intervals include zero. Pooling can obscure those differences. [All deletion and source fits](sla_robustness.csv)

Both estimates point in the headline direction, with West Roxbury slower than East Boston. Both broad fits give a much smaller gap and both intervals include zero. The restricted headline does not generalize to all request categories. The missed-SLA estimates use different denominators and target times.

### Time to administrative closure

The selected legacy curves include 49,615 requests, with 3,954 right-censored. They are unadjusted within category and do not revise the matched-category headline.

| Category | Neighborhood | Requests | Right-censored | Open at day 30 |
| --- | --- | --- | --- | --- |
| Parking Enforcement | East Boston | 12,722 | 1,361 | 12.7% |
| Parking Enforcement | West Roxbury | 1,657 | 292 | 22.7% |
| Parking Enforcement | Dorchester | 15,262 | 1,806 | 13.8% |
| Requests for Street Cleaning | East Boston | 2,903 | 65 | 2.5% |
| Requests for Street Cleaning | West Roxbury | 937 | 44 | 5.1% |
| Requests for Street Cleaning | Dorchester | 8,322 | 355 | 4.7% |
| Improper Storage of Trash (Barrels) | East Boston | 2,806 | 5 | 0.2% |
| Improper Storage of Trash (Barrels) | West Roxbury | 414 | 3 | 0.7% |
| Improper Storage of Trash (Barrels) | Dorchester | 4,592 | 23 | 0.9% |

[Kaplan–Meier curves](survival_curves.png) · [All fixed-effects estimates](all_category_effects.csv)

| Category | Year | Weight |
| --- | --- | --- |
| Parking Enforcement | 2023 | 0.387279 |
| Parking Enforcement | 2024 | 0.430255 |
| Request for Pothole Repair | 2023 | 0.080421 |
| Request for Pothole Repair | 2024 | 0.072354 |
| Traffic Signal Inspection | 2024 | 0.029692 |

| Neighborhood | 30-day nonclosure | 95% lower | 95% upper |
| --- | --- | --- | --- |
| East Boston | 13.80% | 10.64% | 17.57% |
| Allston | 13.92% | 11.05% | 17.21% |
| South Boston Waterfront | 14.57% | 11.90% | 17.55% |
| Dorchester | 16.24% | 13.30% | 19.33% |
| South Boston | 16.31% | 13.61% | 18.90% |
| Brighton | 17.04% | 14.04% | 19.89% |
| Mission Hill | 17.06% | 13.24% | 20.97% |
| Fenway | 18.07% | 14.92% | 21.58% |
| Roxbury | 18.65% | 14.93% | 22.33% |
| North End | 18.80% | 15.83% | 22.48% |
| Chinatown | 19.20% | 15.44% | 23.36% |
| Mattapan | 19.28% | 15.50% | 23.24% |
| Hyde Park | 19.32% | 15.23% | 24.06% |
| South End | 19.71% | 16.30% | 23.24% |
| Jamaica Plain | 19.87% | 16.18% | 24.21% |
| Charlestown | 20.04% | 16.50% | 23.99% |
| Beacon Hill | 20.20% | 16.56% | 23.53% |
| Longwood | 20.32% | 16.15% | 24.76% |
| Back Bay | 20.78% | 17.02% | 24.46% |
| Roslindale | 21.26% | 17.34% | 25.10% |
| Downtown | 21.92% | 18.13% | 25.72% |
| West End | 22.68% | 18.78% | 26.74% |
| West Roxbury | 25.24% | 20.18% | 29.74% |
<!-- results:end -->

Recommendation. Review parking enforcement closure codes against field visits.

## Geographic join

Use the City's 2020 Census block-group and block-group-approximated neighborhood polygons, both in EPSG:2249. Assign each block group to the neighborhood with the largest intersection only when >=99% of its projected area lies within that neighborhood. Join ACS via the 12-digit block-group GEOID, preserving leading zeros. All required estimates matched.

Project request longitude/latitude from EPSG:4326 to EPSG:2249 and intersect points with the same neighborhood polygons. Exclude points on multiple neighborhood boundaries, missing/invalid coordinates, and locations outside the polygons. Preserve the original neighborhood labels in raw data. This intentionally changes geography: geographic neighborhood assignments are not assumed identical to the published 311 labels, which combine several areas. Census neighborhood shapes are approximations.

## ACS estimates

Use the 2020-2024 ACS five-year Detailed Table bulk files. The API now requires a key, so use public per-table files. B01003 supplies population; B25003 supplies occupied and renter-occupied households. Renter share is the sum of renter households divided by the sum of occupied households, not an average of block-group percentages.

B19001 supplies household income bands in 2024 dollars. Sum each band across block groups, locate the 50th percentile, and linearly interpolate within the containing band. This is an approximate median based on a uniform distribution within that band. It is not the Census's published median estimator, and block-group medians are never averaged. A median in the open upper band is left unavailable, with its band lower bound retained.

Raw margins of error are preserved. Population and household count MOEs are approximated by the root sum of squared block-group MOEs, ignoring covariance. Income and renter-share sampling uncertainty is not propagated into correlations, so these are exploratory point-estimate associations. The period overlaps 2023/2024 but is not a contemporaneous single-year measurement, and it must not be treated as a feature available in 2023 for prediction.

## Comparable outcomes and common support

The outcome is time to administrative closure, not verified physical problem resolution. Keep requests without closure timestamps. At 30 and 365 days, any request closed later or still without a closure timestamp is classified as not closed by that horizon. Duration is capped at 8,760 hours (365 days); a request unclosed at that horizon contributes 8,760 hours to the restricted mean. This avoids the selection bias of analyzing closed requests alone. It assumes a nonblank closure timestamp accurately reflects the closure event. Records with Closed status and no timestamp are excluded and counted. Legacy timestamps are naive wall clock values; daylight-saving and source timezone details remain a limitation.

Include neighborhoods with >=1,000 geographically matched cohort requests. Require at least 30 requests in every neighborhood for a category-year cell to enter the common comparison. Weights are the pooled request shares across retained category-year cells. Each neighborhood receives these same weights. Compute weighted cell means, nonclosure shares at 30 days, and nonclosure shares at 365 days. The main estimates therefore adjust category and opening-year mix, but not all severity, seasonal, department, or reporting differences.

Cochran Q uses inverse variances from the bootstrap standard errors. The null range centers the joint draws by neighborhood and preserves shared opening-week effects. I-squared summarizes Q on the conventional scale. Shared week effects make the bootstrap preferable to a naive chi-squared reference.

Percentile 95% uncertainty intervals use 500 shared opening-week bootstrap resamples within each opening year (seed 311), preserving cross-neighborhood week shocks and holding the observed standardization weights fixed. Intervals condition on this category set, geographic assignment, and observed records; they do not measure unreported need, geography error, missing data mechanisms, or ACS uncertainty. Weeks spanning a year boundary are treated within their opening-year cohort. Serial dependence beyond a week may remain.

Within each retained category-year, compare a neighborhood with other matched neighborhoods using a two-sided Mann-Whitney test, requiring >=100 records on each side. Rank-biserial effect = 2U/(n1*n2)-1; positive values mean longer capped durations in the focal neighborhood. Ties at the 365-day horizon remain ties. Apply Benjamini-Hochberg correction across all tests. These tests concern distributions, not necessarily differences in medians, and request-level p-values do not account for repeated reporters, spatial clustering, or temporal clustering. Use effect sizes and context rather than significance alone.

The alternative equal-cell weighting file changes the target request mix; it is a sensitivity analysis, not another estimate of the same pooled-mix quantity. No model performance or predictive claims are made here.

## Sources

- [Boston Census block-group neighborhoods](https://data.boston.gov/dataset/census-2020-block-group-neighborhoods)
- [Boston Census block groups](https://data.boston.gov/dataset/census-2020-block-groups)
- [ACS Summary File documentation](https://www.census.gov/programs-surveys/acs/data/summary-file.html)
- [2024 ACS five-year bulk tables](https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/)
- [Boston 311 catalog](https://data.boston.gov/dataset/311-service-requests)

## Reproduction

Install the pinned dependencies from requirements.txt, including Shapely and pyproj. Run python src/rebuild.py from the project folder to build from local snapshots, or add --download for a fresh clone. The rebuild uses a separate output directory. Hashes and source URLs are in `data/raw/geography_acs_manifest.json`. Downloaded snapshots are unchanged. `data/processed/` holds the crosswalk, ACS block-group and neighborhood tables, and analytical cohort. `dashboard/equity/` holds audits, estimates, tests, correlations, and charts. Derived results are rebuilt from snapshots independently of the PostgreSQL tables.

### Sensitivity specification

The additional analysis pools eligible requests across both systems and all snapshot years. It uses a linear probability model with neighborhood indicators, East Boston as the reference, and fixed effects for source system × recorded category × opening month. Frequency weights on neighborhood/stratum cells reproduce the request-level fit. Strata need at least two represented neighborhoods for their requests to identify a contrast. The category coverage threshold is a descriptive diagnostic. It is not a filter in the regression. Error estimates use a finite-sample corrected sandwich clustered by the source/category pair. Reported intervals are pointwise and the Benjamini–Hochberg correction is applied across neighborhoods within each outcome and specification. The reference was chosen for comparability with the headline and supports exploratory contrasts. [Cluster covariance](https://www.statsmodels.org/dev/generated/statsmodels.stats.sandwich_covariance.cov_cluster.html)

The source-specific cutoff is the latest recorded opening or close in each file. The nonclosure model requires a full 30 days. The missed-SLA model requires a nonmissing target at or after opening and no later than the cutoff. It counts a late close or an open case past its target. Both models exclude cases with invalid opening times, negative durations, closed status without a close timestamp, missing categories, or coordinates that cannot be assigned to exactly one Census neighborhood. Migration duplicates may remain. The parking-excluded versions omit Lagan Parking Enforcement and Creatio Illegal Parking. The two categories stay distinct in the model.

The curves show the largest legacy categories in the headline years for East Boston, West Roxbury and Dorchester. They include usable mapped requests in those category/neighborhood pairs and censor cases without a close at the file cutoff. The curves assume censoring does not systematically depend on unobserved closure time within each displayed group. The figure displays early follow-up and remains descriptive. [Kaplan–Meier estimator](https://www.statsmodels.org/stable/generated/statsmodels.duration.survfunc.SurvfuncRight.html)
