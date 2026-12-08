{{ config(materialized='table') }}

SELECT DISTINCT
    MD5(fuel_type) AS fuel_id,
    fuel_type
FROM {{ ref('stg_fuel_prices') }}
