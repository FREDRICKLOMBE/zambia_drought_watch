-- Zambia Drought Watch: tables (run by `python -m zdw.db init`).
-- Re-running is safe: tables are created only if they do not exist.

CREATE SCHEMA IF NOT EXISTS zdw;

-- One row per district (geoBoundaries ADM2), with the cropland fallback decision.
CREATE TABLE IF NOT EXISTS zdw.districts (
    district_id            text PRIMARY KEY,
    district_name          text NOT NULL,
    province               text NOT NULL,
    province_overlap       double precision,
    cropland_share         double precision,
    n_cells                integer,
    n_crop_cells           integer,
    n_effective_crop_cells double precision,
    cropland_fallback      boolean NOT NULL
);

-- District rainfall (mm), from data/processed/district_<product>.csv.
-- rain_agri_mm is the series used for agricultural alerts and all indicators.
CREATE TABLE IF NOT EXISTS zdw.rainfall_monthly (
    district_id   text NOT NULL REFERENCES zdw.districts,
    month_start   date NOT NULL,
    version       text NOT NULL,
    rain_area_mm  double precision,
    rain_crop_mm  double precision,
    rain_agri_mm  double precision,
    valid_share   double precision,
    PRIMARY KEY (district_id, month_start)
);

CREATE TABLE IF NOT EXISTS zdw.rainfall_dekad (
    district_id   text NOT NULL REFERENCES zdw.districts,
    start_date    date NOT NULL,
    end_date      date NOT NULL,
    dekad         smallint NOT NULL CHECK (dekad BETWEEN 1 AND 3),
    version       text NOT NULL,
    rain_area_mm  double precision,
    rain_crop_mm  double precision,
    rain_agri_mm  double precision,
    valid_share   double precision,
    PRIMARY KEY (district_id, start_date)
);

CREATE TABLE IF NOT EXISTS zdw.rainfall_pentad (
    district_id   text NOT NULL REFERENCES zdw.districts,
    start_date    date NOT NULL,
    end_date      date NOT NULL,
    pentad        smallint NOT NULL CHECK (pentad BETWEEN 1 AND 6),
    version       text NOT NULL,
    rain_area_mm  double precision,
    rain_crop_mm  double precision,
    rain_agri_mm  double precision,
    valid_share   double precision,
    PRIMARY KEY (district_id, start_date)
);

-- Indicators computed in Python (python -m zdw.indicators), one row per
-- district and rainy-season month, as known at the end of that month.
CREATE TABLE IF NOT EXISTS zdw.indicators_monthly (
    district_id              text NOT NULL REFERENCES zdw.districts,
    month_start              date NOT NULL,
    season                   text NOT NULL,
    window_type              text NOT NULL,   -- '3-month' or 'season-to-date'
    monthly_mm               double precision,
    obs_total_mm             double precision,
    p20_mm                   double precision,
    n_base                   integer,
    percentile_rank          double precision,
    below_p20                boolean NOT NULL,
    zero_threshold           boolean NOT NULL,
    spi3                     double precision,
    deficit_duration_months  integer NOT NULL,
    onset_status             text NOT NULL,
    onset_date               date,
    onset_delay_days         double precision,
    dry_spell_days           double precision,
    current_dry_run_days     double precision,
    base_period              text NOT NULL,
    PRIMARY KEY (district_id, month_start)
);

CREATE TABLE IF NOT EXISTS zdw.indicators_dekad (
    district_id          text NOT NULL REFERENCES zdw.districts,
    start_date           date NOT NULL,
    season               integer NOT NULL,
    rain_mm              double precision,
    median_mm            double precision,
    pct_of_median        double precision,
    diff_from_median_mm  double precision,
    low_climatology      boolean NOT NULL,
    PRIMARY KEY (district_id, start_date)
);

CREATE TABLE IF NOT EXISTS zdw.onset_seasons (
    district_id       text NOT NULL REFERENCES zdw.districts,
    season            text NOT NULL,
    status            text NOT NULL,
    onset_date        date,
    confirmed_date    date,
    onset_doy         double precision,
    median_onset_doy  double precision,
    onset_delay_days  double precision,
    PRIMARY KEY (district_id, season)
);

