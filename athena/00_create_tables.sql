--Featured Offers table creation:

CREATE EXTERNAL TABLE `grocery_promo.featured_offers`(
  `retailer` string COMMENT 'from deserializer', 
  `store_format` string COMMENT 'from deserializer', 
  `leaflet_week` string COMMENT 'from deserializer', 
  `valid_from` string COMMENT 'from deserializer', 
  `valid_to` string COMMENT 'from deserializer', 
  `product_name_hu` string COMMENT 'from deserializer', 
  `advertised_price_huf` string COMMENT 'from deserializer', 
  `price_basis` string COMMENT 'from deserializer', 
  `offer_type` string COMMENT 'from deserializer', 
  `offer_text` string COMMENT 'from deserializer', 
  `source_url` string COMMENT 'from deserializer', 
  `food_category` string COMMENT 'from deserializer')
ROW FORMAT SERDE 
  'org.apache.hadoop.hive.serde2.OpenCSVSerde' 
STORED AS INPUTFORMAT 
  'org.apache.hadoop.mapred.TextInputFormat' 
OUTPUTFORMAT 
  'org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat'
LOCATION
  's3://grocery-promo-project/curated/offers'
TBLPROPERTIES (
  'skip.header.line.count'='1', 
  'transient_lastDdlTime'='1795785032')

--Category Inflation table creation:

CREATE EXTERNAL TABLE `grocery_promo.ksh_category_inflation`(
  `reference_month` string COMMENT 'from deserializer', 
  `ksh_code` string COMMENT 'from deserializer', 
  `ksh_category` string COMMENT 'from deserializer', 
  `cpi_index` string COMMENT 'from deserializer', 
  `inflation_yoy_pct` string COMMENT 'from deserializer')
ROW FORMAT SERDE 
  'org.apache.hadoop.hive.serde2.OpenCSVSerde' 
STORED AS INPUTFORMAT 
  'org.apache.hadoop.mapred.TextInputFormat' 
OUTPUTFORMAT 
  'org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat'
LOCATION
  's3://grocery-promo-project/curated/ksh_category'
TBLPROPERTIES (
  'skip.header.line.count'='1', 
  'transient_lastDdlTime'='1796206746')


--Category Inflation table creation:

CREATE EXTERNAL TABLE `grocery_promo.synthetic_weekly_sales`(
  `leaflet_week` string COMMENT 'from deserializer', 
  `product_id` string COMMENT 'from deserializer', 
  `product_name` string COMMENT 'from deserializer', 
  `own_promotion_flag` string COMMENT 'from deserializer', 
  `units_sold` string COMMENT 'from deserializer', 
  `net_sales_huf` string COMMENT 'from deserializer', 
  `cost_of_goods_sold_huf` string COMMENT 'from deserializer', 
  `food_category` string COMMENT 'from deserializer')
ROW FORMAT SERDE 
  'org.apache.hadoop.hive.serde2.OpenCSVSerde' 
STORED AS INPUTFORMAT 
  'org.apache.hadoop.mapred.TextInputFormat' 
OUTPUTFORMAT 
  'org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat'
LOCATION
  's3://grocery-promo-project/curated/synthetic_sales'
TBLPROPERTIES (
  'skip.header.line.count'='1', 
  'transient_lastDdlTime'='1796144408')


--KSH Leaflet category view creation:

CREATE VIEW grocery_promo.ksh_leaflet_category_inflation AS
WITH
  category_map (ksh_code, food_category) AS (
 VALUES 
     ROW ('01.1.2', 'Meat & fish')
   , ROW ('01.1.3', 'Meat & fish')
   , ROW ('01.1.6', 'Fruit & vegetables')
   , ROW ('01.1.7', 'Fruit & vegetables')
   , ROW ('01.2', 'Beverages')
   , ROW ('02.1', 'Alcohol')
   , ROW ('01.1.4', 'Dairy')
   , ROW ('01.1.8', 'Sweets & snacks')
   , ROW ('01.1.1', 'Pantry & prepared foods')
   , ROW ('01.1.5', 'Pantry & prepared foods')
   , ROW ('01.1.9', 'Pantry & prepared foods')
) 
SELECT
  CAST(k.reference_month AS DATE) reference_month
, m.food_category
, k.ksh_code
, k.ksh_category
, k.inflation_yoy_pct
FROM
  (grocery_promo.ksh_category_inflation k
INNER JOIN category_map m ON (k.ksh_code = m.ksh_code))








