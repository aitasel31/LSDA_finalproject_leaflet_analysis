WITH sales AS (
    SELECT
        leaflet_week,
        product_id,
        product_name,
        food_category,
        CAST(own_promotion_flag AS INTEGER) AS own_promotion_flag,
        CAST(units_sold AS BIGINT) AS units_sold,
        CAST(net_sales_huf AS BIGINT) AS net_sales_huf,
        CAST(net_sales_huf AS BIGINT)
            - CAST(cost_of_goods_sold_huf AS BIGINT) AS gross_profit_huf
    FROM grocery_promo.synthetic_weekly_sales
    WHERE food_category NOT IN ('Unclassified', 'Non-food', '')
),

non_promo_baseline AS (
    SELECT
        product_id,
        COUNT(*) AS non_promo_weeks,
        AVG(CAST(units_sold AS DOUBLE)) AS avg_non_promo_units,
        AVG(CAST(gross_profit_huf AS DOUBLE)) AS avg_non_promo_gross_profit_huf
    FROM sales
    WHERE own_promotion_flag = 0
    GROUP BY product_id
),

leaflet_offers AS (
    SELECT
        leaflet_week,
        TRIM(retailer) AS retailer,
        REGEXP_REPLACE(TRIM(food_category), '\s+', ' ') AS food_category
    FROM grocery_promo.featured_offers
    WHERE TRIM(food_category) NOT IN ('Non-food', 'Unclassified', '')
      AND TRIM(retailer) <> ''
      AND leaflet_week IS NOT NULL
),

weekly_coverage AS (
    SELECT
        leaflet_week,
        COUNT(DISTINCT retailer) AS retailers_observed
    FROM leaflet_offers
    GROUP BY leaflet_week
),

category_activity AS (
    SELECT
        leaflet_week,
        food_category,
        COUNT(DISTINCT retailer) AS retailers_featuring_category,
        COUNT(*) AS competitor_featured_offers
    FROM leaflet_offers
    GROUP BY leaflet_week, food_category
)

SELECT
    s.leaflet_week,
    s.product_id,
    s.product_name,
    s.food_category,
    s.units_sold,
    s.net_sales_huf,
    s.gross_profit_huf,
    b.non_promo_weeks,
    ROUND(b.avg_non_promo_units, 2) AS avg_non_promo_units,
    ROUND(b.avg_non_promo_gross_profit_huf, 2) AS avg_non_promo_gross_profit_huf,
    w.retailers_observed,
    CASE WHEN w.retailers_observed IS NOT NULL
        THEN COALESCE(c.retailers_featuring_category, 0)
    END AS retailers_featuring_category,
    CASE WHEN w.retailers_observed IS NOT NULL
        THEN COALESCE(c.competitor_featured_offers, 0)
    END AS competitor_featured_offers,

    -- KPI 1: Share of observed competitors featuring this category.
    ROUND(
        100.0 * CAST(COALESCE(c.retailers_featuring_category, 0) AS DOUBLE)
        / NULLIF(w.retailers_observed, 0),
        2
    ) AS competitor_category_coverage_pct,

    -- KPI 2: Percentage difference from the product's non-promotion units.
    ROUND(
        100.0 * (s.units_sold - b.avg_non_promo_units)
        / NULLIF(b.avg_non_promo_units, 0),
        2
    ) AS units_vs_baseline_pct,

    -- KPI 3: Gross profit difference from the product's baseline, in HUF.
    ROUND(
        s.gross_profit_huf - b.avg_non_promo_gross_profit_huf,
        2
    ) AS gross_profit_vs_baseline_huf

FROM sales AS s
LEFT JOIN non_promo_baseline AS b
    ON s.product_id = b.product_id
LEFT JOIN weekly_coverage AS w
    ON s.leaflet_week = w.leaflet_week
LEFT JOIN category_activity AS c
    ON s.leaflet_week = c.leaflet_week
   AND s.food_category = c.food_category
WHERE s.own_promotion_flag = 1
ORDER BY s.leaflet_week, s.food_category, s.product_id;