-- Added in Stage 3 (alert levels, methodology Section 7). ADD COLUMN IF NOT
-- EXISTS updates databases created before these columns existed.
ALTER TABLE zdw.indicators_monthly ADD COLUMN IF NOT EXISTS p10_mm double precision;
ALTER TABLE zdw.indicators_monthly ADD COLUMN IF NOT EXISTS below_p10 boolean;
ALTER TABLE zdw.indicators_monthly ADD COLUMN IF NOT EXISTS dry_spell_decfeb_days double precision;

-- Stage 3: backtest predictions and the 2023-24 replay (python -m zdw.backtest).
CREATE TABLE IF NOT EXISTS zdw.backtest_predictions (
    fold               integer NOT NULL,
    district_id        text NOT NULL REFERENCES zdw.districts,
    season             text NOT NULL,
    target_month_start date NOT NULL,
    issue_date         date NOT NULL,
    data_version       text NOT NULL,
    target_mm          double precision,
    p20_target_mm      double precision,
    label              boolean,           -- NULL where the target is excluded
    prob_model         double precision,
    cutoff             double precision,
    flag_model         boolean NOT NULL,
    prob_climatology   double precision,
    flag_persistence   boolean NOT NULL,
    PRIMARY KEY (district_id, target_month_start)
);

CREATE TABLE IF NOT EXISTS zdw.replay_2023_24 (
    district_id              text NOT NULL REFERENCES zdw.districts,
    target_month_start       date NOT NULL,
    issue_date               date NOT NULL,
    level                    text NOT NULL,   -- None, Watch, Warning, Alert
    triggers                 text,
    obs_total_mm             double precision,
    p20_mm                   double precision,
    p10_mm                   double precision,
    deficit_duration_months  double precision,
    dry_spell_decfeb_days    double precision,
    prob_model               double precision,  -- context only: does not set the level
    flag_model               boolean NOT NULL,  -- context only: does not set the level
    PRIMARY KEY (district_id, target_month_start)
);
-- Observed-only alert levels (methodology Section 7): ENSO shown as context.
ALTER TABLE zdw.replay_2023_24 ADD COLUMN IF NOT EXISTS nino34_anom_c double precision;
ALTER TABLE zdw.replay_2023_24 ADD COLUMN IF NOT EXISTS enso_phase text;

-- Niño 3.4 (python -m zdw.enso): seasonal context for the dashboard.
CREATE TABLE IF NOT EXISTS zdw.nino34_monthly (
    year      integer NOT NULL,
    month     integer NOT NULL CHECK (month BETWEEN 1 AND 12),
    nino34_c  double precision NOT NULL,
    PRIMARY KEY (year, month)
);

-- Stage 4: impact timeline and report lead times (python -m zdw.timeline).
CREATE TABLE IF NOT EXISTS zdw.report_timeline (
    report_id                 text PRIMARY KEY,
    list                      text NOT NULL,   -- impact, early_warning
    event_date                date NOT NULL,   -- the date that counts (codebook rule)
    date_basis                text NOT NULL,
    weeks_before_declaration  double precision,
    published_date            date,
    geographic_level          text NOT NULL,
    provinces_named           text,
    districts_named           text,
    names_zambia              boolean NOT NULL,
    source_org                text,
    title                     text,
    url                       text,
    impact_crops              text,
    impact_livestock          text,
    impact_pasture            text,
    impact_water              text,
    impact_food_security      text,
    key_facts                 text,
    draft                     boolean NOT NULL  -- coded by Claude, not yet checked by a person
);

CREATE TABLE IF NOT EXISTS zdw.report_lead_times (
    district_id                   text PRIMARY KEY REFERENCES zdw.districts,
    first_report_date             date,
    first_report_id               text,
    named_as                      text,        -- district or province
    reports_naming                integer NOT NULL,
    first_published_date          date,
    first_watch                   date,
    watch_lead_weeks              double precision,
    watch_lead_weeks_published    double precision,
    first_warning                 date,
    warning_lead_weeks            double precision,
    warning_lead_weeks_published  double precision,
    first_alert                   date,
    alert_lead_weeks              double precision,
    alert_lead_weeks_published    double precision
);

