"""
Simulated mobile-app event stream (SIMULATED DATA, not real users).

The GA360 sample is a website, so it has no app login flow, screen names or touch
coordinates. To practise app-style product analytics, this script generates a
realistic, seeded event log for a fictional regional news & jobs app and the
DuckDB SQL in sql/app/ analyses it exactly as one would analyse a real event table.

Every rate below is an ASSUMPTION written down in ASSUMPTIONS, so any "finding"
from this data reflects those assumptions. The point is the method.

Output: one row per event with
    user_id, session_id, ts, event, screen, login_method, x, y
"""

from __future__ import annotations

import numpy as np
import pandas as pd

SEED = 42
N_USERS = 20_000
START = pd.Timestamp("2025-06-02")
INSTALL_WINDOW_DAYS = 28

ASSUMPTIONS = {
    "has_truecaller": 0.60,           # share of users with Truecaller installed
    "pick_truecaller": 0.82,          # picks Truecaller when it is offered
    "truecaller_success": 0.91,       # consent screen accepted and verified
    "truecaller_fallback_to_otp": 0.50,
    "otp_enter_phone": 0.88,          # enters phone number on the OTP screen
    "otp_request_sent": 0.96,         # OTP request succeeds
    "otp_entered": 0.80,              # OTP received and typed in (SMS delays hurt here)
    "otp_verified": 0.93,
    "failed_login_retry": 0.30,       # comes back the next day after a failed login
    "daily_return_day1": 0.32,        # chance a logged-in user opens the app on a later day,
    "daily_return_decay": 0.93,       # decaying each day
    "rage_tap_on_banner": 0.08,       # home views with repeated taps on the non-clickable banner
}

# Screen-to-screen transition probabilities ("exit" ends the session).
TRANSITIONS = {
    "home":          {"feed": .45, "jobs": .25, "search": .10, "profile": .05, "exit": .15},
    "feed":          {"article": .55, "home": .10, "feed": .15, "exit": .20},
    "article":       {"feed": .45, "article": .10, "home": .10, "exit": .35},
    "jobs":          {"job_detail": .55, "home": .15, "exit": .30},
    "job_detail":    {"apply_form": .35, "jobs": .35, "exit": .30},
    "apply_form":    {"apply_success": .45, "exit": .55},
    "apply_success": {"home": .50, "exit": .50},
    "search":        {"article": .40, "jobs": .20, "exit": .40},
    "profile":       {"settings": .30, "home": .40, "exit": .30},
    "settings":      {"home": .30, "exit": .70},
}

# Median seconds spent on each screen (log-normal around it).
DWELL = {"home": 12, "feed": 35, "article": 70, "jobs": 25, "job_detail": 40, "apply_form": 85,
         "apply_success": 8, "search": 20, "profile": 15, "settings": 18}

# Home-screen tap zones on a 360 x 780 px layout: (x0, y0, x1, y1).
HOME_ZONES = {
    "search_bar":   (20, 70, 340, 115),
    "promo_banner": (20, 130, 340, 250),   # NOT clickable: taps here are wasted
    "feed_cards":   (20, 270, 340, 560),
    "jobs_tile":    (20, 575, 175, 690),
    "local_tile":   (185, 575, 340, 690),
    "nav_home":     (0, 720, 90, 780),
    "nav_jobs":     (90, 720, 180, 780),
    "nav_search":   (180, 720, 270, 780),
    "nav_profile":  (270, 720, 360, 780),
}
TAP_FOR_NEXT = {"feed": ["feed_cards"], "jobs": ["jobs_tile", "nav_jobs"],
                "search": ["search_bar", "nav_search"], "profile": ["nav_profile"]}


