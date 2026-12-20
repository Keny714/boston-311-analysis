-- Run in the same database after 002_load_raw.sql succeeds.
-- This is a one-time build script. It creates the clean tables and fails if rerun.
BEGIN;

CREATE TABLE boston311.cleaning_audit (
    source_year SMALLINT NOT NULL,
    rule_name TEXT NOT NULL,
    rows_before BIGINT NOT NULL,
    rows_removed BIGINT NOT NULL,
    rows_after BIGINT NOT NULL,
    PRIMARY KEY (source_year, rule_name)
);

CREATE TABLE boston311.clean_requests (
    case_enquiry_id TEXT PRIMARY KEY,
    source_year SMALLINT NOT NULL,
    opened_at TIMESTAMP NOT NULL,
    closed_at TIMESTAMP,
    resolution_hours NUMERIC,
    category TEXT,
    neighborhood TEXT,
    case_status TEXT,
    on_time TEXT
);

CREATE TEMP TABLE _stage AS
SELECT 2023::SMALLINT AS source_year,
       case_enquiry_id,
       NULLIF(BTRIM(open_dt), '')::TIMESTAMP AS opened_at,
       NULLIF(BTRIM(closed_dt), '')::TIMESTAMP AS closed_at,
       NULLIF(BTRIM(type), '') AS category,
       NULLIF(BTRIM(neighborhood), '') AS neighborhood,
       NULLIF(BTRIM(case_status), '') AS case_status,
       NULLIF(BTRIM(on_time), '') AS on_time
FROM boston311.raw_2023
UNION ALL
SELECT 2024::SMALLINT AS source_year,
       case_enquiry_id,
       NULLIF(BTRIM(open_dt), '')::TIMESTAMP AS opened_at,
       NULLIF(BTRIM(closed_dt), '')::TIMESTAMP AS closed_at,
       NULLIF(BTRIM(type), '') AS category,
       NULLIF(BTRIM(neighborhood), '') AS neighborhood,
       NULLIF(BTRIM(case_status), '') AS case_status,
       NULLIF(BTRIM(on_time), '') AS on_time
FROM boston311.raw_2024;

CREATE TEMP TABLE _ranked AS
SELECT *, ROW_NUMBER() OVER (
    PARTITION BY case_enquiry_id
    ORDER BY closed_at DESC NULLS LAST, source_year DESC
) AS duplicate_rank
FROM _stage;

INSERT INTO boston311.cleaning_audit
SELECT source_year, 'source_rows', 0, 0, COUNT(*)
FROM _stage GROUP BY source_year;

INSERT INTO boston311.cleaning_audit
SELECT source_year, 'deduplicate_case_enquiry_id',
       COUNT(*), COUNT(*) FILTER (WHERE duplicate_rank > 1),
       COUNT(*) FILTER (WHERE duplicate_rank = 1)
FROM _ranked GROUP BY source_year;

INSERT INTO boston311.cleaning_audit
SELECT source_year, 'remove_missing_open_date',
       COUNT(*) FILTER (WHERE duplicate_rank = 1),
       COUNT(*) FILTER (WHERE duplicate_rank = 1 AND opened_at IS NULL),
       COUNT(*) FILTER (WHERE duplicate_rank = 1 AND opened_at IS NOT NULL)
FROM _ranked GROUP BY source_year;

INSERT INTO boston311.cleaning_audit
SELECT source_year,
       'remove_closed_before_open',
       COUNT(*) FILTER (WHERE duplicate_rank = 1 AND opened_at IS NOT NULL),
       COUNT(*) FILTER (WHERE duplicate_rank = 1 AND opened_at IS NOT NULL AND closed_at < opened_at),
       COUNT(*) FILTER (WHERE duplicate_rank = 1 AND opened_at IS NOT NULL AND (closed_at IS NULL OR closed_at >= opened_at))
FROM _ranked GROUP BY source_year;

INSERT INTO boston311.clean_requests (
    case_enquiry_id, source_year, opened_at, closed_at, resolution_hours,
    category, neighborhood, case_status, on_time
)
SELECT case_enquiry_id,
       source_year,
       opened_at,
       closed_at,
       CASE WHEN closed_at IS NOT NULL
            THEN EXTRACT(EPOCH FROM (closed_at - opened_at)) / 3600.0
       END AS resolution_hours,
       category,
       neighborhood,
       case_status,
       on_time
FROM _ranked
WHERE duplicate_rank = 1
  AND case_enquiry_id IS NOT NULL
  AND opened_at IS NOT NULL
  AND (closed_at IS NULL OR closed_at >= opened_at);

COMMIT;
