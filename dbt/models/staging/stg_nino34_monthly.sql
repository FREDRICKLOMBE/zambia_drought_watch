select
    make_date(year, month, 1) as month_start,
    nino34_c
from {{ source('zdw', 'nino34_monthly') }}
