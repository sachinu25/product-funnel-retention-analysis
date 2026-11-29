# App analytics results (simulated)

_Simulated: 20,000 users, 87,139 sessions, 702,836 events. Numbers reflect the assumptions in `app_analytics/simulate_events.py`; the SQL and method are the point._

1. **Truecaller vs OTP:** Truecaller users log in at **94%** (median 5s) vs **63%** for OTP (median 40s).
2. **Biggest OTP leak:** OTP sent → OTP entered (20% drop), i.e. users waiting for the SMS. Auto-read OTP or a WhatsApp OTP fallback targets exactly this step.
3. **Exit screens:** **apply_form** is the clearest friction point: 56% of its views end the session. **article** is the most common last-viewed screen (23% of all exits), a natural end to a reading session.
4. **Touch-point waste:** 27% of home-screen taps hit the non-clickable promo banner, with rage taps in 8,277 sessions. Make the banner tappable or move it below the feed.
5. **Session duration:** 39% of first sessions last under a minute vs 35% of returning sessions.
