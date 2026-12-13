-- How the one-month-ahead model did, season by season (Stage 3): the negative result
-- that led to observed-only alert levels.
select
    season,
    count(*) filter (where below_p20_observed is not null) as district_months,
    count(*) filter (where below_p20_observed) as events,
    avg(flag_model::int) filter (where below_p20_observed is not null) as share_flagged_model,
    count(*) filter (where flag_model and below_p20_observed) as hits_model,
    count(*) filter (where flag_model and not below_p20_observed) as false_alarms_model,
    count(*) filter (where not flag_model and below_p20_observed) as misses_model,
    count(*) filter (where flag_persistence and below_p20_observed) as hits_persistence,
    count(*) filter (where flag_persistence and not below_p20_observed) as false_alarms_persistence,
    avg(power(prob_model - below_p20_observed::int, 2)) as brier_model,
    avg(power(prob_climatology - below_p20_observed::int, 2)) as brier_climatology
from {{ ref('stg_backtest_predictions') }}
group by season
