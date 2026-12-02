WITH normalized_offers AS (
    SELECT
        leaflet_week,
        TRIM(retailer) AS retailer,
        REGEXP_REPLACE(TRIM(food_category), '\s+', ' ') AS food_category
    FROM grocery_promo.featured_offers
),
food_offers AS (
    SELECT leaflet_week, retailer, food_category
    FROM normalized_offers
    WHERE leaflet_week IS NOT NULL
      AND retailer <> ''
      AND food_category NOT IN ('Non-food', 'Unclassified', '')
),
retailer_week_category AS (
    SELECT
        leaflet_week,
        retailer,
        food_category,
        COUNT(*) AS featured_offer_count
    FROM food_offers
    GROUP BY leaflet_week, retailer, food_category
),
category_coverage AS (
    SELECT
        leaflet_week,
        food_category,
        COUNT(DISTINCT retailer) AS retailers_featuring_category
    FROM food_offers
    GROUP BY leaflet_week, food_category
),
weekly_coverage AS (
    SELECT
        leaflet_week,
        COUNT(DISTINCT retailer) AS retailers_observed
    FROM food_offers
    GROUP BY leaflet_week
)
SELECT
    p.leaflet_week,
    p.retailer,
    p.food_category,
    p.featured_offer_count,
    c.retailers_featuring_category,
    w.retailers_observed,
    ROUND(
        100.0 * CAST(p.featured_offer_count AS DOUBLE)
        / SUM(p.featured_offer_count) OVER (
            PARTITION BY p.leaflet_week, p.retailer
        ),
        2
    ) AS category_promotion_share_pct,
    ROUND(
        100.0 * CAST(c.retailers_featuring_category AS DOUBLE)
        / NULLIF(w.retailers_observed, 0),
        2
    ) AS competitor_category_coverage_pct
FROM retailer_week_category AS p
JOIN category_coverage AS c
    ON p.leaflet_week = c.leaflet_week
   AND p.food_category = c.food_category
JOIN weekly_coverage AS w
    ON p.leaflet_week = w.leaflet_week
ORDER BY
    p.leaflet_week,
    p.retailer,
    p.featured_offer_count DESC,
    p.food_category;