-- Weak validation label (methodology Section 8): districts declared drought-affected in 2023-24.
CREATE TABLE IF NOT EXISTS zdw.declared_districts_2024 (
    district_id           text PRIMARY KEY REFERENCES zdw.districts,
    declared_affected     boolean NOT NULL,
    people_in_need_class  text
);

-- Current-season monitoring (methodology Section 4): 'final' or 'preliminary',
-- 'preliminary' when any rainfall behind the row is CHIRPS Preliminary.
ALTER TABLE zdw.indicators_monthly ADD COLUMN IF NOT EXISTS data_version text;
ALTER TABLE zdw.indicators_dekad ADD COLUMN IF NOT EXISTS data_version text;

-- Pasture and water (methodology Section 1): the monthly indicators again, computed
-- from whole-district (area-weighted) rainfall. Same columns as indicators_monthly.
CREATE TABLE IF NOT EXISTS zdw.indicators_monthly_area (LIKE zdw.indicators_monthly INCLUDING ALL);

-- Upper Zambezi catchment above Lake Kariba (methodology Section 1): one monthly rainfall
-- series with the observed-deficit indicators, as water-supply context (python -m zdw.catchment).
CREATE TABLE IF NOT EXISTS zdw.catchment_monthly (
    catchment_id             text NOT NULL,
    month_start              date NOT NULL,
    season                   text NOT NULL,
    window_type              text NOT NULL,
    monthly_mm               double precision,
    obs_total_mm             double precision,
    p20_mm                   double precision,
    p10_mm                   double precision,
    n_base                   integer,
    percentile_rank          double precision,
    spi3                     double precision,
    below_p20                boolean,
    below_p10                boolean,
    deficit_duration_months  integer,
    valid_share              double precision,
    data_version             text NOT NULL,
    base_period              text NOT NULL,
    PRIMARY KEY (catchment_id, month_start)
);

-- 2023-24 deficit emergence and the impact comparison by sector (python -m zdw.impacts).
CREATE TABLE IF NOT EXISTS zdw.deficit_districts_2023_24 (
    district_id         text NOT NULL REFERENCES zdw.districts,
    series              text NOT NULL,      -- crop (cropland-weighted) or area (whole district)
    first_p20_month     date,
    first_p20_visible   date,               -- alert date: the 3rd of the following month
    first_p10_month     date,
    first_p10_visible   date,
    months_below_p20    integer NOT NULL,
    longest_run_p20     integer NOT NULL,
    months_below_p10    integer NOT NULL,
    PRIMARY KEY (district_id, series)
);

CREATE TABLE IF NOT EXISTS zdw.deficit_provinces_2023_24 (
    series        text NOT NULL,
    province      text NOT NULL,
    month_start   date NOT NULL,
    districts     integer NOT NULL,
    below_p20     integer NOT NULL,
    below_p10     integer NOT NULL,
    share_p20     double precision NOT NULL,
    share_p10     double precision NOT NULL,
    PRIMARY KEY (series, province, month_start)
);

CREATE TABLE IF NOT EXISTS zdw.impact_sectors_2023_24 (
    report_id                      text NOT NULL,
    sector                         text NOT NULL,   -- crops, food_security, livestock, pasture, water
    source_org                     text,
    geographic_level               text,
    area                           text,
    area_districts                 integer,
    published                      date,
    reported_onset                 date,
    series                         text,
    deficit_first_visible          date,
    deficit_median_visible         date,
    share_below_p20_by_report      double precision,
    median_months_below_p20        double precision,
    weeks_deficit_before_report    double precision,
    catchment_first_p20_visible    date,
    weeks_catchment_before_report  double precision,
    PRIMARY KEY (report_id, sector)
);
