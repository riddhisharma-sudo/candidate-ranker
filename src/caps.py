"""
caps.py — Applies a maximum score ceiling for profiles with specific
suspicious patterns, even if their raw weighted score would otherwise be
high. This is a deliberate second line of defense beyond the additive
anomaly penalty in scoring.py: a penalty can be "diluted" by an otherwise
very high technical score, but a cap is a hard ceiling that guarantees a
candidate with a serious red flag can never reach the top of the ranking
purely on the strength of other dimensions.

Caps are intentionally conservative (not overly aggressive) to avoid
false-positive elimination of genuinely strong candidates — the org's own
note says "we expect a good ranking system to naturally avoid [honeypots];
you don't need to special-case them" but for the *soft* anomaly caps we
do want an explicit ceiling since the JD calls these out by name as traps.
"""

HARD_HONEYPOT_CAP = 0.20

SOFT_CAPS = {
    # tag from anomalies.detect_soft_anomalies -> max score
    "off_target_title_no_evidence": 0.35,
    "severe_keyword_stuffing": 0.42,
    "cv_speech_robotics_only": 0.48,
    "outside_india_no_relocate": 0.58,
    "pure_research_no_production": 0.65,
    "inactive_180d_plus": 0.70,
    "long_notice_period": 0.82,
    "low_response_rate": 0.82,
}

# Experience floor: <3 years is very unlikely to be a genuine fit for a
# "5-9 years (flexible)" senior role regardless of other signals.
LOW_EXPERIENCE_CAP = 0.58
LOW_EXPERIENCE_THRESHOLD_YEARS = 3.0


def apply_caps(raw_score, candidate, hard_honeypot_reasons, soft_anomaly_tags):
    """Returns (capped_score, list_of_active_cap_reasons)."""
    if hard_honeypot_reasons:
        return min(raw_score, HARD_HONEYPOT_CAP), ["hard_honeypot"]

    active_caps = []
    cap_value = 1.0

    for tag in soft_anomaly_tags:
        if tag in SOFT_CAPS:
            active_caps.append(tag)
            cap_value = min(cap_value, SOFT_CAPS[tag])

    if (candidate.years_of_experience or 0) < LOW_EXPERIENCE_THRESHOLD_YEARS:
        active_caps.append("low_experience")
        cap_value = min(cap_value, LOW_EXPERIENCE_CAP)

    return min(raw_score, cap_value), active_caps
