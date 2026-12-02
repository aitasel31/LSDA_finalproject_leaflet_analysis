# Hungarian Grocery Promotion Monitoring

Large Scale Data Analytics final project  
**Name:** Asel Aitkulova  
***Neptun:** XYB1KH  
**Dashboard:** output_dashboards.pbix or output_dashboards.pdf

## 1. Business problem

Grocery category managers need to know which products and categories competitors are promoting each week and which of their own promotions need a closer look. Checking individual leaflets one-by-one takes time, and higher sales volume during a promotion can still come with lower gross profit.

This project builds a repeatable workflow that collects Hungarian grocery leaflet offers, compares promotion activity across retailers, and demonstrates how a category manager could review sales and gross profit against a baseline. Monthly food inflation figures provides economic context for the historical analysis.

## 2. Stakeholders and business value

| Stakeholder | Use case of the output |
| --- | --- |
| Category managers | Compare the featured categories across retailers and identify where competitor activity overlaps. Use year-over-year price changes from KSH to see whether prices rose or fell in the categories competitors are promoting. |
| Pricing and promotion analysts | Flag simulated promotions with higher unit sales but lower gross profit for review. |
| Reporting and data teams | Reuse the collected data and monitor whether scheduled ingestion completes on time. |

## 3. Data sources

| Source | Data used | Frequency |
| --- | --- | --- |
| Akcióközpont website| Featured offers from Hungarian grocery leaflets, including retailer, leaflet week, product, advertised price, category, and offer type where identifiable. | Weekly collection |
| Hungarian Central Statistical Office (KSH) | Hungarian food and total consumer price indices. The dashboard displays food inflation history. | Monthly source publication |
| Synthetic weekly sales | Simulated product-week sales and baseline values used to demonstrate the promotion review. | Generated for the project |

Retailer coverage includes **Lidl, ALDI, SPAR, INTERSPAR, PENNY, Tesco hypermarket, and Tesco supermarket** in the collection scope. Some leaflet offer types remain unknown when the source provides insufficient evidence for classification.

