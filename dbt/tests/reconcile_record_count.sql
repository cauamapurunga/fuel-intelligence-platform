WITH staging AS (
    SELECT
        source_month,
        COUNT(*) AS total
    FROM {{ ref('stg_fuel_prices') }}
    GROUP BY source_month
),

fact AS (
    SELECT
        source_month,
        COUNT(*) AS total
    FROM {{ ref('fact_fuel_prices') }}
    GROUP BY source_month
)

SELECT
    COALESCE(s.source_month, f.source_month) AS source_month,
    s.total AS staging_total,
    f.total AS fact_total
FROM staging AS s
FULL OUTER JOIN fact AS f
    ON s.source_month = f.source_month
WHERE s.total IS DISTINCT FROM f.total
