"""
App analytics module (SIMULATED DATA).

  python -m app_analytics.run_app_analysis

1. Generates the seeded event log (app_analytics/simulate_events.py)
2. Runs every DuckDB query in sql/app/ against it
3. Saves results to data/app/*.csv, charts to images/app_*.png
4. Refreshes the "App analytics" findings block in README.md
"""

from pathlib import Path
import re

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from app_analytics.simulate_events import HOME_ZONES, simulate

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql" / "app"
OUT = ROOT / "data" / "app"
IMG = ROOT / "images"
README = ROOT / "README.md"
BLUE, RED, GREY = "#2563eb", "#dc2626", "#94a3b8"
plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False})


def run_queries() -> dict:
    events = simulate()
    con = duckdb.connect()
    con.register("events", events)
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for f in sorted(SQL_DIR.glob("app_*.sql")):
        name = f.stem.split("_", 2)[2]
        res[name] = con.execute(f.read_text()).df()
        res[name].to_csv(OUT / f"{name}.csv", index=False)
    summary = pd.DataFrame([{
        "users": events["user_id"].nunique(),
        "sessions": events["session_id"].nunique(),
        "events": len(events),
    }])
    summary.to_csv(OUT / "summary.csv", index=False)
    res["summary"] = summary
    return res


def login_steps(row: pd.Series) -> pd.DataFrame:
    if row["first_method"] == "truecaller":
        steps = [("Login screen", row["users_at_login"]), ("Tapped Truecaller", row["method_selected"]),
                 ("Logged in", row["logged_in"])]
    else:
        steps = [("Login screen", row["users_at_login"]), ("Entered phone", row["method_selected"]),
                 ("OTP sent", row["otp_requested"]), ("OTP entered", row["otp_entered"]),
                 ("Logged in", row["logged_in"])]
    df = pd.DataFrame(steps, columns=["step", "users"])
    df["pct_of_start"] = df["users"] / df["users"].iloc[0]
    return df


