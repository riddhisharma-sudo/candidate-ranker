"""
signals.py — Small helpers for working with the redrob_signals block.
Most of the actual scoring logic for these lives in features.py; this
module exists to centralize a few cross-cutting helper functions used by
both features.py and reasoning.py / eval scripts, so they don't drift.
"""

from datetime import date, datetime


def parse_date(s):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def days_since_active(signals):
    last_active = parse_date(signals.get("last_active_date"))
    if not last_active:
        return None
    return (date.today() - last_active).days


def is_reachable(signals, response_rate_threshold=0.2, inactive_days_threshold=180):
    """Coarse boolean summary used in eval scripts / debug output — not
    used directly in the scoring formula, which uses finer-grained
    continuous fits instead."""
    rrr = signals.get("recruiter_response_rate")
    days = days_since_active(signals)
    if rrr is not None and rrr < response_rate_threshold:
        return False
    if days is not None and days > inactive_days_threshold:
        return False
    return True
