{{ config(materialized='table') }}

WITH date_range AS (
    SELECT generate_series(
        MIN(collection_date),
        MAX(collection_date),
        INTERVAL '1 day'
    )::DATE AS date_day
    FROM {{ ref('stg_fuel_prices') }}
)

SELECT
    TO_CHAR(date_day, 'YYYYMMDD')::INTEGER AS date_id,
    date_day,
    EXTRACT(YEAR FROM date_day)::INTEGER AS year,
    EXTRACT(MONTH FROM date_day)::INTEGER AS month,
    EXTRACT(DAY FROM date_day)::INTEGER AS day,
    EXTRACT(QUARTER FROM date_day)::INTEGER AS quarter,
    EXTRACT(ISODOW FROM date_day)::INTEGER AS day_of_week,
    EXTRACT(ISODOW FROM date_day) IN (6, 7) AS is_weekend
FROM date_range
