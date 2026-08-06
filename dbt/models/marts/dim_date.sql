-- Date spine for the 2021 analysis window. Use for gap-filling joins.

WITH date_spine AS (
    {{ dbt_utils.date_spine(
        datepart="day",
        start_date="cast('2021-01-01' as date)",
        end_date="cast('2022-01-01' as date)"
    ) }}
)

SELECT
    date_day                                                AS date_key,
    date_day                                                AS full_date,
    EXTRACT(YEAR FROM date_day)                             AS year,
    EXTRACT(QUARTER FROM date_day)                          AS quarter,
    EXTRACT(MONTH FROM date_day)                            AS month,
    FORMAT_DATE('%B', date_day)                             AS month_name,
    FORMAT_DATE('%b', date_day)                             AS month_short,
    EXTRACT(WEEK FROM date_day)                             AS week_of_year,
    EXTRACT(DAY FROM date_day)                              AS day_of_month,
    EXTRACT(DAYOFWEEK FROM date_day)                        AS day_of_week,
    FORMAT_DATE('%A', date_day)                             AS day_name,
    FORMAT_DATE('%a', date_day)                             AS day_short,
    CASE WHEN EXTRACT(DAYOFWEEK FROM date_day) IN (1, 7)
        THEN TRUE ELSE FALSE END                            AS is_weekend,
    DATE_TRUNC(date_day, WEEK)                              AS week_start,
    DATE_TRUNC(date_day, MONTH)                             AS month_start,
    DATE_TRUNC(date_day, QUARTER)                           AS quarter_start,
    DATE_TRUNC(date_day, YEAR)                              AS year_start
FROM date_spine
