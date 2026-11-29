# Product Funnel & Retention Analytics | BigQuery · SQL · Python · Streamlit · LLM

Where do users drop off before buying, which users and channels convert, and do new users come back?
This project answers those product questions with **one year of real Google Analytics 360 data**
(903K sessions, 714K users, 366 daily tables) queried in **Google BigQuery**, plus an
**app analytics module** (Truecaller vs OTP login, exit screens, session duration, tap heatmaps)
and an **LLM-powered insights assistant** in an interactive dashboard.

**🔗 Live dashboard: https://sachin-funnel-analytics.streamlit.app**

![Funnel](images/funnel_overall.png)

## Business questions
1. **Funnel:** What share of sessions moves from *visit → product view → add to cart → checkout → purchase*, and where is the biggest drop-off?
2. **Segments:** How does conversion differ by device, channel, new vs returning users and product category? Is the desktop vs mobile gap statistically significant?
3. **Retention:** What share of new users return in week 1, 4 and 12, and how many sessions does it take before the first purchase?
4. **Experiments:** How big an A/B test is needed to prove a fix to the weakest step works?
5. **App flows (simulated):** Does Truecaller one-tap login beat phone + OTP? Where do users leave the app? Where do they tap?

## Key findings (real GA360 data)
<!-- FINDINGS:START -->
### Insights
1. **Scale:** 903,653 sessions from 714,167 users (2016-08-01 to 2017-08-01); overall session conversion was **1.28%** and revenue was **$1,780,149**.
2. **Biggest funnel leak:** Session → Product view, where **86.3%** of sessions drop off. Only 13.7% of sessions ever view a product, and 1.02% complete the full funnel.
3. **Cart → purchase:** 20.6% of sessions that add to cart go on to buy.
4. **Device gap:** desktop converts at **1.59%** vs mobile **0.41%** (3.9× higher). The difference is statistically significant (two-proportion z = 41.3, p < 0.001; 95% CI of the difference 1.13 to 1.22 percentage points).
5. **Retention:** on average only **2.8%** of new users return in week 1 and **0.9%** in week 4, so the store relies heavily on new-user acquisition.
6. **Channels:** Organic Search brings the most traffic (381,561 sessions), but **Referral** converts best (5.08%) while **Affiliates** converts worst (0.05%).
7. **Where mobile loses:** the widest mobile-vs-desktop gap is at **Checkout → Purchase** (34.0% on mobile vs 55.6% on desktop).
8. **Returning users are the buyers:** returning sessions convert at **3.53%** vs **0.64%** for new sessions (5.5×), and bring 74.9% of revenue from 22.2% of sessions.
9. **Time to first purchase:** only 49.2% of first-time buyers purchase in their very first session; 50.8% need at least one more visit, so bringing users back is directly tied to revenue.
10. **Category gap:** *Women's-T-Shirts* turns 45.8% of product views into add-to-carts, while *Backpacks* manages only 12.3% despite 9,470 viewing sessions.
11. **Timing:** traffic peaks around 10:00, but conversion is highest on Fri around 14:00 (2.67%); by day, Fri converts best (1.47%) and Sat worst (0.80%).
12. **More traffic, lower intent:** the 4-week average peaked at 26,654 sessions/week (week of 28 Nov 2016, +54% vs the yearly average) while 4-week conversion fell to 0.84% vs 1.27% overall.

### Recommendations
1. **Fix the Session → Product view step first:** improve product discovery from landing and home pages (search, recommendations, clearer navigation). It loses the most users, so even small gains there carry through the rest of the funnel.
2. **Validate with an A/B test, not a guess.** To detect a 10% relative lift on the Session → Product view rate (baseline 13.74%) at 95% confidence and 80% power, each variant needs about **10,263 sessions**, which is roughly **9 days** of current traffic at that step.
3. **Mobile Checkout → Purchase audit.** Mobile falls furthest behind desktop at Checkout → Purchase; simplify that mobile step (fewer form fields, wallet payments, sticky call-to-action) and track it weekly.
4. **Week-1 re-engagement.** Most new users never come back; trigger a reminder or offer within the first 7 days and measure the lift against the 2.8% week-1 baseline.
5. **Shift budget toward Referral**, and investigate why Affiliates traffic does not convert (landing pages, audience targeting).
6. **Re-engage returning users.** Returning sessions convert 5.5× better, so retention work (wish-lists, back-in-stock and cart reminders) pays off directly in revenue.
<!-- FINDINGS:END -->