Sources: [Akcióközpont](https://akciokozpont.hu/) · [KSH consumer price indices](https://www.ksh.hu/stadat_files/ara/en/ara0040.html)

## 4. Pipeline architecture and costs

1. **Ingestion and storage.** An AWS Lambda function collects leaflet HTML and stores new files in Amazon S3. KSH contributes a separate monthly series. The synthetic sales dataset is loaded separately.
2. **Transformation.** AWS Glue extracts leaflet validity dates and featured offers, standardizes retailer and product fields, maps food categories, and flags identifiable loyalty offers. In KSH cleaning job it parses the KSH periods into monthly dates and keeps the monthly observations.
3. **Integration and analysis.** Athena SQL aggregates featured offers by retailer, leaflet week, and category. The promotion review compares synthetic product week sales with their baseline and brings in competitor category coverage at the relevant week and category level. KSH food inflation stays at monthly grain and is shown alongside the weekly analysis.
4. **Reporting.** A single Power BI page presents the category-share matrix, offer breakdowns, simulated sales review, KPI cards, and monthly food inflation history. The week slicer allows the review of the weekly outputs. 

The scheduled leaflet workflow uses **EventBridge Scheduler**. The monitoring Lambda checks the expected S3 completion record and can send an SNS email when ingestion misses its deadline. A late-completion test produced an email alert.   
EventBridge Scheduler starts leaflet collection every Friday at 09:00 Budapest time (Europe/Budapest). A second schedule checks for the S3 completion record at 09:15, giving the collector 15 minutes to finish. In a late-completion test, the monitoring Lambda sent an SNS email alert. KSH ingestion is scheduled for 09:00 on the 10th of each month, also in Budapest time.

### Operating costs

The estimate uses us-east-1 (N. Virginia) and assumes a five-Friday month.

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

**QuickSight was unavailable under our subscription.*

## 5. KPI definitions

### Business KPIs

| KPI | Calculation in Athena | Business benefit | Athena query and CSV column | Example from the export |
| --- | --- | --- | --- | --- |
| Category promotion share | Featured offers in the category ÷ all classified featured food offers for the same retailer and week × 100 | Helps category managers see which categories each competitor prioritizes. Using a share makes retailers with different numbers of featured offers easier to compare. | Query 01, `01_weekly_promo_kpis.csv`: `category_promotion_share_pct` | In 2026-W48, 5 of ALDI’s 13 classified featured food offers were in Meat & fish. The category’s share was **38.46%**. |
| Units versus baseline (%) | (Simulated units sold in the promotion week − average units sold in non-promotion weeks for the same product) ÷ average units sold in non-promotion weeks × 100 | Shows whether a promotion sold more or fewer units than the product typically sold in non-promotion weeks. Analysts can use it to identify promotions with a strong volume response. | Query 02, `02_promo_sales_review.csv`: `units_vs_baseline_pct` | In 2026-W48, simulated sales of 500 g chicken breast were 130 units versus a baseline of 99. The increase was **31.31%**. |
| Gross profit versus baseline (HUF) | Simulated promotion-week gross profit − average gross profit in non-promotion weeks for the same product. (Gross profit = Net sales - COGS.) | Shows whether the extra sales volume came with higher gross profit. A negative difference marks a promotion for profitability review. | Query 02, `02_promo_sales_review.csv`: `gross_profit_vs_baseline_huf` | The same chicken breast promotion generated HUF 23,400 in simulated gross profit versus a baseline of HUF 44,550. The difference was **−HUF 21,150**. |


### Pipeline quality KPIs

| KPI | Calculation and proposed target | Benefit | Where it is measured | Example or current evidence |
| --- | --- | --- | --- | --- |
| On-time leaflet ingestion | Scheduled runs completed by 09:15 Budapest time ÷ all scheduled runs × 100. Target: 100% within the 15-minute window. | Alerts the reporting team when the weekly leaflet data may be late. | EventBridge schedule timestamps and S3 completion records under `monitoring/leaflets/`. The monitoring Lambda checks each run and sends an SNS email. | A late-completion test triggered an email alert. This verifies the alert behavior. A monthly on-time rate still needs to be calculated from scheduled runs. Example of error and successful runs: `error sns.png`, `success sns.png`. |
| KSH data freshness | Compare the latest KSH month published with the latest `reference_month` available in Athena. Target: the latest published month available within one business day of collection. | Helps analysts see whether the inflation figures reflect the latest available release. | KSH source release and Query 03, `03_food_inflation_history_kpis.csv`: `reference_month`. Use the Glue completion timestamp to check the one-day target. | The Athena export contains October 2026 data. This verifies that the month reached Athena. |
| Leaflet classification rate | Offers assigned a category ÷ all extracted featured offers × 100. Target: at least 90%. `Non-food` counts as classified, while `Unclassified` and blank values do not. | Shows how much extracted data can be grouped for analysis and flags when category rules may need updating. | Calculated from the Athena export `leaflets_table.csv`: `food_category`, before the food-only KPI filters. | **181 of 182 offers were classified (99.45%)**. One offer was marked `Unclassified`. |
| Monthly AWS pipeline cost | Compare project-attributable monthly AWS charges with a proposed budget of **USD 0.10**. | Shows whether routine operation fits the budget and leaves room for reruns and extra queries. | AWS Pricing Calculator for planning and project-attributable AWS billing for actual spend. | The implemented AWS pipeline is estimated at **USD 0.04/month**, or **40% of budget**. (The optional QuickSight scenario is priced separately.) |

## 6. Implementation and repeatability

| Component | Evidence to add |
| --- | --- |
| Leaflet and KSH ingestion and cleaning | Links to the Python scripts and their inputs and outputs |
| Scheduling and monitoring | EventBridge settings, an example completion record, and a redacted alert or log excerpt |
| Athena | Links to table definitions and SQL for promotion KPIs, sales review, and food inflation history |
| Power BI | Dashboard screenshot, link to the PBIX, and definitions of any measures calculated in Power BI |

**Repeatability test.** Document one scheduled or repeated run with its timestamp, number of new files collected, and corresponding S3 output. Show how an existing leaflet is handled on a later run. Pair this with the late-completion test to demonstrate monitoring. [Insert verified results and note any steps that still run manually.]

### GenAI prompts for synthetic sales

> [Paste the exact prompt used to generate the synthetic weekly sales data. Include follow-up prompts that changed the data, if any.]

[Describe how the generated data was validated and how the simulated baseline was defined.]

## 7. Results and interpretation

[Insert screenshot of the final Power BI page with a populated leaflet week selected.]

- **Featured offers:** In [week], [retailer] devoted [X%] of its featured food offers to [category]. [Compare with another retailer or category and explain what the difference could mean for a category manager.]
- **Simulated promotion review:** For [product and week], units were [X%] above or below baseline and gross profit was [Y HUF] above or below baseline. [Explain whether this combination would warrant a review.]
- **Inflation context:** Food inflation was [X%] in [month, year], compared with [Y%] in [comparison month]. [Confirm the KSH comparison basis and verify that the chart displays months before quoting values.]

[Verify the W48 distinct retailer count before adding it as a finding.]

## 8. Limitations and conclusion

The leaflet data covers featured offers visible in the selected source. It reflects advertised activity and may miss promotions outside that selection. Loyalty identification depends on the information available in each listing. The synthetic sales comparison illustrates how the review would work with real sales and baseline data. The monthly KSH series provides context without estimating an effect on promotional sales.

The project brings competitor leaflet activity, a simulated promotion review, and monthly food inflation into one dashboard. Its main value is a repeatable weekly view of featured competitor activity and a way to prioritize promotions for further review once real sales data is available.
