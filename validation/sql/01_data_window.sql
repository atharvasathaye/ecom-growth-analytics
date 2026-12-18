-- Which dates the built models actually cover.
-- The public GA4 sample runs from 2020-11-01 to 2021-01-31; dbt_project.yml selects 2021.
SELECT
    MIN(session_date)              AS first_session_date,
    MAX(session_date)              AS last_session_date,
    COUNT(DISTINCT session_date)   AS days_with_sessions
FROM {{ ref('fct_sessions') }}
