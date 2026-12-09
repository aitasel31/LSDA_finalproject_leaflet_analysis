# Hungarian Grocery Promotion Monitoring

Large Scale Data Architectures final project  
**Name:** Asel Aitkulova  
**Dashboard:** [Power BI file](./results/output_dashboards.pbix) ([PDF preview](./results/output_dashboards.pdf))

## 1. Business problem and Use case

Grocery category managers need to know which products and categories competitors are promoting each week and which of their own promotions need a closer look. Checking individual leaflets one by one takes time, and higher sales volume during a promotion can still come with lower gross profit.

This project builds a repeatable workflow that collects Hungarian grocery leaflet offers, compares promotion activity across retailers, and demonstrates how a category manager could review sales and gross profit against a baseline. Monthly category-level inflation figures provide economic context for the historical analysis.

### Use case

A pricing manager at Retailer N, a fictional Hungarian supermarket, wants to decide which promotions to repeat and which to adjust. Each week, the manager compares the units sold and gross profit of their own promotions with the same products’ average results in non-promotion weeks. If a promotion sold more units but earned less gross profit, the manager flags it for review. The manager also flags promotions whose gross profit fell below that baseline. This includes cases where the promotion sold more units but earned less gross profit than usual.

The dashboard then shows how many competitors featured the same food category that week. The manager can open the detailed leaflet data to see whether competitors advertised a comparable product and, where pack sizes are available, compare prices per kilogram. This helps the manager decide whether to test a different promotional price the next time.

The KSH dataset provides monthly year-over-year price changes by food group. We map the official KSH groups to our leaflet categories so managers can review inflation alongside competitor promotion activity. For example, if prices in a category are rising and competitors feature it frequently, the manager can review supplier costs, expected sales, and gross profit before deciding whether to promote it.

## 2. Stakeholders and business value

| Stakeholder | How they use the output |
| --- | --- |
| Category managers | Compare the featured categories across retailers and identify where competitor activity overlaps. Use year-over-year price changes from KSH to see whether prices rose or fell in the categories competitors are promoting. |
| Pricing and promotion analysts | Flag simulated promotions with higher unit sales but lower gross profit for review. |
| Reporting and data teams | Reuse the collected data and monitor whether scheduled ingestion completes on time. |

## 3. Data sources

| Source | Data used | Frequency |
| --- | --- | --- |
| Akcióközpont website | Featured offers from Hungarian grocery leaflets, including retailer, leaflet week, product, advertised price, category, and offer type where identifiable. | Weekly collection |
| Hungarian Central Statistical Office (KSH) | Monthly year-over-year price changes by food and beverage group, mapped to the leaflet categories used in the dashboard. | Monthly source publication |
| Synthetic weekly sales | Simulated weekly sales and costs by product. The promotion review uses non-promotion weeks to calculate baselines. | Generated for the project |

Retailer coverage includes **Lidl, ALDI, SPAR, INTERSPAR, PENNY, Tesco hypermarket, and Tesco supermarket** in the collection scope. Some leaflet offer types remain unknown when the source provides insufficient evidence for classification.

