"""
Product Funnel & Retention Analysis
Google Merchandise Store (GA360 sample) on Google BigQuery.

Usage
-----
  # 1) Pull data from BigQuery (needs a GCP project; the free BigQuery sandbox works)
  python analysis.py --project YOUR_GCP_PROJECT_ID

  # 2) Re-run analysis from the cached CSVs in data/ (no BigQuery needed)
  python analysis.py

Outputs
-------
  data/*.csv           query results
  images/*.png         charts
  reports/results.md   full write-up with numbers
  README.md            "Key Findings" section is refreshed automatically
"""

import argparse
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parent
SQL_DIR = ROOT / "sql"
DATA_DIR = ROOT / "data"
IMG_DIR = ROOT / "images"
REPORT_DIR = ROOT / "reports"
README = ROOT / "README.md"

QUERIES = {
    "overview": "01_data_overview.sql",
    "funnel": "02_funnel_overall.sql",
    "funnel_device": "03_funnel_by_device.sql",
    "retention": "04_retention_cohorts.sql",
    "channels": "05_channel_performance.sql",
    "new_vs_returning": "06_new_vs_returning.sql",
    "time_to_purchase": "07_time_to_purchase.sql",
    "categories": "08_category_funnel.sql",
    "hour_dow": "09_hour_dow_conversion.sql",
    "weekly": "10_weekly_kpis.sql",
}

STEPS = ["sessions", "product_views", "add_to_cart", "checkouts", "purchases"]
STEP_LABELS = ["Session", "Product view", "Add to cart", "Checkout", "Purchase"]

COLORS = {"primary": "#2563eb", "muted": "#94a3b8", "accent": "#dc2626"}
plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False})


# --------------------------------------------------------------------------- data
def run_queries(project: str) -> None:
    from google.cloud import bigquery  # imported lazily so cached mode needs no GCP libs

    client = bigquery.Client(project=project)
    DATA_DIR.mkdir(exist_ok=True)
    for name, fname in QUERIES.items():
        print(f"Running {fname} ...")
        df = client.query((SQL_DIR / fname).read_text()).to_dataframe()
        df.to_csv(DATA_DIR / f"{name}.csv", index=False)
    print("Query results saved to data/")


def load_data() -> dict:
    missing = [n for n in QUERIES if not (DATA_DIR / f"{n}.csv").exists()]
    if missing:
        raise SystemExit(
            f"Missing cached data for {missing}. Run once with --project YOUR_GCP_PROJECT_ID first."
        )
    return {n: pd.read_csv(DATA_DIR / f"{n}.csv") for n in QUERIES}


# ----------------------------------------------------------------------- analysis
def funnel_table(row: pd.Series) -> pd.DataFrame:
    counts = [int(row[s]) for s in STEPS]
    df = pd.DataFrame({"step": STEP_LABELS, "sessions": counts})
    df["pct_of_sessions"] = df["sessions"] / df["sessions"].iloc[0]
    df["step_conversion"] = df["sessions"] / df["sessions"].shift(1)
    df["drop_off"] = 1 - df["step_conversion"]
    return df


def two_proportion_ztest(x1, n1, x2, n2):
    """Two-sided z-test for difference in proportions + 95% CI of the difference."""
    p1, p2 = x1 / n1, x2 / n2
    pooled = (x1 + x2) / (n1 + n2)
    se_pooled = np.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se_pooled
    p_value = 2 * (1 - norm.cdf(abs(z)))
    se_diff = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    ci = (p1 - p2 - 1.96 * se_diff, p1 - p2 + 1.96 * se_diff)
    return {"p1": p1, "p2": p2, "diff": p1 - p2, "z": z, "p_value": p_value, "ci": ci, "lift": p1 / p2 if p2 else np.nan}


def ab_sample_size(p_base, rel_lift=0.10, alpha=0.05, power=0.80):
    """Sessions needed per variant to detect a relative lift in a conversion rate (two-sided)."""
    p_new = p_base * (1 + rel_lift)
    z_a, z_b = norm.ppf(1 - alpha / 2), norm.ppf(power)
    p_bar = (p_base + p_new) / 2
    n = (z_a * np.sqrt(2 * p_bar * (1 - p_bar)) + z_b * np.sqrt(p_base * (1 - p_base) + p_new * (1 - p_new))) ** 2
    return int(np.ceil(n / (p_new - p_base) ** 2))


