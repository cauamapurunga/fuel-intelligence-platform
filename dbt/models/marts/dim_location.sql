{{ config(materialized='table') }}

SELECT DISTINCT
    MD5(region || '|' || state || '|' || city) AS location_id,
    region,
    state,
    city
FROM {{ ref('stg_fuel_prices') }}
