-- Published totals cover statuses 0, 1, 2, and U. Rows with a suppressed part are checked as a range.
SELECT
    COUNT(*) AS totals_checked,
    SUM(IFF(d.suppressed_parts = 0, 1, 0)) AS exact_checks,
    SUM(IFF(d.suppressed_parts = 0 AND d.low <> t.published_total, 1, 0)) AS exact_mismatches,
    SUM(IFF(d.suppressed_parts > 0 AND t.published_total NOT BETWEEN d.low - 5 AND d.high + 5, 1, 0)) AS range_mismatches
FROM stg_total AS t
INNER JOIN (
    SELECT month_start, regional_center, SUM(count_low) AS low, SUM(count_high) AS high,
           SUM(IFF(is_suppressed, 1, 0)) AS suppressed_parts
    FROM v_caseload
    WHERE status_code <> '8'
    GROUP BY month_start, regional_center
) AS d ON t.month_start = d.month_start AND t.regional_center = d.regional_center;