def retention_matrix(ret: pd.DataFrame, end_date: pd.Timestamp) -> pd.DataFrame:
    ret = ret.copy()
    ret["cohort_week"] = pd.to_datetime(ret["cohort_week"])
    mat = ret.pivot(index="cohort_week", columns="week_number", values="retention_rate")
    mat = mat.reindex(columns=range(0, 13))
    # Cells the data could have observed but nobody returned -> 0; unobservable cells stay NaN.
    for cohort in mat.index:
        for wk in mat.columns:
            # a week counts only if all 7 days of it are inside the data window
            observable = cohort + pd.Timedelta(weeks=wk + 1) - pd.Timedelta(days=1) <= end_date
            if observable and pd.isna(mat.loc[cohort, wk]):
                mat.loc[cohort, wk] = 0.0
            elif not observable:
                mat.loc[cohort, wk] = np.nan
    return mat


def weighted_retention_curve(ret: pd.DataFrame, mat: pd.DataFrame) -> pd.Series:
    sizes = ret.drop_duplicates("cohort_week").copy()
    sizes["cohort_week"] = pd.to_datetime(sizes["cohort_week"])
    sizes = sizes.set_index("cohort_week")["cohort_size"].reindex(mat.index)
    curve = {}
    for wk in mat.columns:
        observed = mat[wk].notna()
        curve[wk] = (mat.loc[observed, wk] * sizes[observed]).sum() / sizes[observed].sum()
    return pd.Series(curve)


# ------------------------------------------------------------------------- charts
def chart_funnel(f: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8, 4))
    worst = f["step_conversion"].iloc[1:].idxmin()
    colors = [COLORS["accent"] if i == worst else COLORS["primary"] for i in f.index]
    ax.barh(f["step"][::-1], f["sessions"][::-1], color=colors[::-1])
    for i, (n, pct) in enumerate(zip(f["sessions"][::-1], f["pct_of_sessions"][::-1])):
        ax.text(n, i, f"  {n:,.0f} ({pct:.1%})", va="center", fontsize=9)
    ax.set_xlabel("Sessions")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_title("Conversion funnel (red = biggest step drop-off)")
    ax.set_xlim(0, f["sessions"].max() * 1.3)
    fig.tight_layout()
    fig.savefig(IMG_DIR / "funnel_overall.png")
    plt.close(fig)


def chart_funnel_by_device(dev: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(len(STEP_LABELS) - 1)
    width = 0.8 / len(dev)
    for i, (_, row) in enumerate(dev.iterrows()):
        f = funnel_table(row)
        ax.bar(x + i * width, f["step_conversion"].iloc[1:], width, label=row["device"])
    ax.set_xticks(x + width * (len(dev) - 1) / 2)
    ax.set_xticklabels([f"→ {s}" for s in STEP_LABELS[1:]])
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_ylabel("Step conversion rate")
    ax.set_title("Step-by-step conversion by device")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(IMG_DIR / "funnel_by_device.png")
    plt.close(fig)


def chart_retention_heatmap(mat: pd.DataFrame) -> None:
    show = mat.drop(columns=0)
    fig, ax = plt.subplots(figsize=(10, max(4, 0.28 * len(show))))
    im = ax.imshow(show.values, aspect="auto", cmap="Blues", vmin=0, vmax=np.nanmax(show.values))
    ax.set_xticks(range(show.shape[1]))
    ax.set_xticklabels([f"W{c}" for c in show.columns])
    ax.set_yticks(range(len(show)))
    ax.set_yticklabels([d.strftime("%Y-%m-%d") for d in show.index], fontsize=7)
    ax.set_xlabel("Weeks since first visit")
    ax.set_ylabel("Cohort (week of first visit)")
    ax.set_title("Weekly retention by cohort")
    fig.colorbar(im, ax=ax, format=plt.FuncFormatter(lambda v, _: f"{v:.1%}"))
    fig.tight_layout()
    fig.savefig(IMG_DIR / "retention_heatmap.png")
    plt.close(fig)


def chart_retention_curve(curve: pd.Series) -> None:
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.plot(curve.index[1:], curve.values[1:], marker="o", color=COLORS["primary"])
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.1%}"))
    ax.set_xlabel("Weeks since first visit")
    ax.set_ylabel("Users returning")
    ax.set_title("Average retention curve (weighted by cohort size)")
    fig.tight_layout()
    fig.savefig(IMG_DIR / "retention_curve.png")
    plt.close(fig)


