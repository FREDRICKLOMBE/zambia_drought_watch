-- Impact and early-warning reports with the date that counts. Rows with is_draft = true
-- were coded by Claude and not yet checked by a person: filter them out for final results.
select
    *,
    event_date <= '{{ var("declaration_date") }}'::date as before_declaration
from {{ ref('stg_report_timeline') }}
