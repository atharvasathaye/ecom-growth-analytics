-- Flatten GA4 wildcard tables: UNNEST event_params into typed columns, filter bot hits.

WITH raw_events AS (
    SELECT
        user_pseudo_id,
        user_id,
        event_name,
        event_timestamp,
        event_date,
        PARSE_DATE('%Y%m%d', _TABLE_SUFFIX) AS event_date_parsed,
        event_params,
        user_properties,
        device,
        geo,
        app_info,
        traffic_source,
        stream_id,
        platform
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '{{ var("start_date") }}' AND '{{ var("end_date") }}'
),

flattened AS (
    SELECT

        user_pseudo_id,
        user_id,
        event_name,
        event_date_parsed                                    AS event_date,
        TIMESTAMP_MICROS(event_timestamp)                   AS event_timestamp,

        -- Session
        (
            SELECT value.int_value
            FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        )                                                    AS session_id,

        (
            SELECT value.int_value
            FROM UNNEST(event_params)
            WHERE key = 'ga_session_number'
        )                                                    AS session_number,

        -- Engagement
        (
            SELECT value.int_value
            FROM UNNEST(event_params)
            WHERE key = 'engagement_time_msec'
        )                                                    AS engagement_time_msec,

        (
            SELECT value.string_value
            FROM UNNEST(event_params)
            WHERE key = 'page_location'
        )                                                    AS page_location,

        (
            SELECT value.string_value
            FROM UNNEST(event_params)
            WHERE key = 'page_title'
        )                                                    AS page_title,

        -- Ecommerce
        (
            SELECT value.string_value
            FROM UNNEST(event_params)
            WHERE key = 'transaction_id'
        )                                                    AS transaction_id,

        (
            SELECT COALESCE(
                value.double_value,
                CAST(value.int_value AS FLOAT64),
                CAST(value.float_value AS FLOAT64)
            )
            FROM UNNEST(event_params)
            WHERE key = 'value'
        )                                                    AS event_value,

        (
            SELECT value.string_value
            FROM UNNEST(event_params)
            WHERE key = 'currency'
        )                                                    AS currency,

        -- Event-level source (session-level comes from traffic_source struct below)
        (
            SELECT value.string_value
            FROM UNNEST(event_params)
            WHERE key = 'source'
        )                                                    AS event_source,

        (
            SELECT value.string_value
            FROM UNNEST(event_params)
            WHERE key = 'medium'
        )                                                    AS event_medium,

        -- Device
        device.category                                     AS device_category,
        device.operating_system                             AS device_os,
        device.web_info.browser                             AS browser,
        device.language                                     AS device_language,

        -- Geography
        geo.country                                         AS country,
        geo.region                                          AS region,
        geo.city                                            AS city,
        geo.continent                                       AS continent,

        -- Session-level attribution from the traffic_source struct
        traffic_source.source                               AS traffic_source,
        traffic_source.medium                               AS traffic_medium,
        traffic_source.name                                 AS traffic_campaign,

        -- Platform
        platform,
        stream_id

    FROM raw_events
)

SELECT * FROM flattened
WHERE session_id IS NOT NULL  -- exclude bot/server hits with no session
