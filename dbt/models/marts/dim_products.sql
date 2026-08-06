-- Product dimension from view_item and purchase item arrays.

WITH item_events AS (
    SELECT
        user_pseudo_id,
        (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'ga_session_id') AS session_id,
        event_name,
        event_date,
        items
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '{{ var("start_date") }}' AND '{{ var("end_date") }}'
      AND event_name IN ('view_item', 'add_to_cart', 'purchase')
      AND ARRAY_LENGTH(items) > 0
),

unnested_items AS (
    SELECT
        user_pseudo_id,
        session_id,
        event_name,
        event_date,
        item.item_id          AS item_id,
        item.item_name        AS item_name,
        item.item_brand       AS item_brand,
        item.item_category    AS item_category,
        item.item_category2   AS item_category2,
        item.item_variant     AS item_variant,
        item.price            AS item_price,
        item.quantity         AS item_quantity,
        item.item_revenue     AS item_revenue
    FROM item_events,
    UNNEST(items) AS item
)

SELECT DISTINCT
    {{ dbt_utils.generate_surrogate_key(['item_id']) }} AS product_sk,
    item_id,
    MAX(item_name)          AS item_name,
    MAX(item_brand)         AS item_brand,
    MAX(item_category)      AS item_category,
    MAX(item_category2)     AS item_category2,
    AVG(item_price)         AS avg_price,
    COUNT(DISTINCT CASE WHEN event_name = 'purchase' THEN session_id END) AS purchase_count
FROM unnested_items
WHERE item_id IS NOT NULL
GROUP BY item_id
