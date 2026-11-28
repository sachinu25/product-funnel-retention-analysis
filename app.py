"""
Interactive dashboard for the Product Funnel & Retention Analysis.
Run locally:  streamlit run app.py
Reads the query results cached in data/ (created by analysis.py).
"""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analysis import ab_sample_size, funnel_table, retention_matrix, short_category, two_proportion_ztest

DATA = Path(__file__).resolve().parent / "data"
BLUE, GREY, RED = "#2563eb", "#94a3b8", "#dc2626"

st.set_page_config(page_title="Product Funnel & Retention", page_icon="📊", layout="wide")


@st.cache_data
def load(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / f"{name}.csv")


try:
    ov = load("overview").iloc[0]
except FileNotFoundError:
    st.title("📊 Product Funnel & Retention Analysis")
    st.info(
        "The BigQuery results for this dashboard are being refreshed. Please check back shortly. "
        "Code and SQL: [github.com/sachinu25/product-funnel-retention-analysis]"
        "(https://github.com/sachinu25/product-funnel-retention-analysis)"
    )
    st.stop()

funnel, dev, ret, ch = load("funnel"), load("funnel_device"), load("retention"), load("channels")
nvr, ttp, cat, hd, daily = (load(n) for n in ["new_vs_returning", "time_to_purchase", "categories", "hour_dow", "daily"])
daily["day"] = pd.to_datetime(daily["day"])

st.title("📊 Product Funnel & Retention Analysis")
st.caption(
    f"Google Merchandise Store · GA360 sample on BigQuery · {ov['start_date']} to {ov['end_date']}"
)

# ---------------------------------------------------------------- KPI row
k = st.columns(5)
k[0].metric("Users", f"{int(ov['users']):,}")
k[1].metric("Sessions", f"{int(ov['sessions']):,}")
k[2].metric("Conversion rate", f"{ov['session_conversion_rate']:.2%}")
k[3].metric("Revenue", f"${ov['revenue_usd']:,.0f}")
k[4].metric("Bounce rate", f"{ov['bounce_rate']:.1%}")

tab_funnel, tab_ret, tab_seg, tab_trend, tab_ab = st.tabs(
    ["🔻 Funnel", "🔁 Retention", "🧩 Segments", "📈 Trends", "🧪 Experiment planner"]
)

# ---------------------------------------------------------------- Funnel
with tab_funnel:
    device = st.radio("Device", ["All"] + dev["device"].tolist(), horizontal=True)
    row = funnel.iloc[0] if device == "All" else dev.set_index("device").loc[device]
    f = funnel_table(row)
    worst = f["step_conversion"].iloc[1:].idxmin()

    c1, c2 = st.columns([3, 2])
    fig = go.Figure(go.Funnel(
        y=f["step"], x=f["sessions"], textinfo="value+percent initial",
        marker={"color": [RED if i == worst else BLUE for i in f.index]},
    ))
    fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=380, title="Strict session funnel (red = biggest drop)")
    c1.plotly_chart(fig, width="stretch")

    show = f.copy()
    for c in ["pct_of_sessions", "step_conversion", "drop_off"]:
        show[c] = show[c].map(lambda v: "" if pd.isna(v) else f"{v:.1%}")
    c2.dataframe(show, hide_index=True, width="stretch")
    c2.info(f"Biggest leak: **{f.loc[worst - 1, 'step']} → {f.loc[worst, 'step']}** "
            f"({f.loc[worst, 'drop_off']:.1%} drop-off)")

    dv = dev.set_index("device")
    if {"desktop", "mobile"} <= set(dv.index):
        t = two_proportion_ztest(dv.loc["desktop", "any_purchase_sessions"], dv.loc["desktop", "sessions"],
                                 dv.loc["mobile", "any_purchase_sessions"], dv.loc["mobile", "sessions"])
        p_txt = "p < 0.001" if t["p_value"] < 0.001 else f"p = {t['p_value']:.3f}"
        st.markdown(
            f"**Desktop vs mobile:** {t['p1']:.2%} vs {t['p2']:.2%} conversion ({t['lift']:.1f}×) · "
            f"z = {t['z']:.1f}, {p_txt} · 95% CI of difference {t['ci'][0]:.2%} to {t['ci'][1]:.2%}"
        )

# ---------------------------------------------------------------- Retention
with tab_ret:
    mat = retention_matrix(ret, pd.to_datetime(ov["end_date"]))
    sizes = ret.drop_duplicates("cohort_week").assign(cohort_week=lambda d: pd.to_datetime(d["cohort_week"]))
    sizes = sizes.set_index("cohort_week")["cohort_size"].reindex(mat.index)
    curve = pd.Series({w: (mat.loc[mat[w].notna(), w] * sizes[mat[w].notna()]).sum() / sizes[mat[w].notna()].sum()
                       for w in mat.columns})
    c1, c2, c3 = st.columns(3)
    c1.metric("Week-1 retention", f"{curve[1]:.2%}")
    c2.metric("Week-4 retention", f"{curve[4]:.2%}")
    c3.metric("Week-12 retention", f"{curve[12]:.2%}")

    heat = mat.drop(columns=0)
    fig = px.imshow(heat.values, x=[f"W{c}" for c in heat.columns], y=[d.strftime("%Y-%m-%d") for d in heat.index],
                    color_continuous_scale="Blues", aspect="auto", labels=dict(color="Retention"))
    fig.update_layout(height=700, title="Weekly cohort retention (cohort = week of first visit)",
                      coloraxis_colorbar=dict(tickformat=".1%"))
    st.plotly_chart(fig, width="stretch")

    share = ttp["buyers"] / ttp["buyers"].sum()
    fig = px.bar(ttp, x="sessions_to_first_purchase", y=share, text=share.map(lambda v: f"{v:.0%}"),
                 hover_data=["buyers", "avg_days_to_purchase"], labels={"y": "Share of first-time buyers"},
                 title="Which session do new users first buy in?", color_discrete_sequence=[BLUE])
    fig.update_layout(yaxis_tickformat=".0%")
    st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------- Segments
