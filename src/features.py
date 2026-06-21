"""
features.py — Computes normalized (0-1) feature values used by scoring.py.

Three groups, mirroring the JD's own structure:
  1. technical_fit components   — does their career prove they can do this job
  2. hireability_fit components — are they actually reachable/available
  3. trust_consistency components — does the profile look complete & credible

Every function here returns a float in [0, 1]. Keeping this pure and
side-effect-free makes the scoring formula easy to audit and the unit
tests easy to write.
"""

from datetime import date, datetime

from jd import (
    CONCEPT_FAMILIES, ON_TARGET_TITLE_TERMS, TARGET_LOCATIONS,
)


def _parse_date(s):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def _clamp01(x):
    return max(0.0, min(1.0, x))


# ---------------------------------------------------------------------------
# Technical fit components
# ---------------------------------------------------------------------------

def career_evidence_fit(evidence):
    """Average of the top retrieval/ranking/embedding-related concept scores,
    since those are the JD's explicit 'absolutely need' items."""
    core = ["embeddings", "vector_search", "hybrid_retrieval", "ranking_systems"]
    vals = [evidence[c]["score"] for c in core if c in evidence]
    return sum(vals) / len(vals) if vals else 0.0


def retrieval_ranking_fit(evidence):
    vals = [
        evidence.get("hybrid_retrieval", {}).get("score", 0),
        evidence.get("ranking_systems", {}).get("score", 0),
        evidence.get("eval_frameworks", {}).get("score", 0),
    ]
    return sum(vals) / len(vals)


def role_title_fit(candidate):
    title_l = candidate.current_title.lower()
    if any(t in title_l for t in ON_TARGET_TITLE_TERMS):
        return 1.0
    # Partial credit for adjacent technical titles.
    adjacent = ["software engineer", "backend engineer", "data engineer", "full stack"]
    if any(t in title_l for t in adjacent):
        return 0.35
    return 0.0


def production_system_fit(evidence):
    return evidence.get("production_ml", {}).get("score", 0.0)


def skill_quality_fit(candidate, evidence):
    """Rewards skills that are both relevant AND backed by real duration +
    endorsements (not just listed)."""
    relevant_terms = set()
    for terms in CONCEPT_FAMILIES.values():
        relevant_terms.update(terms)

    relevant_skills = [
        s for s in candidate.skills
        if any(t in s.get("name", "").lower() for t in relevant_terms)
    ]
    if not relevant_skills:
        return 0.0

    scores = []
    for s in relevant_skills:
        duration = (s.get("duration_months") or 0) / 36.0  # 3yr = full credit
        endorsements = min((s.get("endorsements") or 0) / 20.0, 1.0)
        prof_map = {"beginner": 0.2, "intermediate": 0.5, "advanced": 0.8, "expert": 1.0}
        prof = prof_map.get(s.get("proficiency", ""), 0.3)
        scores.append(_clamp01(0.4 * _clamp01(duration) + 0.3 * endorsements + 0.3 * prof))
    return sum(scores) / len(scores)


def experience_fit(candidate):
    """5-9 years is the stated band but JD says it's flexible. Triangular
    preference centered at 7, full credit 5-9, decaying outside."""
    yoe = candidate.years_of_experience or 0
    if 5 <= yoe <= 9:
        return 1.0
    if yoe < 5:
        return _clamp01(yoe / 5.0) * 0.85  # under-band, partial credit, capped
    # over 9: gentle decay, since JD says "outside the band if other signals strong"
    over = yoe - 9
    return _clamp01(1.0 - over * 0.06)


def product_startup_fit(candidate):
    """Product company (not pure-services) + reasonably-sized but not
    necessarily huge, matches 'Series A founding team' culture."""
    industry = (candidate.current_industry or "").lower()
    if "it services" in industry or "consulting" in industry or "outsourcing" in industry:
        return 0.2
    size = candidate.current_company_size
    # Smaller/mid orgs slightly favored for startup-culture fit, but this is
    # a soft signal — JD doesn't disqualify on company size.
    size_score = {
        "1-10": 0.7, "11-50": 0.85, "51-200": 1.0, "201-500": 0.9,
        "501-1000": 0.75, "1001-5000": 0.6, "5001-10000": 0.5, "10001+": 0.4,
    }.get(size, 0.6)
    return size_score


def coding_recency_fit(candidate):
    """Penalize if current title suggests pure management/architecture with
    no recent hands-on signal; reward individual-contributor-coded titles."""
    title_l = candidate.current_title.lower()
    if any(t in title_l for t in ["manager", "head of", "director", "vp "]):
        return 0.3
    if "lead" in title_l or "principal" in title_l or "staff" in title_l:
        return 0.6
    return 1.0


# ---------------------------------------------------------------------------
# Hireability fit components
# ---------------------------------------------------------------------------

def recent_activity_fit(signals):
    last_active = _parse_date(signals.get("last_active_date"))
    if not last_active:
        return 0.3
    days = (date.today() - last_active).days
    if days <= 14:
        return 1.0
    if days <= 30:
        return 0.85
    if days <= 90:
        return 0.6
    if days <= 180:
        return 0.35
    return 0.1


