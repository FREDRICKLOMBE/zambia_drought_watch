-- Use the folder's schema name as it is (zdw_staging, zdw_marts, ...),
-- not dbt's default of prefixing it with the target schema.
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}{{ target.schema }}{%- else -%}{{ custom_schema_name | trim }}{%- endif -%}
{%- endmacro %}
