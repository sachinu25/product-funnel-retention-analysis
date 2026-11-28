# Product Funnel & Retention Analysis | BigQuery · SQL · Python

Where do users drop off before buying, which users and channels convert, and do new users come back?
This project answers those product questions using **one year of real Google Analytics 360 data**
from the Google Merchandise Store, queried directly in **Google BigQuery**.

**🔗 Live dashboard: https://sachin-product-funnel.streamlit.app**

![Funnel](images/funnel_overall.png)

## Business questions
1. **Funnel:** What share of sessions moves from *visit → product view → add to cart → checkout → purchase*, and where is the biggest drop-off?
2. **Segments:** How does conversion differ by **device**, and is the desktop vs. mobile gap statistically significant?
3. **Retention:** What share of new users return in week 1, week 4 and week 12 (weekly cohorts)?
4. **Acquisition:** Which channels bring volume, and which bring buyers?

## Dataset
| | |
|---|---|
| Source | `bigquery-public-data.google_analytics_sample.ga_sessions_*` (public, free to query) |
| Period | 1 Aug 2016 – 1 Aug 2017 (366 daily tables) |
| Grain | 1 row per session, with a nested `hits` array of page and e-commerce events |
| Key fields | `fullVisitorId`, `visitNumber`, `device.deviceCategory`, `channelGrouping`, `totals.*`, `hits.eCommerceAction.action_type` |

## Approach
| Step | File | What it does | SQL / Python used |
|---|---|---|---|
| 1 | `sql/01_data_overview.sql` | Headline KPIs: users, sessions, revenue, conversion, bounce rate | Wildcard tables, `_TABLE_SUFFIX`, `COUNTIF`, `SAFE_DIVIDE` |
| 2 | `sql/02_funnel_overall.sql` | Strict session-level funnel from e-commerce hit events | `UNNEST` nested arrays, CTEs, conditional aggregation |
| 3 | `sql/03_funnel_by_device.sql` | Funnel split by desktop / mobile / tablet | Same as above + segmentation |
| 4 | `sql/04_retention_cohorts.sql` | Weekly new-user cohorts and week-N retention | `DATE_TRUNC`, `DATE_DIFF`, `FIRST_VALUE()` window function |
| 5 | `sql/05_channel_performance.sql` | Conversion, bounce rate and revenue by acquisition channel | Grouped KPIs |
| 6 | `sql/06_new_vs_returning.sql` | Conversion and revenue: new vs. returning sessions | Conditional aggregation |
| 7 | `sql/07_time_to_purchase.sql` | Sessions and days until a new user's first purchase | `ARRAY_AGG(... ORDER BY ... LIMIT 1)`, CASE bucketing |
| 8 | `sql/08_category_funnel.sql` | Product-category funnel (view → cart → purchase) | Double `UNNEST` (hits → products) |
| 9 | `sql/09_hour_dow_conversion.sql` | Sessions and conversion by day of week × hour | Correlated subquery on nested arrays |
| 10 | `sql/10_daily_kpis.sql` | Daily KPI trend with 7-day rolling metrics | Named `WINDOW`, rolling `AVG`/`SUM` |
| 11 | `analysis.py` | Runs the queries, two-proportion **z-test** (desktop vs. mobile), retention curve, charts, report | pandas, SciPy, Matplotlib, `google-cloud-bigquery` |
| 12 | `analysis.py` | **A/B test sample-size planner** for the weakest funnel step (α = 0.05, power = 0.8) | SciPy |
| 13 | `app.py` | **Interactive Streamlit dashboard**: funnel by device, cohort heatmap, segments, trends, experiment planner | Streamlit, Plotly |

**Definitions**
- *Strict funnel:* a session counts at a step only if it also reached every earlier step.
- *Conversion rate:* sessions with ≥1 transaction ÷ all sessions.
- *Cohort:* the week of a user's first-ever visit (`visitNumber = 1`), so users who first visited before the dataset starts are excluded.
- *Retention (week N):* share of a cohort active again N weeks after their first week.

## Key findings
<!-- FINDINGS:START -->
_Generated automatically by `analysis.py` from the query results. Run the project (see below) to fill this section._
<!-- FINDINGS:END -->

Full tables and every chart: [`reports/results.md`](reports/results.md)

| Funnel by device | Channel conversion |
|---|---|
| ![](images/funnel_by_device.png) | ![](images/channel_conversion.png) |

| Retention curve | Retention heatmap |
|---|---|
| ![](images/retention_curve.png) | ![](images/retention_heatmap.png) |

## How to run
1. Create a free Google Cloud project with the [BigQuery sandbox](https://cloud.google.com/bigquery/docs/sandbox) (no credit card needed; these queries stay well inside the free 1 TB/month).
2. Authenticate locally:
   ```bash
   gcloud auth application-default login
   ```
3. Install dependencies and run:
   ```bash
   pip install -r requirements.txt
   python analysis.py --project YOUR_GCP_PROJECT_ID
   ```
   This saves query results to `data/`, charts to `images/`, the full write-up to `reports/results.md`, and refreshes the **Key findings** above.
   Re-run without `--project` to rebuild charts from the cached CSVs.
4. Launch the dashboard:
   ```bash
   streamlit run app.py
   ```

You can also paste any file from `sql/` straight into the BigQuery console.

## Limitations
- The device comparison is **observational**, not a randomised A/B test. It shows that desktop and mobile users convert differently, not that the device *causes* the difference (intent and traffic mix also differ).
- The GA sample is a single e-commerce store, so absolute rates won't transfer to other products; the **methods** (funnel, cohorts, segmentation, significance testing) do.
- Sessions that cross midnight can appear twice in GA exports; the effect on rates is negligible.

## Project structure
```
├── sql/                 # BigQuery Standard SQL, one file per question
├── analysis.py          # runs queries, stats tests, sample-size planner, charts, report
├── app.py               # interactive Streamlit dashboard
├── data/                # cached query results (CSV)
├── images/              # charts
├── reports/results.md   # full results write-up
└── requirements.txt
```
