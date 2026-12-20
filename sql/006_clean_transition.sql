-- Run in the same database after 005_load_transition_raw.sql succeeds.
-- Raw tables remain unchanged. Categories remain source-specific.
-- Legacy timestamps stay as published; new timestamps convert from UTC to Boston local time.
BEGIN;
SET LOCAL TIME ZONE 'UTC';
CREATE TEMP TABLE _transition_stage AS
SELECT 'raw_2025'::TEXT AS source_dataset, 'legacy'::TEXT AS source_system,
    NULLIF(BTRIM(case_enquiry_id), '') AS request_id,
    NULLIF(BTRIM(open_dt), '')::TIMESTAMP AS opened_local, NULLIF(BTRIM(closed_dt), '')::TIMESTAMP AS closed_local,
    EXTRACT(EPOCH FROM (NULLIF(BTRIM(closed_dt), '')::TIMESTAMP - NULLIF(BTRIM(open_dt), '')::TIMESTAMP)) / 3600.0 AS resolution_hours,
    'legacy wall clock hours; timezone unconfirmed'::TEXT AS duration_basis,
    NULLIF(BTRIM(type), '') AS category_original,
    NULLIF(BTRIM(subject), '') AS topic_original,
    NULLIF(BTRIM(neighborhood), '') AS neighborhood,
    NULLIF(BTRIM(case_status), '') AS case_status
FROM boston311.raw_2025
UNION ALL
SELECT 'raw_2026'::TEXT AS source_dataset, 'legacy'::TEXT AS source_system,
    NULLIF(BTRIM(case_enquiry_id), '') AS request_id,
    NULLIF(BTRIM(open_dt), '')::TIMESTAMP AS opened_local, NULLIF(BTRIM(closed_dt), '')::TIMESTAMP AS closed_local,
    EXTRACT(EPOCH FROM (NULLIF(BTRIM(closed_dt), '')::TIMESTAMP - NULLIF(BTRIM(open_dt), '')::TIMESTAMP)) / 3600.0 AS resolution_hours,
    'legacy wall clock hours; timezone unconfirmed'::TEXT AS duration_basis,
    NULLIF(BTRIM(type), '') AS category_original,
    NULLIF(BTRIM(subject), '') AS topic_original,
    NULLIF(BTRIM(neighborhood), '') AS neighborhood,
    NULLIF(BTRIM(case_status), '') AS case_status
FROM boston311.raw_2026
UNION ALL
SELECT 'raw_new_system'::TEXT AS source_dataset, 'new'::TEXT AS source_system,
    NULLIF(BTRIM(case_id), '') AS request_id,
    (NULLIF(BTRIM(open_date), '')::TIMESTAMPTZ AT TIME ZONE 'America/New_York') AS opened_local, (NULLIF(BTRIM(close_date), '')::TIMESTAMPTZ AT TIME ZONE 'America/New_York') AS closed_local,
    EXTRACT(EPOCH FROM (NULLIF(BTRIM(close_date), '')::TIMESTAMPTZ - NULLIF(BTRIM(open_date), '')::TIMESTAMPTZ)) / 3600.0 AS resolution_hours,
    'UTC elapsed hours'::TEXT AS duration_basis,
    NULLIF(BTRIM(service_name), '') AS category_original,
    NULLIF(BTRIM(case_topic), '') AS topic_original,
    NULLIF(BTRIM(neighborhood), '') AS neighborhood,
    NULLIF(BTRIM(case_status), '') AS case_status
FROM boston311.raw_new_system;
CREATE TEMP TABLE _transition_ranked AS
SELECT *, ROW_NUMBER() OVER (
    PARTITION BY source_system, request_id
    ORDER BY closed_local DESC NULLS LAST, source_dataset DESC
) AS duplicate_rank
FROM _transition_stage;

CREATE TABLE boston311.transition_cleaning_audit AS
SELECT source_dataset, COUNT(*) AS source_rows,
    COUNT(*) FILTER (WHERE request_id IS NULL) AS removed_missing_id,
    COUNT(*) FILTER (WHERE request_id IS NOT NULL AND duplicate_rank > 1) AS removed_duplicate,
    COUNT(*) FILTER (WHERE request_id IS NOT NULL AND duplicate_rank = 1 AND opened_local IS NULL) AS removed_missing_open,
    COUNT(*) FILTER (WHERE request_id IS NOT NULL AND duplicate_rank = 1 AND opened_local IS NOT NULL AND resolution_hours < 0) AS removed_negative_duration,
    COUNT(*) FILTER (WHERE request_id IS NOT NULL AND duplicate_rank = 1 AND opened_local IS NOT NULL AND (resolution_hours IS NULL OR resolution_hours >= 0)) AS retained
FROM _transition_ranked GROUP BY source_dataset;

CREATE TABLE boston311.clean_transition_requests AS
SELECT source_dataset, source_system, request_id,
    opened_local, closed_local, resolution_hours, duration_basis,
    category_original, topic_original, neighborhood, case_status,
    EXTRACT(YEAR FROM opened_local)::INTEGER AS open_year
FROM _transition_ranked
WHERE request_id IS NOT NULL AND duplicate_rank = 1 AND opened_local IS NOT NULL
  AND (resolution_hours IS NULL OR resolution_hours >= 0);
ALTER TABLE boston311.clean_transition_requests ADD PRIMARY KEY (source_system, request_id);
COMMIT;
