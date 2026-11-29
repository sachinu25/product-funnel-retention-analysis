# Results: Product Funnel & Retention Analysis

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

## Funnel

| step         |   sessions | pct_of_sessions   | step_conversion   | drop_off   |
|:-------------|-----------:|:------------------|:------------------|:-----------|
| Session      |     902755 | 100.0%            |                   |            |
| Product view |     124053 | 13.7%             | 13.7%             | 86.3%      |
| Add to cart  |      44497 | 4.9%              | 35.9%             | 64.1%      |
| Checkout     |      17290 | 1.9%              | 38.9%             | 61.1%      |
| Purchase     |       9163 | 1.0%              | 53.0%             | 47.0%      |


![Funnel](../images/funnel_overall.png)

## Funnel by device

| device   |   sessions |   product_views |   add_to_cart |   checkouts |   purchases |   any_purchase_sessions |
|:---------|-----------:|----------------:|--------------:|------------:|------------:|------------------------:|
| desktop  |     663814 |           94598 |         36189 |       15087 |        8386 |                   10527 |
| mobile   |     208530 |           25815 |          7233 |        1923 |         654 |                     856 |
| tablet   |      30411 |            3640 |          1075 |         280 |         123 |                     168 |


![Funnel by device](../images/funnel_by_device.png)

## Retention

Average retention (weighted by cohort size):


|   week | retention   |
|-------:|:------------|
|      0 | 100.00%     |
|      1 | 2.82%       |
|      2 | 1.48%       |
|      3 | 1.12%       |
|      4 | 0.87%       |
|      5 | 0.58%       |
|      6 | 0.45%       |
|      7 | 0.34%       |
|      8 | 0.29%       |
|      9 | 0.26%       |
|     10 | 0.20%       |
|     11 | 0.18%       |
|     12 | 0.15%       |


![Retention curve](../images/retention_curve.png)

![Retention heatmap](../images/retention_heatmap.png)


## Channels

| channel        |   sessions |   converting_sessions |   conversion_rate |   bounce_rate |   avg_pageviews |   revenue_usd |
|:---------------|-----------:|----------------------:|------------------:|--------------:|----------------:|--------------:|
| Organic Search |     381561 |                  3443 |            0.009  |        0.4832 |            4.11 |     377076    |
| Social         |     226117 |                   104 |            0.0005 |        0.6524 |            1.76 |       8396.78 |
| Direct         |     143026 |                  2061 |            0.0144 |        0.4956 |            4.09 |     498530    |
| Referral       |     104838 |                  5322 |            0.0508 |        0.2598 |            6.75 |     717600    |
| Paid Search    |      25326 |                   469 |            0.0185 |        0.3801 |            5.37 |      47543.4  |
| Affiliates     |      16403 |                     9 |            0.0005 |        0.5305 |            2.89 |        654.38 |
| Display        |       6262 |                   143 |            0.0228 |        0.3587 |            5.46 |     130337    |
| (Other)        |        120 |                     1 |            0.0083 |        0.4667 |            3.68 |         11.99 |


![Channels](../images/channel_conversion.png)


## New vs. returning

| user_type   |   sessions |   converting_sessions |   conversion_rate |   avg_pageviews |      revenue_usd |   revenue_per_converting_session_usd |
|:------------|-----------:|----------------------:|------------------:|----------------:|-----------------:|-------------------------------------:|
| New         |     703060 |                  4475 |            0.0064 |            3.41 | 447464           |                                99.99 |
| Returning   |     200593 |                  7077 |            0.0353 |            5.39 |      1.33268e+06 |                               188.31 |


## Time to first purchase

|   bucket_order | sessions_to_first_purchase   |   buyers |   avg_days_to_purchase |
|---------------:|:-----------------------------|---------:|-----------------------:|
|              1 | 1st session                  |     4466 |                    0.5 |
|              2 | 2nd session                  |     2182 |                    8   |
|              3 | 3rd-5th                      |     1930 |                   18.1 |
|              4 | 6th-10th                     |      415 |                   33   |
|              5 | 11th+                        |       93 |                   66   |


![Time to purchase](../images/time_to_purchase.png)

## Product categories

| category                                   |   view_sessions |   cart_sessions |   view_to_cart_rate |
|:-------------------------------------------|----------------:|----------------:|--------------------:|
| Home/Apparel/Men's/Men's-T-Shirts/         |           16508 |            6230 |              0.3774 |
| Home/Shop by Brand/YouTube/                |           12481 |            3613 |              0.2895 |
| Home/Apparel/Men's/Men's-Outerwear/        |            9969 |            2267 |              0.2274 |
| Home/Bags/Backpacks/                       |            9470 |            1164 |              0.1229 |
| Home/Bags/                                 |            8447 |            1487 |              0.176  |
| Home/Electronics/                          |            7782 |            1409 |              0.1811 |
| Home/Accessories/Stickers/                 |            6589 |            2645 |              0.4014 |
| Home/Office/                               |            6422 |            2394 |              0.3728 |
| Home/Drinkware/                            |            6305 |            2198 |              0.3486 |
| Home/Drinkware/Water Bottles and Tumblers/ |            5181 |            2087 |              0.4028 |
| Home/Accessories/Fun/                      |            5045 |            1673 |              0.3316 |
| Home/Apparel/Women's/Women's-T-Shirts/     |            4940 |            2261 |              0.4577 |
| Home/Apparel/Headgear/                     |            4813 |            1598 |              0.332  |
| Home/Apparel/Men's/                        |            4714 |            1593 |              0.3379 |
| Home/Electronics/Audio/                    |            4678 |             769 |              0.1644 |


![Categories](../images/category_cart_rate.png)

## Day x hour

![Day x hour](../images/hour_dow_heatmap.png)

## Weekly trend

![Weekly trend](../images/weekly_trend.png)


## Experiment design

Baseline Session → Product view rate: 13.74%. Target: +10% relative (15.12%). Alpha 0.05 (two-sided), power 0.80. Required: 10,263 sessions per variant (~9 days at current traffic).