Full tables and every chart: [`reports/results.md`](reports/results.md)

| Funnel by device | Retention curve |
|---|---|
| ![](images/funnel_by_device.png) | ![](images/retention_curve.png) |

| Channel conversion | Weekly traffic vs conversion |
|---|---|
| ![](images/channel_conversion.png) | ![](images/weekly_trend.png) |

| Day × hour | Time to first purchase |
|---|---|
| ![](images/hour_dow_heatmap.png) | ![](images/time_to_purchase.png) |

## App analytics module (simulated data)
The GA sample is a website, so it has no app login flow, screen names or touch coordinates. To practise
app-style product analytics, [`app_analytics/simulate_events.py`](app_analytics/simulate_events.py) generates a
**seeded, simulated event log** (20,000 users, ~700K events) for a fictional regional news & jobs app. Every rate is a
written-down assumption, so these numbers show the **method**, not real user behaviour. The DuckDB SQL in
[`sql/app/`](sql/app) analyses it exactly as one would analyse a real event table.

<!-- APP_FINDINGS:START -->
_Simulated: 20,000 users, 87,139 sessions, 702,836 events. Numbers reflect the assumptions in `app_analytics/simulate_events.py`; the SQL and method are the point._

1. **Truecaller vs OTP:** Truecaller users log in at **94%** (median 5s) vs **63%** for OTP (median 40s).
2. **Biggest OTP leak:** OTP sent → OTP entered (20% drop), i.e. users waiting for the SMS. Auto-read OTP or a WhatsApp OTP fallback targets exactly this step.
3. **Exit screens:** **apply_form** is the clearest friction point: 56% of its views end the session. **article** is the most common last-viewed screen (23% of all exits), a natural end to a reading session.
4. **Touch-point waste:** 27% of home-screen taps hit the non-clickable promo banner, with rage taps in 8,277 sessions. Make the banner tappable or move it below the feed.
5. **Session duration:** 39% of first sessions last under a minute vs 35% of returning sessions.
<!-- APP_FINDINGS:END -->

| Login funnel: Truecaller vs OTP | Home-screen tap heatmap |
|---|---|
| ![](images/app_login_funnel.png) | ![](images/app_tap_heatmap.png) |

| Exit screens | Session duration |
|---|---|
| ![](images/app_exit_screens.png) | ![](images/app_session_duration.png) |

## 🤖 LLM-powered insights assistant
The dashboard's **AI insights** panel sends a compact JSON of the page's metrics (never raw data) to an LLM through
the OpenAI-compatible Chat Completions API and returns 4 insights and 2 recommendations in plain English, each citing
a number. You can also ask a follow-up question. It defaults to **Google Gemini** (free tier) and also works with
Groq, OpenRouter or OpenAI. See [`llm_insights.py`](llm_insights.py).

## Dataset
| | |
|---|---|
| Source | `bigquery-public-data.google_analytics_sample.ga_sessions_*` (public, free to query) |
| Period | 1 Aug 2016 – 1 Aug 2017 (366 daily tables) |
| Grain | 1 row per session, with a nested `hits` array of page and e-commerce events |
| Key fields | `fullVisitorId`, `visitNumber`, `device.deviceCategory`, `channelGrouping`, `totals.*`, `hits.eCommerceAction.action_type`, `hits.product` |

