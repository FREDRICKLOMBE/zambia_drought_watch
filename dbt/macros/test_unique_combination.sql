-- Generic test: no two rows share the same values in `columns` (written here so no extra package
-- is needed, and the project installs with dbt alone).
{% test unique_combination(model, columns) %}
select {{ columns | join(', ') }}, count(*) as n
from {{ model }}
group by {{ columns | join(', ') }}
having count(*) > 1
{% endtest %}
