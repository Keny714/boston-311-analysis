-- Read-only quality checks. Run after 003_clean_requests.sql succeeds.

-- Cleaning exclusions and retained counts by open year.
SELECT source_year, rule_name, rows_before, rows_removed, rows_after
FROM boston311.cleaning_audit
ORDER BY source_year, rule_name;

-- Clean-table volume, open requests, missing categories, and missing neighborhoods.
SELECT source_year,
       COUNT(*) AS requests,
       COUNT(*) FILTER (WHERE resolution_hours IS NULL) AS no_close_timestamp,
       COUNT(*) FILTER (WHERE category IS NULL) AS missing_category,
       COUNT(*) FILTER (WHERE neighborhood IS NULL) AS missing_neighborhood
FROM boston311.clean_requests
GROUP BY source_year
ORDER BY source_year;

-- Null or blank values in every raw field.
SELECT source_year, field_name, missing_rows
FROM (
    SELECT 2023 AS source_year, e.key AS field_name,
           COUNT(*) FILTER (WHERE e.value IS NULL OR BTRIM(e.value) = '') AS missing_rows
    FROM boston311.raw_2023 AS r
    CROSS JOIN LATERAL jsonb_each_text(TO_JSONB(r)) AS e(key, value)
    GROUP BY e.key
    UNION ALL
    SELECT 2024 AS source_year, e.key AS field_name,
           COUNT(*) FILTER (WHERE e.value IS NULL OR BTRIM(e.value) = '') AS missing_rows
    FROM boston311.raw_2024 AS r
    CROSS JOIN LATERAL jsonb_each_text(TO_JSONB(r)) AS e(key, value)
    GROUP BY e.key
) AS null_summary
ORDER BY source_year, field_name;

-- Request type values to review for spelling changes or rare labels.
SELECT source_year, category, COUNT(*) AS requests
FROM boston311.clean_requests
GROUP BY source_year, category
ORDER BY source_year, requests DESC, category;

-- Monthly coverage, including any zero-request months.
WITH bounds AS (
    SELECT date_trunc('month', MIN(opened_at)) AS first_month,
           date_trunc('month', MAX(opened_at)) AS last_month
    FROM boston311.clean_requests
), months AS (
    SELECT generate_series(first_month, last_month, INTERVAL '1 month') AS month_start
    FROM bounds
)
SELECT EXTRACT(YEAR FROM m.month_start)::INTEGER AS year,
       EXTRACT(MONTH FROM m.month_start)::INTEGER AS month,
       COUNT(c.case_enquiry_id) AS requests
FROM months AS m
LEFT JOIN boston311.clean_requests AS c
  ON date_trunc('month', c.opened_at) = m.month_start
GROUP BY m.month_start
ORDER BY m.month_start;
