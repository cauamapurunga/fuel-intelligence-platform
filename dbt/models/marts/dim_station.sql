{{ config(materialized='table') }}

SELECT DISTINCT ON (cnpj)
    MD5(cnpj) AS station_id,
    cnpj,
    station_name,
    brand,
    street,
    street_number,
    address_complement,
    neighborhood,
    zip_code
FROM {{ ref('stg_fuel_prices') }}
ORDER BY
    cnpj,
    collection_date DESC,
    source_month DESC,
    station_name,
    brand,
    street,
    street_number,
    address_complement,
    neighborhood,
    zip_code