def chart_channels(ch: pd.DataFrame) -> None:
    ch = ch.sort_values("conversion_rate")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(ch["channel"], ch["conversion_rate"], color=COLORS["primary"])
    for i, (cr, s) in enumerate(zip(ch["conversion_rate"], ch["sessions"])):
        ax.text(cr, i, f"  {cr:.2%}  ({s:,} sessions)", va="center", fontsize=8)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.1%}"))
    ax.set_xlim(0, ch["conversion_rate"].max() * 1.5)
    ax.set_title("Session conversion rate by acquisition channel")
    fig.tight_layout()
    fig.savefig(IMG_DIR / "channel_conversion.png")
    plt.close(fig)


def full_weeks(weekly: pd.DataFrame, end_date) -> pd.DataFrame:
    """Drop the last week if the data window ends before it is complete."""
    w = weekly.copy()
    w["week"] = pd.to_datetime(w["week"])
    return w[w["week"] + pd.Timedelta(days=6) <= pd.to_datetime(end_date)]


def chart_weekly(weekly: pd.DataFrame) -> None:
    daily = weekly.rename(columns={"week": "day"})
    fig, ax1 = plt.subplots(figsize=(10, 4))
    ax1.plot(daily["day"], daily["sessions"], color=COLORS["muted"], lw=1, label="Weekly sessions")
    ax1.plot(daily["day"], daily["sessions_4w_avg"], color=COLORS["primary"], lw=2, label="4-week avg sessions")
    ax1.set_ylabel("Sessions")
    ax2 = ax1.twinx()
    ax2.plot(daily["day"], daily["conversion_rate_4w"], color=COLORS["accent"], lw=2, label="4-week conversion rate")
    ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.1%}"))
    ax2.set_ylabel("Conversion rate (4-week)")
    ax2.spines["right"].set_visible(True)
    lines = ax1.get_legend_handles_labels()[0] + ax2.get_legend_handles_labels()[0]
    labels = ax1.get_legend_handles_labels()[1] + ax2.get_legend_handles_labels()[1]
    ax1.legend(lines, labels, frameon=False, loc="upper left", fontsize=8)
    ax1.set_title("Weekly traffic vs. conversion")
    fig.tight_layout()
    fig.savefig(IMG_DIR / "weekly_trend.png")
    plt.close(fig)


def chart_hour_dow(hd: pd.DataFrame) -> None:
    order = hd.drop_duplicates("dow_num").sort_values("dow_num")["day_of_week"].tolist()
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
    for ax, col, title, fmt in [
        (axes[0], "sessions", "Sessions by day x hour", lambda v, _: f"{v:,.0f}"),
        (axes[1], "conversion_rate", "Conversion rate by day x hour", lambda v, _: f"{v:.1%}"),
    ]:
        m = hd.pivot(index="day_of_week", columns="hour", values=col).reindex(order).reindex(columns=range(24))
        im = ax.imshow(m.values, aspect="auto", cmap="Blues")
        ax.set_yticks(range(len(order)))
        ax.set_yticklabels(order)
        ax.set_xticks(range(0, 24, 3))
        ax.set_xlabel("Hour of day (local)")
        ax.set_title(title)
        fig.colorbar(im, ax=ax, format=plt.FuncFormatter(fmt))
    fig.tight_layout()
    fig.savefig(IMG_DIR / "hour_dow_heatmap.png")
    plt.close(fig)


def short_category(c: str) -> str:
    parts = [p for p in str(c).split("/") if p and p.lower() != "home"]
    return parts[-1] if parts else str(c)


