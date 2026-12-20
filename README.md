# Boston 311 | Service equity and forecasting

Do comparable service requests stay open longer in some Boston neighborhoods, and can staff anticipate delays when a ticket arrives?

[Live dashboard](https://Keny714.github.io/boston-311-analysis/) · [Offline dashboard](docs/index.html) · [Equity methods](dashboard/equity/REPORT.md) · [Forecast evaluation](dashboard/forecast/REPORT.md)

![Boston service requests, neighborhood map and adjusted gaps](dashboard/preview-1440.png)

## Three findings

<!-- results:start -->
1. **The largest gap depends on request mix.** 146,641 requests across 23 neighborhoods and 3 categories, covering 24% of matched requests. Parking Enforcement accounts for 81.8% of the weight. The largest observed gap was 11.4 percentage points (East Boston 13.8%, West Roxbury 25.2%). Across all categories, West Roxbury minus East Boston was +2.1 percentage points (95% interval -0.3 to +4.4, N=1,163,085). Excluding parking gave +2.4 percentage points (95% interval -0.7 to +5.6, N=923,980).

2. **Missed deadlines warrant review.** South Boston Waterfront and West End had higher missed-deadline rates than East Boston after excluding parking and correcting within that model. Results are exploratory because we tested several specifications without correcting across them.

3. **Forecasts transfer unevenly.** Boosted/category-only ROC-AUC for Lagan — July–December 2024 0.797/0.686, 2025 0.792/0.668 (N=276,093), 2026 0.812/0.707 (N=191,706). Creatio 2026 category targets scored 0.573/0.493 (N=7,007). July–November rolling AUC was 0.585–0.638. Category coverage fell from 18.7% to 9.0%. Ranking gains were clearer in July–September, when baseline AUC fell below the boosted interval. In October–November it was inside. These intervals describe boosted AUC, not paired differences.

<details><summary>Source coverage and original forecast</summary>

The five source exports contain 1,190,648 records. The busiest opening months were 2023-08 (33,585) and 2024-08 (30,713).

Among all requests in each cohort, the share with a recorded close within 30 days was 86.7% in 2023 and 77.3% in 2024. The share without a close date was 6.1% in 2023 and 16.3% in 2024. Closed-only medians can be biased when missing closure dates differ by cohort.

On July–December 2024 Lagan data (153,696 test requests), gradient boosting reached 0.797 ROC-AUC, 75.7% precision and 83.7% recall at a 0.50 cutoff. 60.7% of requests ran long, so flagging everything gives 60.7% precision and 100% recall.

</details>
<!-- results:end -->

Python reads the saved CSV snapshots to compute the charts, equity estimates and forecast. PostgreSQL holds the raw load, cleaning audit and quality checks.

## Pipeline

~~~mermaid
flowchart LR
 A[Boston 311 CSV snapshots] --> B[PostgreSQL raw and clean tables]
 A --> C[Opening-time features and temporal holdout]
 A --> D[Requests assigned to Census neighborhoods]
 E[ACS block groups and City polygons] --> D
 C --> F[Forecast evaluation]
 D --> G[Adjusted comparisons and dashboard]
 A --> G
~~~

## Rebuild

Use Python 3.12 and install all dependencies, including Shapely and pyproj, from requirements.txt.

~~~powershell
py -3.12 -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt pytest
.venv/Scripts/python src/rebuild.py
~~~

The default build creates build/boston311/docs/index.html. Use --out PATH for a different build location. Existing local snapshots are copied into the build directory. In a fresh clone, append --download to fetch missing inputs from the public catalogs. Downloaded data can differ from the saved snapshots if the city revises records. Pushes and pull requests run unit tests. A separate workflow rebuilds and validates public snapshots monthly and can also be run manually. Run tests with python -m pytest -q and validate the default build with python build/boston311/src/validate_outputs.py using the virtual environment. On Windows, tasks.ps1 exposes setup, rebuild, validate and test. The Python build does not need a PostgreSQL login.

For a database reproduction, create an empty database with 001 or use an existing empty database. From the project root run scripts 002 through 007 with psql, ON_ERROR_STOP enabled, in numerical order. Database scripts 002, 003, 005 and 006 create tables once. 004 and 007 print audit results. Raw CSV paths in the loaders are relative to the repository root.

## Limitations and sources

See [data attribution](CITATION.md) and the [MIT license](LICENSE).

[City of Boston 311 service requests](https://data.boston.gov/dataset/311-service-requests) · [ACS five-year detailed tables](https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/) · [Boston Census neighborhood geography](https://data.boston.gov/dataset/census-2020-block-group-neighborhoods).

See [snapshot inventory](data/raw/README.md) and [geographic methods](dashboard/equity/REPORT.md). Requests reflect reporting behavior. Administrative closure is a proxy for service delivery. Closed-only medians have unequal follow-up. ACS values describe areas and have sampling error. Source classifications may change after opening, and duplicate reports of the same incident may occur. The files under dashboard summarize the historical snapshot. Live sources can revise past cases.


Combined 2025 and 2026 neighborhood views aggregate the eligible legacy and new-system observed and expected counts. Expected counts are calculated within each system, category and opening month. The combined views inherit each source-specific eligibility rule and follow-up cutoff. Migration duplicates across systems have not been reconciled.

### Optional SQL analysis

Run `python src/sqlite_report.py` once to create `build/requests.sqlite` and run [five queries](sql/portfolio.sql). This separate extract uses valid categorized requests and reported neighborhoods. The explorer includes all raw records. Rebuild does not require SQLite.

## What I would do next

Compare administrative closure with field visits, request a history of deadline edits and evaluate the forecast prospectively as newer categories accumulate enough closures.
