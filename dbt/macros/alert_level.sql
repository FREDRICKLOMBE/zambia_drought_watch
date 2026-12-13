-- Alert levels from observed rainfall only (methodology Section 7). The arguments are
-- the conditions at the end of month T-1; the level is issued on the 3rd of month T.
--   Watch    below P20 (or any Warning condition: the levels are nested)
--   Warning  any one of: below P10; 2+ consecutive months below P20; Dec-Feb dry spell >= 20 days
--   Alert    two or more Warning conditions at once
{% macro warning_count(below_p10, duration, dry_spell) -%}
    (case when coalesce({{ below_p10 }}, false) then 1 else 0 end
     + case when coalesce({{ duration }}, 0) >= 2 then 1 else 0 end
     + case when coalesce({{ dry_spell }}, 0) >= 20 then 1 else 0 end)
{%- endmacro %}

{% macro alert_level(below_p20, below_p10, duration, dry_spell) -%}
    case
        when {{ warning_count(below_p10, duration, dry_spell) }} >= 2 then 'Alert'
        when {{ warning_count(below_p10, duration, dry_spell) }} = 1 then 'Warning'
        when coalesce({{ below_p20 }}, false) then 'Watch'
        else 'None'
    end
{%- endmacro %}

{% macro level_rank(level) -%}
    case {{ level }} when 'Alert' then 3 when 'Warning' then 2 when 'Watch' then 1 else 0 end
{%- endmacro %}