def chart_categories(cat: pd.DataFrame) -> None:
    cat = cat.copy()
    cat["label"] = cat["category"].map(short_category)
    cat = cat.sort_values("view_to_cart_rate")
    fig, ax = plt.subplots(figsize=(8, 0.35 * len(cat) + 1.2))
    ax.barh(cat["label"], cat["view_to_cart_rate"], color=COLORS["primary"])
    for i, (r, v) in enumerate(zip(cat["view_to_cart_rate"], cat["view_sessions"])):
        ax.text(r, i, f"  {r:.1%}  ({v:,} viewing sessions)", va="center", fontsize=8)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_xlim(0, cat["view_to_cart_rate"].max() * 1.6)
    ax.set_title("View → add-to-cart rate by product category")
    fig.tight_layout()
    fig.savefig(IMG_DIR / "category_cart_rate.png")
    plt.close(fig)


def chart_time_to_purchase(ttp: pd.DataFrame) -> None:
    ttp = ttp.sort_values("bucket_order")
    fig, ax = plt.subplots(figsize=(7, 3.5))
    share = ttp["buyers"] / ttp["buyers"].sum()
    ax.bar(ttp["sessions_to_first_purchase"], share, color=COLORS["primary"])
    for i, (sh, d) in enumerate(zip(share, ttp["avg_days_to_purchase"])):
        ax.text(i, sh, f"{sh:.0%}\n~{d:.0f} days", ha="center", va="bottom", fontsize=8)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_ylim(0, share.max() * 1.3)
    ax.set_ylabel("Share of first-time buyers")
    ax.set_title("Which session do new users first buy in?")
    fig.tight_layout()
    fig.savefig(IMG_DIR / "time_to_purchase.png")
    plt.close(fig)


# ------------------------------------------------------------------------ report
def pct(x, digits=1):
    return f"{x:.{digits}%}"


