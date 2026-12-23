CREATE OR REPLACE TABLE stg_caseload (
    source_file      VARCHAR NOT NULL,
    month_start      DATE NOT NULL,
    regional_center  VARCHAR NOT NULL,
    status_code      VARCHAR NOT NULL,
    reported_count   INTEGER,
    is_suppressed    BOOLEAN NOT NULL
);

CREATE OR REPLACE TABLE stg_total (
    month_start      DATE NOT NULL,
    regional_center  VARCHAR NOT NULL,
    published_total  INTEGER NOT NULL
);

CREATE OR REPLACE TABLE dim_month (
    month_key    INTEGER NOT NULL PRIMARY KEY,
    month_start  DATE NOT NULL,
    fiscal_year  INTEGER NOT NULL
);

CREATE OR REPLACE TABLE dim_regional_center (
    regional_center_key  INTEGER NOT NULL PRIMARY KEY,
    regional_center      VARCHAR NOT NULL
);

CREATE OR REPLACE TABLE dim_status (
    status_key   INTEGER NOT NULL PRIMARY KEY,
    status_code  VARCHAR NOT NULL,
    status_name  VARCHAR NOT NULL
);

CREATE OR REPLACE TABLE fact_caseload (
    month_key            INTEGER NOT NULL,
    regional_center_key  INTEGER NOT NULL,
    status_key           INTEGER NOT NULL,
    count_low            INTEGER NOT NULL,
    count_high           INTEGER NOT NULL,
    is_suppressed        BOOLEAN NOT NULL,
    PRIMARY KEY (month_key, regional_center_key, status_key)
);
