INSERT INTO dim_month
SELECT DISTINCT
    YEAR(month_start) * 100 + MONTH(month_start),
    month_start,
    YEAR(month_start) + IFF(MONTH(month_start) >= 7, 1, 0)
FROM stg_caseload;

INSERT INTO dim_regional_center
SELECT ROW_NUMBER() OVER (ORDER BY regional_center), regional_center
FROM (SELECT DISTINCT regional_center FROM stg_caseload);

INSERT INTO dim_status (status_key, status_code, status_name) VALUES
    (1, '0', 'Diagnosis and evaluation'),
    (2, '1', 'Early Start'),
    (3, '2', 'Active'),
    (4, '8', 'State operated'),
    (5, 'U', 'Provisional eligibility');

INSERT INTO fact_caseload
SELECT
    m.month_key,
    c.regional_center_key,
    s.status_key,
    IFF(g.is_suppressed, 1, g.reported_count),
    IFF(g.is_suppressed, 10, g.reported_count),
    g.is_suppressed
FROM stg_caseload AS g
INNER JOIN dim_month AS m ON g.month_start = m.month_start
INNER JOIN dim_regional_center AS c ON g.regional_center = c.regional_center
INNER JOIN dim_status AS s ON g.status_code = s.status_code;

CREATE OR REPLACE VIEW v_caseload AS
SELECT m.month_start, m.fiscal_year, c.regional_center, s.status_code, s.status_name,
       f.count_low, f.count_high, f.is_suppressed
FROM fact_caseload AS f
INNER JOIN dim_month AS m ON f.month_key = m.month_key
INNER JOIN dim_regional_center AS c ON f.regional_center_key = c.regional_center_key
INNER JOIN dim_status AS s ON f.status_key = s.status_key;