def build_findings(d: dict) -> tuple[str, str]:
    ov = d["overview"].iloc[0]
    f = funnel_table(d["funnel"].iloc[0])
    dev = d["funnel_device"]
    ch = d["channels"]

    # Funnel
    worst_idx = f["step_conversion"].iloc[1:].idxmin()
    worst_step = f"{f.loc[worst_idx - 1, 'step']} → {f.loc[worst_idx, 'step']}"
    worst_drop = f.loc[worst_idx, "drop_off"]
    cart_to_purchase = f.loc[4, "sessions"] / f.loc[2, "sessions"] if f.loc[2, "sessions"] else np.nan

    # Device significance test (desktop vs mobile, any purchase in session)
    dv = dev.set_index("device")
    test = None
    if {"desktop", "mobile"} <= set(dv.index):
        test = two_proportion_ztest(
            dv.loc["desktop", "any_purchase_sessions"], dv.loc["desktop", "sessions"],
            dv.loc["mobile", "any_purchase_sessions"], dv.loc["mobile", "sessions"],
        )

    # Retention
    end_date = pd.to_datetime(ov["end_date"])
    mat = retention_matrix(d["retention"], end_date)
    curve = weighted_retention_curve(d["retention"], mat)

    # Channels (ignore tiny channels)
    big = ch[ch["sessions"] >= 1000].sort_values("conversion_rate", ascending=False)
    best, worst_ch = big.iloc[0], big.iloc[-1]
    top_volume = ch.sort_values("sessions", ascending=False).iloc[0]

    insights = [
        f"**Scale:** {int(ov['sessions']):,} sessions from {int(ov['users']):,} users "
        f"({ov['start_date']} to {ov['end_date']}); overall session conversion was "
        f"**{pct(ov['session_conversion_rate'], 2)}** and revenue was **${ov['revenue_usd']:,.0f}**.",
        f"**Biggest funnel leak:** {worst_step}, where **{pct(worst_drop)}** of sessions drop off. "
        f"Only {pct(f.loc[1, 'pct_of_sessions'])} of sessions ever view a product, and "
        f"{pct(f.loc[4, 'pct_of_sessions'], 2)} complete the full funnel.",
        f"**Cart → purchase:** {pct(cart_to_purchase)} of sessions that add to cart go on to buy.",
    ]
    if test:
        sig = "statistically significant" if test["p_value"] < 0.05 else "not statistically significant"
        p_text = "p < 0.001" if test["p_value"] < 0.001 else f"p = {test['p_value']:.3f}"
        insights.append(
            f"**Device gap:** desktop converts at **{pct(test['p1'], 2)}** vs mobile **{pct(test['p2'], 2)}** "
            f"({test['lift']:.1f}× higher). The difference is {sig} "
            f"(two-proportion z = {test['z']:.1f}, {p_text}; 95% CI of the difference "
            f"{test['ci'][0] * 100:.2f} to {test['ci'][1] * 100:.2f} percentage points)."
        )
    insights += [
        f"**Retention:** on average only **{pct(curve[1])}** of new users return in week 1 and "
        f"**{pct(curve[4])}** in week 4, so the store relies heavily on new-user acquisition.",
        f"**Channels:** {top_volume['channel']} brings the most traffic ({int(top_volume['sessions']):,} sessions), "
        f"but **{best['channel']}** converts best ({pct(best['conversion_rate'], 2)}) while "
        f"**{worst_ch['channel']}** converts worst ({pct(worst_ch['conversion_rate'], 2)}).",
    ]

    step_actions = {
        "Product view": "improve product discovery from landing and home pages (search, recommendations, clearer navigation)",
        "Add to cart": "strengthen product pages (price clarity, reviews, stock and delivery info, a prominent add-to-cart button)",
        "Checkout": "reduce cart abandonment (show total cost early, shipping-cost transparency, cart reminders)",
        "Purchase": "simplify checkout (guest checkout, fewer form fields, more payment options)",
    }
    recs = [
        f"**Fix the {worst_step} step first:** {step_actions[f.loc[worst_idx, 'step']]}. It loses the most "
        "users, so even small gains there carry through the rest of the funnel.",
    ]
    if test and test["p_value"] < 0.05 and test["diff"] > 0:
        fd, fm = funnel_table(dv.loc["desktop"]), funnel_table(dv.loc["mobile"])
        ratio = (fm["step_conversion"] / fd["step_conversion"]).iloc[1:]
        k = ratio.idxmin()
        gap_step = f"{fd.loc[k - 1, 'step']} → {fd.loc[k, 'step']}"
        insights.append(
            f"**Where mobile loses:** the widest mobile-vs-desktop gap is at **{gap_step}** "
            f"({pct(fm.loc[k, 'step_conversion'])} on mobile vs {pct(fd.loc[k, 'step_conversion'])} on desktop)."
        )
        recs.append(
            f"**Mobile {gap_step} audit.** Mobile falls furthest behind desktop at {gap_step}; "
            "simplify that mobile step (fewer form fields, wallet payments, sticky call-to-action) and track it weekly."
        )
    recs += [
        "**Week-1 re-engagement.** Most new users never come back; trigger a reminder or offer within the first "
        f"7 days and measure the lift against the {pct(curve[1])} week-1 baseline.",
        f"**Shift budget toward {best['channel']}**, and investigate why {worst_ch['channel']} traffic does not "
        "convert (landing pages, audience targeting).",
    ]

    findings_md = "### Insights\n" + "\n".join(f"{i + 1}. {s}" for i, s in enumerate(insights))
    findings_md += "\n\n### Recommendations\n" + "\n".join(f"{i + 1}. {s}" for i, s in enumerate(recs))

    # Detailed report
    report = ["# Results: Product Funnel & Retention Analysis\n", findings_md, "\n## Funnel\n"]
    ft = f.copy()
    for c in ["pct_of_sessions", "step_conversion", "drop_off"]:
        ft[c] = ft[c].map(lambda v: "" if pd.isna(v) else pct(v))
    report.append(ft.to_markdown(index=False))
    report.append("\n\n![Funnel](../images/funnel_overall.png)\n\n## Funnel by device\n")
    report.append(dev.to_markdown(index=False))
    report.append("\n\n![Funnel by device](../images/funnel_by_device.png)\n\n## Retention\n")
    report.append("Average retention (weighted by cohort size):\n\n")
    report.append(
        pd.DataFrame({"week": curve.index, "retention": curve.map(lambda v: pct(v, 2)).values})
        .to_markdown(index=False)
    )
    report.append("\n\n![Retention curve](../images/retention_curve.png)\n\n![Retention heatmap](../images/retention_heatmap.png)\n")
    report.append("\n## Channels\n")
    report.append(ch.to_markdown(index=False))
    report.append("\n\n![Channels](../images/channel_conversion.png)\n")

    charts = dict(f=f, dev=dev, mat=mat, curve=curve, ch=ch)
    return extend_findings(d, f, worst_idx, worst_step, insights, recs, report, charts)


