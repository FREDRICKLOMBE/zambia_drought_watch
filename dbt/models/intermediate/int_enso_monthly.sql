-- Niño 3.4 anomaly against the operational base period, with an indicative phase.
-- Same rule as zdw.evaluate.enso_context: +/-0.5 deg C on a single month (not NOAA's ONI).
with base as (
    select extract(month from month_start)::int as month, avg(nino34_c) as clim_c
    from {{ ref('stg_nino34_monthly') }}
    where extract(year from month_start) between {{ var('base_first_year') }} and {{ var('base_last_year') }}
    group by 1
)
select
    n.month_start,
    n.nino34_c,
    round((n.nino34_c - b.clim_c)::numeric, 2)::double precision as nino34_anom_c,
    case
        when n.nino34_c - b.clim_c >= 0.5 then 'El Niño'
        when n.nino34_c - b.clim_c <= -0.5 then 'La Niña'
        else 'Neutral'
    end as enso_phase
from {{ ref('stg_nino34_monthly') }} n
join base b on b.month = extract(month from n.month_start)::int
