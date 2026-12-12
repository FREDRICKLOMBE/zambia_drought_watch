-- Zambia Drought Watch: indicators recalculated in PostgreSQL from the raw
-- district rainfall (run by `python -m zdw.db init`).
--
-- These views compute the core monitoring indicators of docs/methodology.md
-- Section 3 with the operational base period 1991-2020:
--   v_observed_total     rolling three-month and season-to-date totals
--   v_p20                20th-percentile thresholds
--   v_percentile_rank    rank of each total among the base-period totals
--   v_deficit            below-threshold flag and deficit duration
-- `python -m zdw.db check` compares them with the Python results in
-- zdw.indicators_monthly; the two must agree.
--
-- Base period: a window is in it when the calendar year of its last month is
-- between 1991 and 2020.

CREATE OR REPLACE VIEW zdw.v_observed_total AS
WITH m AS (
    SELECT
        district_id,
        month_start,
        rain_agri_mm,
        extract(year FROM month_start)::int  AS yr,
        extract(month FROM month_start)::int AS mon,
        sum(rain_agri_mm)   OVER w3 AS sum3,
        count(rain_agri_mm) OVER w3 AS n3,
        lag(month_start, 2) OVER w  AS start3,
        lag(month_start)    OVER w  AS prev_start,
        lag(rain_agri_mm)   OVER w  AS prev_mm
    FROM zdw.rainfall_monthly
    WINDOW w  AS (PARTITION BY district_id ORDER BY month_start),
           w3 AS (PARTITION BY district_id ORDER BY month_start
                  ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
)
SELECT
    district_id,
    month_start,
    yr,
    mon,
    CASE WHEN mon >= 10 THEN yr ELSE yr - 1 END AS season,
    CASE WHEN mon IN (10, 11) THEN 'season-to-date' ELSE '3-month' END AS window_type,
    CASE
        -- October: season-to-date is October alone
        WHEN mon = 10 THEN rain_agri_mm
        -- November: October + November
        WHEN mon = 11 AND prev_start = month_start - interval '1 month'
            THEN rain_agri_mm + prev_mm
        -- December to April: the month and the two before it, all present
        WHEN mon IN (12, 1, 2, 3, 4) AND n3 = 3
             AND start3 = month_start - interval '2 months'
            THEN sum3
    END AS obs_total_mm
FROM m
WHERE mon IN (10, 11, 12, 1, 2, 3, 4);


CREATE OR REPLACE VIEW zdw.v_p20 AS
SELECT
    district_id,
    mon,
    percentile_cont(0.2) WITHIN GROUP (ORDER BY obs_total_mm) AS p20_mm,
    count(*) AS n_base
FROM zdw.v_observed_total
WHERE yr BETWEEN 1991 AND 2020
  AND obs_total_mm IS NOT NULL
GROUP BY district_id, mon;


CREATE OR REPLACE VIEW zdw.v_percentile_rank AS
-- 100 x (base totals below + half the base totals equal) / number of base totals
SELECT
    o.district_id,
    o.month_start,
    100.0 * (count(*) FILTER (WHERE b.obs_total_mm < o.obs_total_mm)
             + 0.5 * count(*) FILTER (WHERE b.obs_total_mm = o.obs_total_mm))
          / count(*) AS percentile_rank
FROM zdw.v_observed_total o
JOIN zdw.v_observed_total b
  ON b.district_id = o.district_id
 AND b.mon = o.mon
 AND b.yr BETWEEN 1991 AND 2020
 AND b.obs_total_mm IS NOT NULL
WHERE o.obs_total_mm IS NOT NULL
GROUP BY o.district_id, o.month_start;


CREATE OR REPLACE VIEW zdw.v_deficit AS
-- Deficit duration: consecutive months below P20 up to each month, restarting
-- each season (a "gaps and islands" count).
WITH b AS (
    SELECT
        o.district_id,
        o.month_start,
        o.season,
        o.window_type,
        o.obs_total_mm,
        t.p20_mm,
        coalesce(o.obs_total_mm < t.p20_mm, false) AS below_p20
    FROM zdw.v_observed_total o
    JOIN zdw.v_p20 t USING (district_id, mon)
),
g AS (
    SELECT
        b.*,
        -- a new island starts after every month that is not below P20
        sum(CASE WHEN below_p20 THEN 0 ELSE 1 END)
            OVER (PARTITION BY district_id, season ORDER BY month_start) AS island
    FROM b
)
SELECT
    district_id,
    month_start,
    season,
    window_type,
    obs_total_mm,
    p20_mm,
    below_p20,
    CASE WHEN below_p20
         -- count only below-P20 months: the month that starts an island is not one
         THEN count(*) FILTER (WHERE below_p20)
                  OVER (PARTITION BY district_id, season, island ORDER BY month_start)
         ELSE 0
    END AS deficit_duration_months
FROM g;


-- Convenience view for Tableau and analysis: indicators with district names.
CREATE OR REPLACE VIEW zdw.v_district_month AS
SELECT
    d.district_name,
    d.province,
    d.cropland_fallback,
    i.*
FROM zdw.indicators_monthly i
JOIN zdw.districts d USING (district_id);


-- 2023-24 replay with district names, for Tableau.
CREATE OR REPLACE VIEW zdw.v_replay_2023_24 AS
SELECT d.district_name, d.province, r.*
FROM zdw.replay_2023_24 r
JOIN zdw.districts d USING (district_id);