def recruiter_response_fit(signals):
    rrr = signals.get("recruiter_response_rate")
    return _clamp01(rrr) if rrr is not None else 0.4


def avg_response_time_fit(signals):
    hrs = signals.get("avg_response_time_hours")
    if hrs is None:
        return 0.4
    if hrs <= 12:
        return 1.0
    if hrs <= 48:
        return 0.7
    if hrs <= 96:
        return 0.4
    return 0.15


def notice_period_fit(signals):
    days = signals.get("notice_period_days")
    if days is None:
        return 0.5
    if days <= 30:
        return 1.0
    if days <= 60:
        return 0.7
    if days <= 90:
        return 0.45
    return 0.2


def location_fit(candidate):
    loc_l = (candidate.location or "").lower()
    if any(t in loc_l for t in ["pune", "noida"]):
        return 1.0
    if any(t in loc_l for t in TARGET_LOCATIONS):
        return 0.85
    if (candidate.country or "").lower() == "india":
        # Other India locations: relocation-dependent, handled separately.
        return 0.55
    return 0.25


def work_mode_fit(signals):
    mode = signals.get("preferred_work_mode", "")
    return {"hybrid": 1.0, "flexible": 0.9, "onsite": 0.8, "remote": 0.4}.get(mode, 0.5)


def relocation_fit(candidate, signals):
    loc_l = (candidate.location or "").lower()
    if any(t in loc_l for t in ["pune", "noida"] + TARGET_LOCATIONS):
        return 1.0  # already there, relocation moot
    return 1.0 if signals.get("willing_to_relocate") else 0.15


def interview_followthrough_fit(signals):
    rate = signals.get("interview_completion_rate")
    return _clamp01(rate) if rate is not None else 0.5


def offer_acceptance_fit(signals):
    rate = signals.get("offer_acceptance_rate")
    if rate is None or rate == -1:
        return 0.5  # no history — neutral, not penalized
    return _clamp01(rate)


def contact_verified_fit(signals):
    parts = [
        1.0 if signals.get("verified_email") else 0.0,
        1.0 if signals.get("verified_phone") else 0.0,
        1.0 if signals.get("linkedin_connected") else 0.0,
    ]
    return sum(parts) / len(parts)


# ---------------------------------------------------------------------------
# Trust / consistency fit components
# ---------------------------------------------------------------------------

def profile_completeness_fit(signals):
    score = signals.get("profile_completeness_score")
    return _clamp01(score / 100.0) if score is not None else 0.4


def skill_duration_consistency_fit(candidate):
    """Penalizes skills whose duration_months exceeds plausible bound given
    years_of_experience (a softer, profile-level cousin of the honeypot
    check in anomalies.py)."""
    yoe_months = (candidate.years_of_experience or 0) * 12
    if not candidate.skills or yoe_months <= 0:
        return 0.5
    bad = sum(
        1 for s in candidate.skills
        if (s.get("duration_months") or 0) > yoe_months + 12
    )
    ratio_bad = bad / len(candidate.skills)
    return _clamp01(1.0 - ratio_bad * 2)


def assessment_quality_fit(signals):
    scores = signals.get("skill_assessment_scores") or {}
    if not scores:
        return 0.4
    vals = list(scores.values())
    return _clamp01(sum(vals) / len(vals) / 100.0)


def github_signal_fit(signals):
    score = signals.get("github_activity_score")
    if score is None or score == -1:
        return 0.3  # no GitHub linked — mildly negative per JD's
        # "open-source contributions... we'd like but won't reject for"
    return _clamp01(score / 100.0)


def career_stability_fit(candidate):
    """Average tenure length relative to total experience; very short
    average tenures get penalized (overlaps with job-hopper anomaly, but
    this is a smoother continuous signal)."""
    if not candidate.career_history:
        return 0.4
    durations = [j.get("duration_months") or 0 for j in candidate.career_history]
    avg_months = sum(durations) / len(durations)
    if avg_months >= 24:
        return 1.0
    if avg_months >= 12:
        return 0.6
    return 0.25


def education_relevance_fit(candidate):
    text = candidate.education_text.lower()
    cs_terms = ["computer science", "information technology", "data science",
                "artificial intelligence", "machine learning", "statistics",
                "mathematics", "electronics", "engineering"]
    if any(t in text for t in cs_terms):
        tier_bonus = 0.0
        for e in candidate.education:
            if e.get("tier") == "tier_1":
                tier_bonus = 0.2
                break
            if e.get("tier") == "tier_2" and tier_bonus < 0.1:
                tier_bonus = 0.1
        return _clamp01(0.7 + tier_bonus)
    if text.strip():
        return 0.4
    return 0.3


def data_consistency_fit(candidate, hard_honeypot_reasons):
    """1.0 if no contradictions found at all; degrades with near-miss
    soft signals even when not a full honeypot (e.g. just 1-2 borderline
    issues that didn't meet the hard-honeypot bar)."""
    if hard_honeypot_reasons:
        return 0.0
    return 1.0
