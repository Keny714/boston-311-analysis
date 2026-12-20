-- Run once in the project database from the repository root.
-- Every source column is loaded as TEXT; original CSV bytes remain in data/raw.
BEGIN;
CREATE SCHEMA boston311;

CREATE TABLE boston311.raw_2023 (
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
\copy boston311.raw_2023 FROM 'data/raw/lagan_311_open_data_2023_rvsd3.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

CREATE TABLE boston311.raw_2024 (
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
\copy boston311.raw_2024 FROM 'data/raw/lagan_311_open_data_2024_rvsd3.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

COMMIT;



