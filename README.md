# Hungarian Grocery Promotion Monitoring

Large Scale Data Analytics final project  
**Name:** Asel Aitkulova
**Neptun code:** XYB1KH  
**Dashboard:** example_output_dashboard.png (made with PowerBI)

## 1. Business problem

Grocery category managers need to know which products and categories competitors are promoting each week and which of their own promotions need a closer look. Checking individual leaflets one-by-one takes time, and higher sales volume during a promotion can still come with lower gross profit.

This project builds a repeatable workflow that collects Hungarian grocery leaflet offers, compares promotion activity across retailers, and demonstrates how a category manager could review sales and gross profit against a baseline. Monthly food inflation provides economic context for the weekly analysis.

## 2. Stakeholders and business value

| Stakeholder | How they could use the output |
| --- | --- |
| Category managers | Compare the featured categories across retailers and identify where competitor activity overlaps. |
| Pricing and promotion analysts | Flag simulated promotions with higher unit sales but lower gross profit for review. |
| Reporting and data teams | Reuse the collected data and monitor whether scheduled ingestion completes on time. |

## 3. Data sources

| Source | Data used | Frequency |
| --- | --- | --- |
| Akcióközpont | Featured offers from Hungarian grocery leaflets, including retailer, leaflet week, product, advertised price, category, and offer type where identifiable | Weekly collection |
| Hungarian Central Statistical Office (KSH) | Hungarian food and total consumer price indices. The dashboard displays food inflation history. | Monthly source publication |
| Synthetic weekly sales | Simulated product-week sales and baseline values used to demonstrate the promotion review | Generated for the project |

Retailer coverage includes Lidl, ALDI, SPAR, INTERSPAR, PENNY, Tesco hypermarket, and Tesco supermarket in the collection scope. Confirm how the final analysis groups banners before reporting the distinct retailer count. Some leaflet offer types remain unknown when the source provides insufficient evidence for classification.

Sources: [Akcióközpont](https://akciokozpont.hu/) · [KSH consumer price indices](https://www.ksh.hu/stadat_files/ara/en/ara0040.html)

## 4. Pipeline architecture and costs

1. **Ingestion and storage.** An AWS Lambda function collects leaflet HTML and stores new files in Amazon S3. KSH contributes a separate monthly series. The synthetic sales dataset is loaded separately.
2. **Transformation.** Extract leaflet validity dates and featured offers, standardize retailer and product fields, map food categories, and flag identifiable loyalty offers. Parse the KSH periods into monthly dates and keep the monthly observations. [Confirm where each transformation runs in the final implementation.]
3. **Integration and analysis.** Athena SQL aggregates featured offers by retailer, leaflet week, and category. The promotion review compares synthetic product-week sales with their baseline and brings in competitor category coverage at the relevant week and category level. KSH food inflation stays at monthly grain and is shown alongside the weekly analysis.
4. **Reporting.** A single Power BI page presents the category-share matrix, offer breakdowns, simulated sales review, KPI cards, and monthly food inflation history. The week slicer supports review of the weekly outputs.

The scheduled leaflet workflow uses EventBridge Scheduler. The monitoring Lambda checks the expected S3 completion record and can send an SNS email when ingestion misses its deadline. A late-completion test produced an email alert. [Add the schedule, time zone, check delay, and test evidence. Confirm whether monthly KSH scheduling and downstream refresh were deployed.]

### Operating costs

| Service | Main cost driver | Observed or estimated monthly cost |
| --- | --- | --- |
| AWS Lambda | Invocations, runtime, and memory | [Add amount] |
| Amazon S3 | Stored data and requests | [Add amount] |
| Amazon Athena | Data scanned by queries | [Add amount] |
| EventBridge Scheduler and Amazon SNS | Scheduled invocations and notifications | [Add amount] |

**Total:** [Add actual cost or labeled estimate.] Include the region, period, and assumptions used. Link the billing evidence or pricing sources used for the calculation.

## 5. KPI definitions

| KPI | Calculation | How the pipeline measures it | Reference to add or confirm |
| --- | --- | --- | --- |
| Category promotion share | Featured offers in the category ÷ all classified featured food offers for the same retailer and week × 100 | Athena groups leaflet offers by retailer, week, and food category. Power BI displays the shares in the matrix. | Link the leaflet KPI SQL and the definition of a featured food offer. |
| Units versus baseline (%) | (Simulated units sold − baseline units) ÷ baseline units × 100 | The promotion review compares simulated sales and baseline units at product-week level. For a dashboard total, use total units and total baseline units. [Verify the card measure.] | Link the synthetic data dictionary and the sales review SQL or DAX. |
| Gross profit versus baseline (HUF) | Simulated promotion gross profit − baseline gross profit | The promotion review calculates the difference per product-week. Negative differences identify promotions for follow-up. | Link the sales review SQL and document how each gross profit input is calculated. |

[Add the course or external references used to define these KPIs, if applicable. Confirm the zero-baseline treatment in SQL or DAX.]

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
