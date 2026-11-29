"""
LLM-powered insights assistant.

Builds a compact JSON of the dashboard's key metrics and asks an LLM to turn it into a
plain-English summary for a product manager. Uses the OpenAI-compatible Chat Completions
API, so it works with Google Gemini (default, free tier), Groq, OpenRouter or OpenAI.

Configuration (Streamlit secrets or environment variables):
    LLM_API_KEY   required, e.g. a Gemini key from https://aistudio.google.com/apikey
    LLM_BASE_URL  default https://generativelanguage.googleapis.com/v1beta/openai/
    LLM_MODEL     default gemini-flash-latest
"""

from __future__ import annotations

import json
import os

import pandas as pd
import requests

DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEFAULT_MODEL = "gemini-flash-latest"

SYSTEM_PROMPT = (
    "You are a senior product analyst. You write for a busy product manager. "
    "Use ONLY the numbers in the metrics JSON; never invent figures. "
    "Write exactly 4 short bullet-point insights followed by 2 bullet-point recommendations, "
    "each one sentence, each citing at least one number. "
    "Metrics under 'app_simulated' come from simulated data: say so whenever you use them. "
    "Plain English, no jargon, no preamble."
)


def _pct(x: float) -> str:
    return f"{x:.2%}"


def build_context(d: dict, funnel_table, curve: pd.Series | None = None) -> dict:
    """Compact, LLM-friendly summary of the metrics already shown on the dashboard."""
    ov = d["overview"].iloc[0]
    f = funnel_table(d["funnel"].iloc[0])
    dev = d["funnel_device"].set_index("device")
    ch = d["channels"]
    nvr = d["new_vs_returning"].set_index("user_type")

    ctx = {
        "period": f"{ov['start_date']} to {ov['end_date']}",
        "sessions": int(ov["sessions"]),
        "users": int(ov["users"]),
        "revenue_usd": float(ov["revenue_usd"]),
        "session_conversion_rate": _pct(ov["session_conversion_rate"]),
        "funnel_step_conversion": {
            f"{f.loc[i - 1, 'step']} -> {f.loc[i, 'step']}": _pct(f.loc[i, "step_conversion"]) for i in range(1, len(f))
        },
        "conversion_by_device": {k: _pct(v["any_purchase_sessions"] / v["sessions"]) for k, v in dev.iterrows()},
        "conversion_new_vs_returning": {k: _pct(v["conversion_rate"]) for k, v in nvr.iterrows()},
        "channels": [
            {"channel": r["channel"], "sessions": int(r["sessions"]), "conversion": _pct(r["conversion_rate"])}
            for _, r in ch[ch["sessions"] >= 1000].iterrows()
        ],
    }
    if curve is not None:
        ctx["new_user_retention"] = {f"week_{w}": _pct(curve[w]) for w in (1, 4, 12) if w in curve.index}
    if "app_login" in d:
        lf = d["app_login"].set_index("first_method")
        ctx["app_simulated"] = {
            "login_rate": {m: _pct(r["login_rate"]) for m, r in lf.iterrows()},
            "median_seconds_to_login": {m: float(r["median_seconds_to_login"]) for m, r in lf.iterrows()},
        }
    return ctx


def get_config(secrets=None) -> dict:
    def pick(key, default=None):
        try:
            if secrets is not None and key in secrets:
                return secrets[key]
        except Exception:
            pass
        return os.environ.get(key, default)

    return {
        "api_key": pick("LLM_API_KEY") or pick("GEMINI_API_KEY"),
        "base_url": pick("LLM_BASE_URL", DEFAULT_BASE_URL),
        "model": pick("LLM_MODEL", DEFAULT_MODEL),
    }


def generate_insights(context: dict, api_key: str, base_url: str = DEFAULT_BASE_URL,
                      model: str = DEFAULT_MODEL, question: str | None = None, timeout: int = 60) -> str:
    user = "Metrics JSON:\n" + json.dumps(context, indent=1)
    if question:
        user += f"\n\nAlso answer this question from the same metrics, in 2-3 sentences: {question}"
    resp = requests.post(
        base_url.rstrip("/") + "/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}],
            "temperature": 0.2,
        },
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()