def charts(r: dict) -> None:
    IMG.mkdir(exist_ok=True)
    lf = r["login_funnel"].set_index("first_method")

    # Login funnels side by side
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), sharex=True)
    for ax, m, title in [(axes[0], "truecaller", "Truecaller one-tap"), (axes[1], "otp", "Phone + OTP")]:
        s = login_steps(lf.loc[m].copy().pipe(lambda r: r.set_axis(r.index)).to_frame().T.assign(first_method=m).iloc[0])
        ax.barh(s["step"][::-1], s["pct_of_start"][::-1], color=BLUE)
        for i, (p, u) in enumerate(zip(s["pct_of_start"][::-1], s["users"][::-1])):
            ax.text(p, i, f"  {p:.0%} ({int(u):,})", va="center", fontsize=8)
        ax.set_xlim(0, 1.35)
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
        ax.set_title(f"{title}: {lf.loc[m, 'login_rate']:.0%} log in, median {lf.loc[m, 'median_seconds_to_login']:.0f}s")
    fig.suptitle("Login funnel by first method tried (simulated)", fontsize=11)
    fig.tight_layout()
    fig.savefig(IMG / "app_login_funnel.png")
    plt.close(fig)

    # Exit screens
    ex = r["exit_screens"].sort_values("exit_rate")
    fig, ax = plt.subplots(figsize=(8, 4))
    colors = [RED if s in ("apply_form", "login") else BLUE for s in ex["screen"]]
    ax.barh(ex["screen"], ex["exit_rate"], color=colors)
    for i, (rate, share) in enumerate(zip(ex["exit_rate"], ex["share_of_all_exits"])):
        ax.text(rate, i, f"  {rate:.0%} exit rate · {share:.0%} of all exits", va="center", fontsize=8)
    ax.set_xlim(0, ex["exit_rate"].max() * 1.6)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_title("Last-viewed screen: where users leave the app (simulated)")
    fig.tight_layout()
    fig.savefig(IMG / "app_exit_screens.png")
    plt.close(fig)

    # Session duration
    sd = r["session_duration"].sort_values("bucket_order")
    fig, ax = plt.subplots(figsize=(8, 3.6))
    x = np.arange(len(sd))
    ax.bar(x - 0.2, sd["first_sessions"] / sd["first_sessions"].sum(), 0.4, label="First session", color=GREY)
    ax.bar(x + 0.2, sd["returning_sessions"] / sd["returning_sessions"].sum(), 0.4, label="Returning sessions", color=BLUE)
    ax.set_xticks(x)
    ax.set_xticklabels(sd["duration_bucket"])
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_ylabel("Share of sessions")
    ax.set_title("Session duration patterns (simulated)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(IMG / "app_session_duration.png")
    plt.close(fig)

    # Touch heatmap on the home-screen wireframe
    hm = r["tap_heatmap"]
    grid = np.zeros((39, 18))
    for _, row in hm.iterrows():
        grid[min(int(row["y_bin"]) // 20, 38), min(int(row["x_bin"]) // 20, 17)] += row["taps"]
    fig, ax = plt.subplots(figsize=(4.2, 8))
    ax.imshow(grid, extent=(0, 360, 780, 0), cmap="inferno", interpolation="gaussian", aspect="auto")
    for name, (x0, y0, x1, y1) in HOME_ZONES.items():
        ax.add_patch(patches.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False,
                                       ec=RED if name == "promo_banner" else "white", lw=1, ls="--"))
        ax.text(x0 + 4, y0 + 12, name.replace("_", " "), color="white", fontsize=6)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title("Home-screen tap heatmap (simulated)\nred box = non-clickable banner", fontsize=9)
    fig.tight_layout()
    fig.savefig(IMG / "app_tap_heatmap.png")
    plt.close(fig)


def findings(r: dict) -> str:
    lf = r["login_funnel"].set_index("first_method")
    tc, otp = lf.loc["truecaller"], lf.loc["otp"]
    ot = login_steps(otp.to_frame().T.assign(first_method="otp").iloc[0])
    ot["step_conv"] = ot["users"] / ot["users"].shift(1)
    worst = ot["step_conv"].iloc[1:].idxmin()
    ex = r["exit_screens"].set_index("screen")
    # Ignore the login gate, success/terminal screens and low-traffic screens when looking for friction
    browse = ex.drop(index=[s for s in ["login", "splash", "apply_success"] if s in ex.index])
    browse = browse[browse["views"] >= 0.05 * browse["views"].max()]
    top_exit = browse["exit_rate"].idxmax()
    last_screen = ex["share_of_all_exits"].idxmax()
    tz = r["tap_zones"].set_index("zone")
    banner = tz.loc["promo_banner"] if "promo_banner" in tz.index else None
    sd = r["session_duration"].sort_values("bucket_order")
    short_first = sd.loc[sd["bucket_order"] <= 2, "first_sessions"].sum() / sd["first_sessions"].sum()
    short_ret = sd.loc[sd["bucket_order"] <= 2, "returning_sessions"].sum() / sd["returning_sessions"].sum()
    s = r["summary"].iloc[0]

    lines = [
        f"_Simulated: {int(s['users']):,} users, {int(s['sessions']):,} sessions, {int(s['events']):,} events. "
        "Numbers reflect the assumptions in `app_analytics/simulate_events.py`; the SQL and method are the point._",
        "",
        f"1. **Truecaller vs OTP:** Truecaller users log in at **{tc['login_rate']:.0%}** (median "
        f"{tc['median_seconds_to_login']:.0f}s) vs **{otp['login_rate']:.0%}** for OTP (median "
        f"{otp['median_seconds_to_login']:.0f}s).",
        f"2. **Biggest OTP leak:** {ot.loc[worst - 1, 'step']} → {ot.loc[worst, 'step']} "
        f"({1 - ot.loc[worst, 'step_conv']:.0%} drop), i.e. users waiting for the SMS. Auto-read OTP or a "
        "WhatsApp OTP fallback targets exactly this step.",
        f"3. **Exit screens:** **{top_exit}** is the clearest friction point: {browse.loc[top_exit, 'exit_rate']:.0%} "
        f"of its views end the session. **{last_screen}** is the most common last-viewed screen "
        f"({ex.loc[last_screen, 'share_of_all_exits']:.0%} of all exits), a natural end to a reading session.",
    ]
    if banner is not None:
        lines.append(
            f"4. **Touch-point waste:** {banner['share_of_taps']:.0%} of home-screen taps hit the non-clickable promo "
            f"banner, with rage taps in {int(banner['rage_tap_sessions']):,} sessions. Make the banner tappable or "
            "move it below the feed."
        )
    lines.append(
        f"5. **Session duration:** {short_first:.0%} of first sessions last under a minute vs "
        f"{short_ret:.0%} of returning sessions."
    )
    return "\n".join(lines)


def update_readme(md: str) -> None:
    text = README.read_text()
    new = re.sub(r"<!-- APP_FINDINGS:START -->.*?<!-- APP_FINDINGS:END -->",
                 f"<!-- APP_FINDINGS:START -->\n{md}\n<!-- APP_FINDINGS:END -->", text, flags=re.S)
    README.write_text(new)


def main() -> None:
    r = run_queries()
    charts(r)
    md = findings(r)
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "app_results.md").write_text("# App analytics results (simulated)\n\n" + md + "\n")
    update_readme(md)
    print(md)


if __name__ == "__main__":
    main()