## Approach
| # | File | What it does | Techniques |
|---|---|---|---|
| 1 | `sql/01_data_overview.sql` | Headline KPIs: users, sessions, revenue, conversion, bounce rate | Wildcard tables, `_TABLE_SUFFIX`, `COUNTIF`, `SAFE_DIVIDE` |
| 2 | `sql/02_funnel_overall.sql` | Strict session-level funnel from e-commerce hit events | `UNNEST` nested arrays, CTEs, conditional aggregation |
| 3 | `sql/03_funnel_by_device.sql` | Funnel split by desktop / mobile / tablet | Segmentation |
| 4 | `sql/04_retention_cohorts.sql` | Weekly new-user cohorts and week-N retention | `DATE_TRUNC`, `DATE_DIFF`, `FIRST_VALUE()` |
| 5 | `sql/05_channel_performance.sql` | Conversion, bounce rate and revenue by channel | Grouped KPIs |
| 6 | `sql/06_new_vs_returning.sql` | New vs returning sessions | Conditional aggregation |
| 7 | `sql/07_time_to_purchase.sql` | Sessions and days until a new user's first purchase | `ARRAY_AGG(... ORDER BY ... LIMIT 1)`, bucketing |
| 8 | `sql/08_category_funnel.sql` | Product view → add-to-cart rate by category | Double `UNNEST` (hits → products) |
| 9 | `sql/09_hour_dow_conversion.sql` | Sessions and conversion by day of week × hour | Correlated subquery on nested arrays |
| 10 | `sql/10_weekly_kpis.sql` | Weekly KPI trend with 4-week rolling metrics | Named `WINDOW`, rolling `AVG` / `SUM` |
| 11 | `analysis.py` | Two-proportion **z-test**, cohort retention curve, **A/B sample-size planner**, charts, report | pandas, SciPy, Matplotlib |
| 12 | `sql/app/*.sql` + `app_analytics/` | Login funnel by method, time-to-login, session duration, last-viewed screen, tap zones, rage taps | DuckDB, `ROW_NUMBER()`, `MIN_BY`, `QUANTILE_CONT`, `RANGE` window frames |
| 13 | `llm_insights.py` | LLM insights assistant | OpenAI-compatible API (Gemini) |
| 14 | `app.py` | Interactive Streamlit dashboard with 6 tabs | Streamlit, Plotly |

**Definitions**
- *Strict funnel:* a session counts at a step only if it also reached every earlier step.
- *Conversion rate:* sessions with ≥1 transaction ÷ all sessions.
- *Cohort:* the week of a user's first-ever visit (`visitNumber = 1`); a retention week counts only if all 7 days are inside the data window.

## How to run
```bash
pip install -r requirements.txt

# Real data (needs a free BigQuery sandbox project + `gcloud auth application-default login`)
python analysis.py --project YOUR_GCP_PROJECT_ID   # or just `python analysis.py` to reuse data/*.csv

# Simulated app analytics
python -m app_analytics.run_app_analysis

# Dashboard (add LLM_API_KEY to .streamlit/secrets.toml to enable AI insights)
streamlit run app.py
```
Query results are committed in `data/`, so the dashboard runs without BigQuery access.
Any file in `sql/` can also be pasted straight into the BigQuery console.

## Limitations
- The device comparison is **observational**, not a randomised A/B test: desktop and mobile users differ in intent, so the gap is not proof that the device *causes* it.
- In this GA export, purchase hits carry no product category, so the category funnel stops at add-to-cart.
- The app analytics module uses **simulated** data; its numbers reflect the stated assumptions.
- Sessions that cross midnight can appear twice in GA exports; the effect on rates is negligible.

## Project structure
```
├── sql/                     # BigQuery Standard SQL, one file per question
│   └── app/                 # DuckDB SQL for the simulated app event log
├── app_analytics/           # event simulator + app analytics runner
├── analysis.py              # stats tests, retention, sample-size planner, charts, report
├── llm_insights.py          # LLM insights assistant
├── app.py                   # Streamlit dashboard
├── data/                    # query results (CSV); data/app/ = simulated module
├── images/                  # charts
├── reports/                 # results.md, app_results.md
└── requirements.txt
```
