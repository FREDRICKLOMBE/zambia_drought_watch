-- Zambia Drought Watch: example analytical queries.
-- Run in psql or pgAdmin after `python -m zdw.db load`.

-- 1. Latest month: districts below their 20th percentile, driest first,
--    with how long the deficit has lasted and the longest dry spell.
SELECT district_name, province, month_start, window_type,
       round(obs_total_mm::numeric, 1)     AS observed_mm,
       round(p20_mm::numeric, 1)           AS p20_mm,
       round(percentile_rank::numeric, 1)  AS percentile_rank,
       deficit_duration_months,
       dry_spell_days,
       onset_status
FROM zdw.v_district_month
WHERE month_start = (SELECT max(month_start) FROM zdw.indicators_monthly)
  AND below_p20
ORDER BY percentile_rank, district_name;

-- 2. The 2023-24 season, month by month: share of districts below P20,
--    by province.
SELECT province, month_start,
       round(100.0 * avg(below_p20::int), 0) AS pct_districts_below_p20,
       round(avg(spi3)::numeric, 2)          AS mean_spi3
FROM zdw.v_district_month
WHERE season = '2023-24'
GROUP BY province, month_start
ORDER BY province, month_start;

-- 3. Longest deficit runs on record: the five longest per province.
SELECT *
FROM (
    SELECT district_name, province, season, month_start, deficit_duration_months,
           row_number() OVER (PARTITION BY province
                              ORDER BY deficit_duration_months DESC, month_start) AS rn
    FROM zdw.v_district_month
) t
WHERE rn <= 5
ORDER BY province, rn;

-- 4. How unusual was February 2024? Its rank among all Februaries since 1982
--    for each district (1 = driest).
SELECT district_name, province, feb_2024_mm, rank_since_1982, n_februaries
FROM (
    SELECT d.district_name, d.province, r.month_start,
           round(r.rain_agri_mm::numeric, 1) AS feb_2024_mm,
           rank() OVER (PARTITION BY r.district_id ORDER BY r.rain_agri_mm) AS rank_since_1982,
           count(*) OVER (PARTITION BY r.district_id) AS n_februaries
    FROM zdw.rainfall_monthly r
    JOIN zdw.districts d USING (district_id)
    WHERE extract(month FROM r.month_start) = 2
) t
WHERE month_start = '2024-02-01'
ORDER BY rank_since_1982, district_name;

-- 5. Season onset: median onset date per province and the 2023-24 delay.
SELECT d.province,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY o.median_onset_doy) AS median_onset_days_after_1_oct,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY o.onset_delay_days)
           FILTER (WHERE o.season = '2023-24')                       AS median_delay_2023_24_days
FROM zdw.onset_seasons o
JOIN zdw.districts d USING (district_id)
GROUP BY d.province
ORDER BY median_onset_days_after_1_oct;
