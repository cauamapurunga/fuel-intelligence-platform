{{ config(
    materialized='table',
    indexes=[
        {'columns': ['date_id'], 'type': 'btree'},
        {'columns': ['fuel_id', 'date_id'], 'type': 'btree'},
        {'columns': ['location_id', 'date_id'], 'type': 'btree'},
        {'columns': ['station_id', 'date_id'], 'type': 'btree'}
    ]
) }}

SELECT
    s.station_id,
    l.location_id,
    f.fuel_id,
    d.date_id,
    p.sale_price,
    p.purchase_price,
    p.unit,
    p.brand AS observed_brand,
    p.source_month

FROM {{ ref('stg_fuel_prices') }} AS p

LEFT JOIN {{ ref('dim_station') }} AS s
    ON p.cnpj = s.cnpj

LEFT JOIN {{ ref('dim_location') }} AS l
    ON p.region = l.region
    AND p.state = l.state
    AND p.city = l.city

LEFT JOIN {{ ref('dim_fuel') }} AS f
    ON p.fuel_type = f.fuel_type

LEFT JOIN {{ ref('dim_date') }} AS d
    ON p.collection_date = d.date_day
