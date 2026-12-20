# Raw data inventory

Retrieved 2026-12-13 from the City of Boston Analyze Boston CKAN catalog. The CSV snapshots below are stored as downloaded and are excluded from Git by the project `.gitignore`.

| Open year | File | Official resource ID | Catalog last modified | Bytes | Rows | SHA-256 |
|---|---|---|---|---:|---:|---|
| 2023 | `lagan_311_open_data_2023_rvsd3.csv` | `e6013a93-1321-4f2a-bf91-8d8a02f1e62f` | 2026-09-18 | 184129946 | 307791 | `9F647C5DDB20D161C0F04D56985EAE597B367FA8D8E0CCC8CA133F68ED34212B` |
| 2024 | `lagan_311_open_data_2024_rvsd3.csv` | `dff4d804-5031-443a-8409-8344efd0e5c8` | 2026-09-18 | 182147317 | 306756 | `A3F80F43CC03E00A87FCB26BF2C66BC9ED63DC7EE349B8D3AA803EBAC288502D` |

Catalog resources:

- [2023 CSV resource](https://data.boston.gov/dataset/311-service-requests/resource/e6013a93-1321-4f2a-bf91-8d8a02f1e62f)
- [2024 CSV resource](https://data.boston.gov/dataset/311-service-requests/resource/dff4d804-5031-443a-8409-8344efd0e5c8)

## Scope, schema, and snapshot caveats

Rows are selected by request open date. Both files cover Jan 1 through Dec 31 of their named year and have the same 30-column schema. The files were last modified 2026-09-18, so close dates reflect later updates to these requests. Maximum observed close dates were 2026-09-16 (2023 file) and 2026-09-11 (2024 file).

Both files contain zero duplicate `case_enquiry_id` values. All `open_dt` values parsed successfully as mixed timestamp formats; all nonblank `closed_dt` values parsed successfully. No request closed before it opened. Each year has all 12 calendar months represented.

| Open year | Rows | Missing close date | Missing neighborhood | Distinct `type` values | Distinct nonblank neighborhoods |
|---|---:|---:|---:|---:|---:|
| 2023 | 307791 | 18687 | 2262 | 170 | 23 |
| 2024 | 306756 | 49918 | 2011 | 170 | 23 |

Missing close dates may mean requests are still open and are right-censored as of this snapshot. Two 2023 records have `case_status = Closed` but no close timestamp. Do not assign missing closure durations a value of zero or treat them as closed. Consider survival methods or a defined follow-up cutoff, and report closed-only selection limitations.

The City catalog lists a data dictionary for the new-system resource, but that dictionary does not describe these legacy-format files. The basic field descriptions below are working interpretations based on column names and observed contents, not a substitute for an authoritative legacy dictionary. Confirm coded values and semantics before analytical transformations.

## Field guide (working interpretation)

- `case_enquiry_id`: case identifier.
- `open_dt`: request opening timestamp.
- `sla_target_dt`: target timestamp associated with the service-level deadline.
- `closed_dt`: closure timestamp; blank for open or otherwise unclosed records.
- `on_time`: indicator related to meeting the target deadline; inspect actual values and definition before analysis.
- `case_status`, `closure_reason`: status and closure outcome fields; inspect value meanings.
- `case_title`, `subject`, `reason`, `type`: title and request classification fields; choose and document a stable category level.
- `neighborhood`: Boston neighborhood label; some rows are blank and labels may combine multiple areas.
- `latitude`, `longitude`, `geom_4326`, `location`: location fields; coordinates require validity checks before spatial joins.
- Remaining fields describe department/team routing, districts, ward/precinct, address, attachments, and submission source.


## Added 2025 and 2026 source snapshots

Retrieved 2026-12-13. Files are unchanged; hashes and resource metadata are in `data/raw/transition_manifest.json`. Catalog sizes can be stale: manifest byte counts and hashes describe the downloaded files.

| Source | Raw table | Rows | Earliest open | Latest open |
|---|---|---:|---|---|
| Legacy 2025 | `boston311.raw_2025` | 276093 | 2025-01-01 | 2025-12-31 |
| Legacy 2026 | `boston311.raw_2026` | 191730 | 2026-01-01 | 2026-11-10 |
| New system (both years) | `boston311.raw_new_system` | 108278 | 2025-08-01 UTC | 2026-12-13 UTC |

The new-system file has 4,129 openings in 2025 and 104,149 in 2026 when grouped by UTC year. Local-calendar reporting must first convert UTC timestamps to America/New_York. Legacy timestamps have no timezone, so confirm their timezone before harmonizing.

The new CSV has 28 columns and different names: `case_id`, `open_date`, `close_date`, `service_name`, and `case_topic`, compared with legacy `case_enquiry_id`, `open_dt`, `closed_dt`, `type`, and `subject`. These are candidate mappings, not verified equivalent categories. Preserve the source system in every combined analysis and validate a category crosswalk before comparing outcomes.

The City's catalog says transition started in October 2025, but the new-system export contains earlier August records. Preserve those records and investigate their meaning. The City also reports that missing migrated case types in the 2026 legacy data were restored on August 25, 2026. Do not assume current coverage is complete: the downloaded 2026 legacy snapshot stops on November 10 despite December catalog updates. 2026 is partial-year, and late cohorts have shorter closure follow-up.

Run `sql/005_load_transition_raw.sql` in the project database to import the three later snapshots. The transaction creates the schema if needed and stops if any destination table already exists. It leaves the earlier tables untouched. Use `sql/006_clean_transition.sql` to clean the later records and `sql/007_transition_quality.sql` to check the results.