def extend_findings(d, f, worst_idx, worst_step, insights, recs, report, charts):
    """Adds the deeper-dive analyses (06-10) and the experiment design."""
    nvr = d["new_vs_returning"].set_index("user_type")
    ttp = d["time_to_purchase"].sort_values("bucket_order")
    cat = d["categories"]
    hd = d["hour_dow"]
    ov = d["overview"].iloc[0]
    weekly = full_weeks(d["weekly"], ov["end_date"])
    n_days = (pd.to_datetime(ov["end_date"]) - pd.to_datetime(ov["start_date"])).days + 1

    new, ret = nvr.loc["New"], nvr.loc["Returning"]
    insights.append(
        f"**Returning users are the buyers:** returning sessions convert at **{pct(ret['conversion_rate'], 2)}** "
        f"vs **{pct(new['conversion_rate'], 2)}** for new sessions ({ret['conversion_rate'] / new['conversion_rate']:.1f}×), "
        f"and bring {pct(ret['revenue_usd'] / (ret['revenue_usd'] + new['revenue_usd']))} of revenue from "
        f"{pct(ret['sessions'] / (ret['sessions'] + new['sessions']))} of sessions."
    )
    share = ttp["buyers"] / ttp["buyers"].sum()
    first = share.iloc[0]
    insights.append(
        f"**Time to first purchase:** only {pct(first)} of first-time buyers purchase in their very first session; "
        f"{pct(1 - first)} need at least one more visit, so bringing users back is directly tied to revenue."
    )

    cat_ok = cat[cat["view_sessions"] >= 1000]
    if len(cat_ok) >= 2:
        lo = cat_ok.sort_values("view_to_cart_rate").iloc[0]
        hi = cat_ok.sort_values("view_to_cart_rate").iloc[-1]
        insights.append(
            f"**Category gap:** *{short_category(hi['category'])}* turns {pct(hi['view_to_cart_rate'])} of product views "
            f"into add-to-carts, while *{short_category(lo['category'])}* manages only {pct(lo['view_to_cart_rate'])} "
            f"despite {int(lo['view_sessions']):,} viewing sessions."
        )

    hd_ok = hd[hd["sessions"] >= 200]
    peak_traffic = hd.groupby("hour")["sessions"].sum().idxmax()
    best_slot = hd_ok.sort_values("conversion_rate").iloc[-1]
    by_dow = hd.groupby("day_of_week")[["sessions", "converting_sessions"]].sum()
    by_dow["cr"] = by_dow["converting_sessions"] / by_dow["sessions"]
    insights.append(
        f"**Timing:** traffic peaks around {peak_traffic}:00, but conversion is highest on "
        f"{best_slot['day_of_week']} around {int(best_slot['hour'])}:00 ({pct(best_slot['conversion_rate'], 2)}); "
        f"by day, {by_dow['cr'].idxmax()} converts best ({pct(by_dow['cr'].max(), 2)}) and "
        f"{by_dow['cr'].idxmin()} worst ({pct(by_dow['cr'].min(), 2)})."
    )

    # Traffic vs conversion over time
    pk = weekly.loc[weekly["sessions_4w_avg"].idxmax()]
    avg_sessions = weekly["sessions"].mean()
    overall_cr = weekly["converting_sessions"].sum() / weekly["sessions"].sum()
    insights.append(
        f"**More traffic, lower intent:** the 4-week average peaked at {pk['sessions_4w_avg']:,.0f} sessions/week "
        f"(week of {pd.to_datetime(pk['week']):%d %b %Y}, {pk['sessions_4w_avg'] / avg_sessions - 1:+.0%} vs the yearly "
        f"average) while 4-week conversion fell to {pct(pk['conversion_rate_4w'], 2)} vs {pct(overall_cr, 2)} overall."
    )

    # Experiment design for the worst funnel step
    p_base = f.loc[worst_idx, "step_conversion"]
    n_arm = ab_sample_size(p_base, 0.10)
    daily_at_step = f.loc[worst_idx - 1, "sessions"] / n_days
    days_needed = int(np.ceil(2 * n_arm / daily_at_step)) if daily_at_step else None
    recs.insert(1,
        f"**Validate with an A/B test, not a guess.** To detect a 10% relative lift on the {worst_step} rate "
        f"(baseline {pct(p_base, 2)}) at 95% confidence and 80% power, each variant needs about **{n_arm:,} sessions**, "
        f"which is roughly **{days_needed} days** of current traffic at that step."
    )
    recs.append(
        f"**Re-engage returning users.** Returning sessions convert {ret['conversion_rate'] / new['conversion_rate']:.1f}× "
        "better, so retention work (wish-lists, back-in-stock and cart reminders) pays off directly in revenue."
    )

    findings_md = "### Insights\n" + "\n".join(f"{i + 1}. {s}" for i, s in enumerate(insights))
    findings_md += "\n\n### Recommendations\n" + "\n".join(f"{i + 1}. {s}" for i, s in enumerate(recs))
    report[1] = findings_md

    report.append("\n## New vs. returning\n")
    report.append(d["new_vs_returning"].to_markdown(index=False))
    report.append("\n\n## Time to first purchase\n")
    report.append(ttp.to_markdown(index=False))
    report.append("\n\n![Time to purchase](../images/time_to_purchase.png)\n\n## Product categories\n")
    report.append(cat.to_markdown(index=False))
    report.append("\n\n![Categories](../images/category_cart_rate.png)\n\n## Day x hour\n")
    report.append("![Day x hour](../images/hour_dow_heatmap.png)\n\n## Weekly trend\n")
    report.append("![Weekly trend](../images/weekly_trend.png)\n")
    report.append(
        f"\n## Experiment design\n\nBaseline {worst_step} rate: {pct(p_base, 2)}. Target: +10% relative "
        f"({pct(p_base * 1.1, 2)}). Alpha 0.05 (two-sided), power 0.80. "
        f"Required: {n_arm:,} sessions per variant (~{days_needed} days at current traffic).\n"
    )

    charts.update(weekly=weekly, hd=hd, cat=cat, ttp=ttp)
    return findings_md, "\n".join(report), charts


def update_readme(findings_md: str) -> None:
    text = README.read_text()
    new = re.sub(
        r"<!-- FINDINGS:START -->.*?<!-- FINDINGS:END -->",
        f"<!-- FINDINGS:START -->\n{findings_md}\n<!-- FINDINGS:END -->",
        text,
        flags=re.S,
    )
    README.write_text(new)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", help="GCP project ID used to run (and bill) BigQuery queries")
    args = parser.parse_args()

    if args.project:
        run_queries(args.project)

    IMG_DIR.mkdir(exist_ok=True)
    REPORT_DIR.mkdir(exist_ok=True)

    data = load_data()
    findings_md, report_md, c = build_findings(data)

    chart_funnel(c["f"])
    chart_funnel_by_device(c["dev"])
    chart_retention_heatmap(c["mat"])
    chart_retention_curve(c["curve"])
    chart_channels(c["ch"])
    chart_weekly(c["weekly"])
    chart_hour_dow(c["hd"])
    chart_categories(c["cat"])
    chart_time_to_purchase(c["ttp"])

    (REPORT_DIR / "results.md").write_text(report_md)
    update_readme(findings_md)
    print("Done: charts in images/, report in reports/results.md, README findings updated.")


if __name__ == "__main__":
    main()
