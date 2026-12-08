SELECT *
FROM {{ ref('fact_fuel_prices') }}
WHERE sale_price <= 0