with tab_seg:
    c1, c2 = st.columns(2)
    fig = px.bar(ch.sort_values("conversion_rate"), x="conversion_rate", y="channel", orientation="h",
                 hover_data=["sessions", "revenue_usd", "bounce_rate"], title="Conversion by acquisition channel",
                 color_discrete_sequence=[BLUE])
    fig.update_layout(xaxis_tickformat=".1%")
    c1.plotly_chart(fig, width="stretch")

    fig = px.bar(nvr, x="user_type", y="conversion_rate", text=nvr["conversion_rate"].map(lambda v: f"{v:.2%}"),
                 hover_data=["sessions", "revenue_usd"], title="New vs returning sessions",
                 color_discrete_sequence=[BLUE])
    fig.update_layout(yaxis_tickformat=".1%")
    c2.plotly_chart(fig, width="stretch")

    cat2 = cat.assign(label=cat["category"].map(short_category)).sort_values("view_to_cart_rate")
    fig = px.bar(cat2, x="view_to_cart_rate", y="label", orientation="h",
                 hover_data=["view_sessions", "cart_sessions", "purchase_sessions", "revenue_usd"],
                 title="View → add-to-cart rate by product category", color_discrete_sequence=[BLUE])
    fig.update_layout(xaxis_tickformat=".0%", yaxis_title=None)
    st.plotly_chart(fig, width="stretch")

    metric = st.radio("Day × hour heatmap", ["sessions", "conversion_rate"], horizontal=True)
    order = hd.drop_duplicates("dow_num").sort_values("dow_num")["day_of_week"].tolist()
    m = hd.pivot(index="day_of_week", columns="hour", values=metric).reindex(order).reindex(columns=range(24))
    fig = px.imshow(m.values, x=list(range(24)), y=order, color_continuous_scale="Blues", aspect="auto",
                    labels=dict(x="Hour (local)", color=metric))
    if metric == "conversion_rate":
        fig.update_layout(coloraxis_colorbar=dict(tickformat=".1%"))
    st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------- Trends
with tab_trend:
    rng = st.slider("Date range", min_value=daily["day"].min().date(), max_value=daily["day"].max().date(),
                    value=(daily["day"].min().date(), daily["day"].max().date()))
    d = daily[(daily["day"].dt.date >= rng[0]) & (daily["day"].dt.date <= rng[1])]
    fig = go.Figure()
    fig.add_scatter(x=d["day"], y=d["sessions"], name="Daily sessions", line=dict(color=GREY, width=1))
    fig.add_scatter(x=d["day"], y=d["sessions_7d_avg"], name="7-day avg", line=dict(color=BLUE, width=3))
    fig.add_scatter(x=d["day"], y=d["conversion_rate_7d"], name="7-day conversion", yaxis="y2",
                    line=dict(color=RED, width=2))
    fig.update_layout(height=450, title="Traffic vs conversion",
                      yaxis=dict(title="Sessions"),
                      yaxis2=dict(title="Conversion (7-day)", overlaying="y", side="right", tickformat=".1%"))
    st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------- Experiment planner
with tab_ab:
    st.markdown("How many sessions would an A/B test need to prove a fix to one funnel step works?")
    f = funnel_table(funnel.iloc[0])
    step = st.selectbox("Funnel step", [f"{f.loc[i - 1, 'step']} → {f.loc[i, 'step']}" for i in range(1, len(f))])
    i = [f"{f.loc[j - 1, 'step']} → {f.loc[j, 'step']}" for j in range(1, len(f))].index(step) + 1
    base = f.loc[i, "step_conversion"]
    c1, c2, c3 = st.columns(3)
    lift = c1.slider("Minimum lift to detect (relative)", 0.02, 0.50, 0.10, 0.01, format="%.2f")
    alpha = c2.selectbox("Significance level (α)", [0.05, 0.01, 0.10])
    power = c3.selectbox("Power", [0.80, 0.90])
    n = ab_sample_size(base, lift, alpha, power)
    per_day = f.loc[i - 1, "sessions"] / len(daily)
    a, b, c = st.columns(3)
    a.metric("Baseline rate", f"{base:.2%}", f"target {base * (1 + lift):.2%}")
    b.metric("Sessions per variant", f"{n:,}")
    c.metric("Days needed (50/50 split)", f"{int(np.ceil(2 * n / per_day))}")

st.caption("Built with BigQuery SQL, pandas, SciPy and Streamlit · github.com/sachinu25/product-funnel-retention-analysis")