class _Sim:
    def __init__(self, seed: int = SEED):
        self.rng = np.random.default_rng(seed)
        self.rows: list[tuple] = []
        self.session_seq = 0

    def p(self, prob: float) -> bool:
        return self.rng.random() < prob

    def emit(self, uid, sid, ts, event, screen, method=None, x=None, y=None):
        self.rows.append((uid, sid, ts, event, screen, method, x, y))

    def tap(self, uid, sid, ts, zone, method):
        x0, y0, x1, y1 = HOME_ZONES[zone]
        x = float(np.clip(self.rng.normal((x0 + x1) / 2, (x1 - x0) / 5), x0, x1))
        y = float(np.clip(self.rng.normal((y0 + y1) / 2, (y1 - y0) / 5), y0, y1))
        self.emit(uid, sid, ts, "tap", "home", method, round(x, 1), round(y, 1))

    def new_session(self) -> int:
        self.session_seq += 1
        return self.session_seq

    # ------------------------------------------------------------------ login
    def login(self, uid, day_start, has_tc) -> tuple[bool, str | None, pd.Timestamp]:
        A, rng = ASSUMPTIONS, self.rng
        sid = self.new_session()
        ts = day_start + pd.Timedelta(seconds=int(rng.integers(7 * 3600, 23 * 3600)))
        self.emit(uid, sid, ts, "app_open", "splash")
        ts += pd.Timedelta(seconds=2)
        self.emit(uid, sid, ts, "screen_view", "login")

        method = "truecaller" if has_tc and self.p(A["pick_truecaller"]) else "otp"
        if method == "truecaller":
            ts += pd.Timedelta(seconds=float(rng.lognormal(np.log(3), .3)))
            self.emit(uid, sid, ts, "login_method_selected", "login", method)
            ts += pd.Timedelta(seconds=float(rng.lognormal(np.log(2), .3)))
            if self.p(A["truecaller_success"]):
                self.emit(uid, sid, ts, "login_success", "login", method)
                return True, method, ts
            self.emit(uid, sid, ts, "login_failed", "login", method)
            if not self.p(A["truecaller_fallback_to_otp"]):
                return False, method, ts
            method = "otp"

        if not self.p(A["otp_enter_phone"]):
            return False, "otp", ts
        ts += pd.Timedelta(seconds=float(rng.lognormal(np.log(9), .4)))
        self.emit(uid, sid, ts, "login_method_selected", "login", "otp")
        if not self.p(A["otp_request_sent"]):
            return False, "otp", ts
        self.emit(uid, sid, ts, "otp_requested", "login", "otp")
        ts += pd.Timedelta(seconds=float(rng.lognormal(np.log(28), .5)))   # waiting for the SMS
        if not self.p(A["otp_entered"]):
            return False, "otp", ts
        self.emit(uid, sid, ts, "otp_entered", "login", "otp")
        ts += pd.Timedelta(seconds=float(rng.lognormal(np.log(2), .3)))
        if not self.p(A["otp_verified"]):
            self.emit(uid, sid, ts, "login_failed", "login", "otp")
            return False, "otp", ts
        self.emit(uid, sid, ts, "login_success", "login", "otp")
        return True, "otp", ts

    # ---------------------------------------------------------------- browsing
    def browse(self, uid, sid, ts, method):
        rng, screen = self.rng, "home"
        for _ in range(25):
            self.emit(uid, sid, ts, "screen_view", screen, method)
            ts += pd.Timedelta(seconds=float(rng.lognormal(np.log(DWELL[screen]), .6)))
            nxt_opts = TRANSITIONS[screen]
            nxt = rng.choice(list(nxt_opts), p=list(nxt_opts.values()))
            if screen == "home":
                if self.p(ASSUMPTIONS["rage_tap_on_banner"]):
                    for _ in range(int(rng.integers(3, 6))):
                        self.tap(uid, sid, ts - pd.Timedelta(seconds=3), "promo_banner", method)
                if nxt in TAP_FOR_NEXT:
                    self.tap(uid, sid, ts, str(rng.choice(TAP_FOR_NEXT[nxt])), method)
                elif nxt != "exit" and self.p(.3):
                    self.tap(uid, sid, ts, "local_tile", method)
            if nxt == "exit":
                self.emit(uid, sid, ts, "app_background", screen, method)
                return
            screen = str(nxt)
        self.emit(uid, sid, ts, "app_background", screen, method)

    def returning_session(self, uid, day, method):
        sid = self.new_session()
        ts = day + pd.Timedelta(seconds=int(self.rng.integers(7 * 3600, 23 * 3600)))
        self.emit(uid, sid, ts, "app_open", "splash", method)
        self.browse(uid, sid, ts + pd.Timedelta(seconds=2), method)

    def run(self, n_users: int = N_USERS) -> pd.DataFrame:
        A, rng = ASSUMPTIONS, self.rng
        for uid in range(1, n_users + 1):
            day = START + pd.Timedelta(days=int(rng.integers(0, INSTALL_WINDOW_DAYS)))
            has_tc = self.p(A["has_truecaller"])
            ok, method, ts = self.login(uid, day, has_tc)
            if not ok:
                if not self.p(A["failed_login_retry"]):
                    continue
                day += pd.Timedelta(days=1)
                ok, method, ts = self.login(uid, day, has_tc)
                if not ok:
                    continue
            self.browse(uid, self.session_seq, ts + pd.Timedelta(seconds=1), method)
            p_ret = A["daily_return_day1"]
            for d in range(1, 29):
                if self.p(p_ret):
                    self.returning_session(uid, day + pd.Timedelta(days=d), method)
                p_ret *= A["daily_return_decay"]
        df = pd.DataFrame(self.rows, columns=["user_id", "session_id", "ts", "event", "screen",
                                              "login_method", "x", "y"])
        return df.sort_values(["user_id", "ts"]).reset_index(drop=True)


def simulate(n_users: int = N_USERS, seed: int = SEED) -> pd.DataFrame:
    return _Sim(seed).run(n_users)


if __name__ == "__main__":
    ev = simulate()
    print(ev.shape)
    print(ev["event"].value_counts())
