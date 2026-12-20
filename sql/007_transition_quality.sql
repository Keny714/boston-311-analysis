-- Read-only report after 006_clean_transition.sql.
SELECT * FROM boston311.transition_cleaning_audit ORDER BY source_dataset;
SELECT source_dataset, open_year, COUNT(*) AS requests,
       MIN(opened_local) AS first_open, MAX(opened_local) AS last_open,
       COUNT(*) FILTER (WHERE resolution_hours IS NULL) AS no_close,
       COUNT(*) FILTER (WHERE category_original IS NULL) AS missing_category,
       COUNT(*) FILTER (WHERE neighborhood IS NULL) AS missing_neighborhood
FROM boston311.clean_transition_requests
GROUP BY source_dataset, open_year ORDER BY source_dataset, open_year;
SELECT source_system, category_original, COUNT(*) AS requests
FROM boston311.clean_transition_requests
GROUP BY source_system, category_original ORDER BY source_system, requests DESC;
SELECT source_dataset, DATE_TRUNC('month', opened_local)::DATE AS month,
       COUNT(*) AS requests
FROM boston311.clean_transition_requests
GROUP BY source_dataset, DATE_TRUNC('month', opened_local)
ORDER BY source_dataset, month;