[Akcióközpont](https://akciokozpont.hu/) · [KSH monthly consumer price indices by COICOP2018 category](https://www.ksh.hu/stadat_files/ara/en/ara0073.html)

## 4. Pipeline architecture and costs

1. **Ingestion and storage.** An AWS Lambda function collects leaflet HTML and stores new files in Amazon S3. A separate Lambda function downloads the monthly KSH table to S3. The synthetic sales dataset is loaded separately.
2. **Transformation.** AWS Glue extracts leaflet validity dates and featured offers, standardizes retailer and product fields, maps food categories, and flags identifiable loyalty offers. The KSH cleaning job reshapes the table into one row per reference month and KSH category code.
3. **Integration and analysis.** Athena SQL aggregates featured offers by retailer, leaflet week, and category. The promotion review compares synthetic product-week sales with their baseline and brings in competitor category coverage at the relevant week and category level. Athena maps the monthly KSH series to leaflet categories for comparison with the weekly promotion results.
4. **Reporting.** A single Power BI page presents the category-share matrix, offer breakdowns, simulated sales review, KPI cards, and monthly category-level inflation. The week slicer filters the weekly promotion and sales results.

EventBridge Scheduler starts leaflet collection every Friday at 17:00 Budapest time (Europe/Budapest). A second schedule checks for the S3 completion record at 17:15, giving the collector 15 minutes to finish. The monitoring Lambda uses Amazon SNS to report whether the expected S3 completion record was present by the deadline. KSH ingestion is scheduled for 09:00 on the 10th of each month, also in Budapest time.

### How the data sources connect
I summarized competitor leaflet offers by ISO week and food category, then joined that summary to each simulated product promotion using the same week and category. This lets a pricing manager compare the product’s units sold and gross profit during the promotion with its averages from non-promotion weeks. The manager can also see how many competitors advertised the same category that week. If leaflet data is unavailable for a week, the competitor fields stay blank.

I also mapped KSH food groups to the leaflet categories and displayed their monthly year-over-year price changes in a separate chart. This gives the manager broader price context when reviewing promotions.


### Operating costs

The estimate uses US East (N. Virginia), region `us-east-1`, and assumes a five-Friday month. Calculated the estimated cost with calculator.aws, see [Cost Estimation](./screenshots/cost_estimation.pdf).

| AWS service | Monthly usage assumed | Estimated monthly cost (USD) |
| --- | --- | ---: |
| AWS Lambda | 5 leaflet collections, 5 ingestion checks, and 1 KSH collection | $0.00 |
| AWS Glue ETL | Leaflet and KSH cleaning jobs | $0.01 |
| Amazon EventBridge Scheduler | 11 scheduled invocations | $0.00 |
| Amazon Athena | 20 queries at 0.01 GB scanned per query | $0.00 |
| Amazon SNS | 5 publish requests and 5 email deliveries | $0.00 |
| Amazon S3 Standard | 0.10 GB stored, 200 write/list requests, and 200 read/other requests | $0.00 |
| AWS Glue Data Catalog | 10 metadata objects and 100 access requests | $0.00 |
| Amazon CloudWatch Logs | 0.05 GB of standard log ingestion | $0.03 |
| **Implemented AWS pipeline total** | **Power BI used for reporting** | **$0.04** |
| Amazon QuickSight (optional) | 1 standard author at $24 and 5 standard readers at $3 each | $39.00 |
| **Hypothetical total with QuickSight** | **Same AWS pipeline with QuickSight for reporting** | **$39.04** |

The AWS Pricing Calculator estimates **$0.48 over 12 months** for the implemented pipeline.

QuickSight was unavailable under my subscription. The QuickSight figures show a hypothetical deployment. Power BI was used for the implemented dashboard.

## 5. KPI definitions

### Business KPIs

| KPI | Calculation in Athena | Business benefit | Athena query and CSV column | Example from the export |
| --- | --- | --- | --- | --- |
| Category promotion share | Featured offers in the category ÷ all classified featured food offers for the same retailer and week × 100 | Helps category managers see which categories each competitor prioritizes. Using a share makes retailers with different numbers of featured offers easier to compare. | Query 01, `01_weekly_promo_kpis.csv`: `category_promotion_share_pct` | In 2026-W48, 5 of ALDI’s 13 classified featured food offers were in Meat & fish. The category’s share was **38.46%**. |
| Units versus baseline (%) | (Simulated units sold in the promotion week − average units sold in non-promotion weeks for the same product) ÷ average units sold in non-promotion weeks × 100 | Shows whether a promotion sold more or fewer units than the product typically sold in non-promotion weeks. Analysts can use it to identify promotions with a strong volume response. | Query 02, `02_promo_sales_review.csv`: `units_vs_baseline_pct` | In 2026-W48, simulated sales of 500 g chicken breast were 130 units versus a baseline of 99. The increase was **31.31%**. |
| Gross profit versus baseline (HUF) | Simulated promotion-week gross profit − average gross profit in non-promotion weeks for the same product. Gross profit equals net sales minus cost of goods sold. | Shows whether the extra sales volume came with higher gross profit. A negative difference marks a promotion for profitability review. | Query 02, `02_promo_sales_review.csv`: `gross_profit_vs_baseline_huf` | The same chicken breast promotion generated HUF 23,400 in simulated gross profit versus a baseline of HUF 44,550. The difference was **−HUF 21,150**. |


### Pipeline quality KPIs

| KPI | Calculation and proposed target | Benefit | Where it is measured | Example or current evidence |
| --- | --- | --- | --- | --- |
| On-time leaflet ingestion | Scheduled runs completed by 17:15 Budapest time ÷ all scheduled runs × 100. Target: 100% within the 15-minute window. | Alerts the reporting team when the weekly leaflet data may be late. | EventBridge schedule timestamps and S3 completion records under `monitoring/leaflets/`. The monitoring Lambda checks each run and sends an SNS email. | I verified both email outcomes in test runs. A monthly on-time rate still needs to be calculated from scheduled runs. |
| KSH data freshness | Compare the latest KSH month published with the latest `reference_month` available in Athena. Target: the latest published month available within one business day of collection. | Helps analysts see whether the inflation figures reflect the latest available release. | KSH source release and Query 03, `03_food_inflation_history_kpis.csv`: `reference_month`. Use the Glue completion timestamp to check the one-day target. | The Athena export contains October 2026 data. This confirms that the month reached Athena. Measuring refresh turnaround requires the collection and Glue completion timestamps. |
| Leaflet classification rate | Offers assigned a category ÷ all extracted featured offers × 100. Target: at least 90%. `Non-food` counts as classified, while `Unclassified` and blank values do not. | Shows how much extracted data can be grouped for analysis and flags when category rules may need updating. | Calculated from the Athena export `leaflets_table.csv`: `food_category`, before the food-only KPI filters. | **263 of 286 offers were classified (91.96%)**. |
| Monthly AWS pipeline cost | Compare project-attributable monthly AWS charges with a proposed budget of **USD 0.10**. | Shows whether routine operation fits the budget and leaves room for reruns and extra queries. | AWS Pricing Calculator for planning and project-attributable AWS billing for actual spend. | The implemented AWS pipeline is estimated at **USD 0.04/month**, or **40% of budget**. The optional QuickSight scenario is priced separately. |

## 6. Implementation and repeatability

| Component | Implementation and evidence |
| --- | --- |
| Leaflet and KSH ingestion | `collect-weekly-leaflets.py`, `collect-montly-ksh.py` |
| Leaflet, KSH, and synthetic sales data cleaning | `Leaflet data clean.py`, `KSH clean.py`, `retailer_data_clean.py` |
| Leaflet ingestion check | `check-weekly-leaflet-ingestion.py` |
| Scheduling and monitoring | [Leaflet collection schedule](./screenshots/leaflet_ingestion_scheduler.png), [leaflet deadline check schedule](./screenshots/leaflet_ingestion_check_scheduler.png), and [KSH collection schedule](./screenshots/ksh_scheduler.png). |
| Athena | [Table definitions, the KSH category mapping view, and Queries 01–03](./athena/), [Result CSVs](./results/). |
| Power BI | [Power BI file](./powerbi/output_dashboards.pbix) and [dashboard preview](./powerbi/output_dashboards.pdf). |

New leaflet files trigger the leaflet Glue job. KSH ingestion is scheduled, KSH cleaning is manual, and I export the Athena results and refresh Power BI manually.

### Repeatability test

I ran the leaflet collector twice on 1 December 2026. CloudWatch recorded both runs, and each produced a separate S3 completion record.

| Test run (Budapest time) | Evidence | S3 completion record |
| --- | --- | --- |
| 16:14 | CloudWatch recorded its last event at 16:14:38. | `monitoring/leaflets/2026-12-01T15:14:00Z.json` |
| 16:50 | The collector found 12 leaflets and saved 0 new files. It completed at 16:50:38, before the 17:05 deadline. SNS sent an on-time confirmation. | `monitoring/leaflets/2026-12-01T15:50:00Z.json` |

The second run shows how the collector handles existing leaflets. It found eligible leaflets and saved zero new HTML files.

I also tested the missing-record case. At the 16:45 deadline, the monitor could not find the completion record for the expected 16:30 run, so SNS sent an **error email**. This verified that the monitoring function reports both on-time completion and a missing record.

All times in the table are in Budapest local time. The S3 record names use UTC (-1 hour). [S3 completion records](./screenshots/leaflet%20monitoring.png) · [Success email](./screenshots/success%20sns.png) · [Error email](./screenshots/error%20sns.png)


### GenAI prompt for synthetic sales

> Generate a synthetic weekly sales CSV for a fictional Hungarian grocery retailer covering October and November 2026 and the first two December reporting weeks, using ISO weeks W40 through W50. Use 10 products with Hungarian names and one row per product per week. Include promotion and non-promotion weeks for each product, and simulate units sold, sales after discounts excluding VAT, and cost of goods sold in HUF. Do not include the food category so it can be derived using the same Glue categorization logic as the leaflet data.

I checked that the generated CSV contained the intended weeks, products, and sales fields. I then uploaded it to S3 and created a Glue job to clean it.

## 7. Example results and interpretation

[Preview the dashboard (PDF)](./powerbi/output_dashboards.pdf)

- **Featured offers:** In week 48 of 2026, Meat & fish accounted for 38.46% of ALDI’s classified featured food offers (5 of 13), compared with 30.77% at SPAR (8 of 26). ALDI devoted a larger share of its featured offers to the category, while SPAR featured more offers in absolute terms. All five observed retailers featured Meat & fish that week, making it a category worth monitoring for competitor activity.
- **Simulated promotion review:** In week 48, the simulated 500 g chicken breast promotion sold 130 units, 31.31% above its non-promotion baseline of 99 units. Gross profit was HUF 21,150 below baseline. This promotion would warrant a review because the extra volume did not translate into higher gross profit.
- **Inflation context:** In October 2026, KSH reported that prices for fruits and nuts fell 11.0%, while prices for the vegetable group rose 1.1%, both compared with October 2025. The two KSH series moved in opposite directions within the same leaflet category, Fruit & vegetables. This gives category managers more specific price context when reviewing featured offers.

For example, a category manager at Retailer N could prioritize Meat & fish when planning the next weekly leaflet. All five observed retailers featured the category in week 48, but ALDI devoted a larger share of its offers to it than SPAR, even though SPAR featured more items. The manager could compare prices and pack sizes for similar products before deciding whether to match a competitor’s offer or promote a different item.

The manager could also plan fruit and vegetable offers separately. In October 2026, KSH prices for fruits and nuts fell 11.0% year over year, while prices for the vegetable group rose 1.1%. These different trends give the manager a reason to review prices and discount depth separately for the two groups.

Finally, the simulated chicken breast example shows how Retailer N could evaluate its own promotions using real sales data. The promotion sold 31.31% more units than the baseline but earned HUF 21,150 less in gross profit.

## 8. Risks and mitigations

| Risk | Potential impact | Mitigation | Status |
| --- | --- | --- | --- |
| The leaflet website changes its layout or publishes fewer featured offers | The collector may return incomplete data, and a drop in coverage could look like a drop in promotional activity. | The monitoring Lambda sends an SNS alert when ingestion completion cannot be verified by the deadline. After each run, also review the number of offers and retailers collected. A completion record confirms that the job finished, while those counts help check whether the output is usable. | **Implemented and tested:** Completion check and SNS emails. **Proposed:** Review offer and retailer counts after each run. |
| Product categories or loyalty offers are misclassified | Promotion shares and retailer comparisons may be misleading. | Keep unclassified products and unknown offer types visible. Use the classification rate to track how many offers received a label, and manually review a sample to check whether the labels are correct. | **Implemented:** The leaflet table retains the `Unclassified` label. **Proposed:** Review a sample for classification accuracy. |
| KSH data arrives later than the weekly leaflet data, or its categories only partially match | Comparing different periods or category definitions can lead to misleading interpretations. | Display the CPI reference month and official KSH series names. Use overlapping periods for historical comparisons and report weekly leaflet activity alongside monthly inflation. | **Implemented:** The mapped CPI output includes `reference_month` and the official KSH series names. |
| A manual refresh step is delayed or skipped | Athena or Power BI may still show older results after new files have arrived in S3. | Document the Glue, Athena export, and Power BI refresh steps that are manual. Check the latest leaflet week and CPI month before sharing the dashboard. | **Proposed** |
| AWS usage grows beyond the estimate | Stored files, logs, or additional runs could push costs above the proposed USD 0.10 monthly pipeline budget. | Compare actual project-attributable charges with the budget. The current calculator estimate is USD 0.04 per month. Review storage, logs, and query activity if costs rise. | **Proposed** |

## 9. Limitations and conclusion

The leaflet data covers featured offers visible in the selected source. It reflects advertised activity and may miss promotions outside that selection. Loyalty identification depends on the information available in each listing. The synthetic sales comparison illustrates how the review would work with real sales and baseline data. The monthly KSH series provides context without estimating an effect on promotional sales.

The project gives grocery teams a repeatable weekly view of competitor promotions in Hungary. It helps category managers prioritize the offers worth reviewing and gives them category-level price context from KSH. The simulated sales analysis demonstrates how the same workflow could help analysts assess whether their own promotions deliver enough additional volume to justify the impact on gross profit. The leaflet and KSH findings describe observed market activity, while the simulated results illustrate the decision process.
