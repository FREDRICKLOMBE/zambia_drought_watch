-- One row per event in the 2023-24 season, for a timeline sheet: x = event_date, rows = track.
-- Tracks: early warnings naming Zambia, rainfall levels (first district and count of districts
-- at each level per alert date), Upper Zambezi catchment, impact reports by sector, declaration.
-- Only reports checked by a person are included.
with reports as (
    select * from {{ ref('stg_report_timeline') }} where not is_draft
),

early as (
    select
        published_date as event_date,
        'Early warning naming Zambia' as track,
        1 as track_order,
        report_id || ' ' || source_org as label,
        report_id,
        url,
        null::integer as districts
    from reports
    where report_list = 'early_warning' and names_zambia
),

levels as (
    select
        issue_date as event_date,
        'Rainfall: ' || level as track,
        case level when 'Watch' then 2 when 'Warning' then 3 else 4 end as track_order,
        count(*) || ' districts at ' || level as label,
        null as report_id,
        null as url,
        count(*)::integer as districts
    from {{ ref('stg_replay_alerts') }}
    where level in ('Watch', 'Warning', 'Alert')
    group by issue_date, level
),

catchment as (
    select
        (month_start + interval '1 month' + interval '2 days')::date as event_date,
        'Upper Zambezi catchment' as track,
        5 as track_order,
        case when below_p10 then 'below P10' else 'below P20' end as label,
        null as report_id,
        null as url,
        null::integer as districts
    from {{ ref('stg_catchment_monthly') }}
    where season = '{{ var("case_study_season") }}' and below_p20
),

impacts as (
    select
        s.published as event_date,
        'Impact: ' || case s.sector when 'crops' then 'crops (maize)'
                                    when 'food_security' then 'food security'
                                    else s.sector end as track,
        case s.sector when 'crops' then 6 when 'food_security' then 7 when 'livestock' then 8
                      when 'pasture' then 9 else 10 end as track_order,
        s.report_id || ' ' || s.source_org || ' (' || s.area || ')' as label,
        s.report_id,
        r.url,
        s.area_districts as districts
    from {{ ref('stg_impact_sectors_2023_24') }} s
    left join reports r using (report_id)
),

declaration as (
    select
        '{{ var("declaration_date") }}'::date as event_date,
        'National declaration' as track,
        11 as track_order,
        'National drought emergency declared' as label,
        null as report_id,
        null as url,
        null::integer as districts
)

select * from early
union all select * from levels
union all select * from catchment
union all select * from impacts
union all select * from declaration
