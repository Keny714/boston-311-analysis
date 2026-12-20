-- Load the later snapshots into the project database.

-- Run once; existing destination tables cause a rollback.

BEGIN;

CREATE SCHEMA IF NOT EXISTS boston311;

CREATE TABLE boston311.raw_2025 (
    "case_enquiry_id" TEXT,
    "open_dt" TEXT,
    "sla_target_dt" TEXT,
    "closed_dt" TEXT,
    "on_time" TEXT,
    "case_status" TEXT,
    "closure_reason" TEXT,
    "case_title" TEXT,
    "subject" TEXT,
    "reason" TEXT,
    "type" TEXT,
    "queue" TEXT,
    "department" TEXT,
    "submitted_photo" TEXT,
    "closed_photo" TEXT,
    "location" TEXT,
    "fire_district" TEXT,
    "pwd_district" TEXT,
    "city_council_district" TEXT,
    "police_district" TEXT,
    "neighborhood" TEXT,
    "neighborhood_services_district" TEXT,
    "ward" TEXT,
    "precinct" TEXT,
    "location_street_name" TEXT,
    "location_zipcode" TEXT,
    "latitude" TEXT,
    "longitude" TEXT,
    "geom_4326" TEXT,
    "source" TEXT
);

\copy boston311.raw_2025 FROM 'data/raw/legacy_2025.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

CREATE TABLE boston311.raw_2026 (
    "case_enquiry_id" TEXT,
    "open_dt" TEXT,
    "sla_target_dt" TEXT,
    "closed_dt" TEXT,
    "on_time" TEXT,
    "case_status" TEXT,
    "closure_reason" TEXT,
    "case_title" TEXT,
    "subject" TEXT,
    "reason" TEXT,
    "type" TEXT,
    "queue" TEXT,
    "department" TEXT,
    "submitted_photo" TEXT,
    "closed_photo" TEXT,
    "location" TEXT,
    "fire_district" TEXT,
    "pwd_district" TEXT,
    "city_council_district" TEXT,
    "police_district" TEXT,
    "neighborhood" TEXT,
    "neighborhood_services_district" TEXT,
    "ward" TEXT,
    "precinct" TEXT,
    "location_street_name" TEXT,
    "location_zipcode" TEXT,
    "latitude" TEXT,
    "longitude" TEXT,
    "geom_4326" TEXT,
    "source" TEXT
);

\copy boston311.raw_2026 FROM 'data/raw/legacy_2026.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

CREATE TABLE boston311.raw_new_system (
    "case_id" TEXT,
    "open_date" TEXT,
    "case_topic" TEXT,
    "service_name" TEXT,
    "assigned_department" TEXT,
    "assigned_team" TEXT,
    "case_status" TEXT,
    "closure_reason" TEXT,
    "closure_comments" TEXT,
    "close_date" TEXT,
    "target_close_date" TEXT,
    "on_time" TEXT,
    "report_source" TEXT,
    "full_address" TEXT,
    "street_number" TEXT,
    "street_name" TEXT,
    "zip_code" TEXT,
    "neighborhood" TEXT,
    "public_works_district" TEXT,
    "city_council_district" TEXT,
    "fire_district" TEXT,
    "police_district" TEXT,
    "ward" TEXT,
    "precinct" TEXT,
    "submitted_photo" TEXT,
    "closed_photo" TEXT,
    "longitude" TEXT,
    "latitude" TEXT
);

\copy boston311.raw_new_system FROM 'data/raw/new_system_2025_2026.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

COMMIT;
