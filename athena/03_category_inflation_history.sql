SELECT
    reference_month,
    food_category,
    ksh_code,
    ksh_category,
    inflation_yoy_pct
FROM grocery_promo.ksh_leaflet_category_inflation
ORDER BY reference_month, food_category, ksh_code;
