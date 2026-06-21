"""
anomalies.py — Detects hard honeypots (logically impossible profiles) and
soft anomalies (suspicious-but-not-impossible patterns) per the JD's
explicit warning:

    "The dataset contains honeypot candidates with subtly impossible
    profiles (e.g., 8 years of experience at a company founded 3 years
    ago; 'expert' proficiency in 10 skills with 0 years used)."

Honeypots are forced to relevance tier 0 in the hidden ground truth, and a
>10% honeypot rate in the top 100 disqualifies the submission at Stage 3.
So hard honeypots get a near-zero score cap regardless of everything else.

Soft anomalies (keyword stuffing, wrong-domain titles, long inactivity,
etc.) don't disqualify a candidate outright but reduce trust/fit and are
surfaced in the reasoning text so a recruiter can see WHY a candidate was
discounted.
"""

from datetime import date, datetime

from jd import (
    CONSULTING_COMPANIES, NON_NLP_DOMAINS, NLP_IR_RESCUE_TERMS,
    OFF_TARGET_TITLE_TERMS, PURE_RESEARCH_TERMS,
)


def _parse_date(s):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def detect_hard_honeypots(candidate):
    """Returns a list of reason strings. Non-empty list => hard honeypot."""
    reasons = []
    today = date.today()

    for job in candidate.career_history:
        sd = _parse_date(job.get("start_date"))
        ed = _parse_date(job.get("end_date")) if job.get("end_date") else None
        is_current = job.get("is_current", False)
        stated_months = job.get("duration_months")

        # Job ends before it starts.
        if sd and ed and ed < sd:
            reasons.append(f"job at {job.get('company','?')} ends before it starts")

        # Current job has an end_date set (contradiction).
        if is_current and ed:
            reasons.append(f"current job at {job.get('company','?')} has an end_date")

        # Future start date.
        if sd and sd > today:
            reasons.append(f"job at {job.get('company','?')} starts in the future")

        # Stated duration vs elapsed-time-since-start for *current* roles.
        if is_current and sd and stated_months is not None:
            elapsed_months = (today.year - sd.year) * 12 + (today.month - sd.month)
            if elapsed_months >= 0 and abs(stated_months - elapsed_months) > 6:
                reasons.append(
                    f"current job duration_months={stated_months} contradicts "
                    f"elapsed time since start_date (~{elapsed_months}mo)"
                )

        # Single tenure exceeds total stated experience.
        if stated_months and candidate.years_of_experience:
            if stated_months / 12.0 > candidate.years_of_experience + 0.5:
                reasons.append(
                    f"single tenure ({stated_months}mo) exceeds stated "
                    f"years_of_experience ({candidate.years_of_experience})"
                )

    # Career span vs stated years_of_experience (allow generous slack for
    # gaps/overlaps, since overlapping roles are legitimate).
    span = candidate.total_career_span_years()
    if span is not None and candidate.years_of_experience:
        if span > candidate.years_of_experience + 3:
            reasons.append(
                f"career span (~{span:.1f}y) far exceeds stated "
                f"years_of_experience ({candidate.years_of_experience})"
            )

    # Education ends before it starts.
    for edu in candidate.education:
        sy, ey = edu.get("start_year"), edu.get("end_year")
        if sy and ey and ey < sy:
            reasons.append(f"education at {edu.get('institution','?')} ends before it starts")

    # Multiple "expert" skills with 0 duration_months and weak endorsement
    # proof — the JD's own example of a honeypot pattern.
    expert_zero = [
        s for s in candidate.skills
        if s.get("proficiency") == "expert"
        and (s.get("duration_months") or 0) == 0
        and (s.get("endorsements") or 0) < 3
    ]
    if len(expert_zero) >= 3:
        names = ", ".join(s["name"] for s in expert_zero[:5])
        reasons.append(
            f"{len(expert_zero)} 'expert' skills with 0 months used and "
            f"near-zero endorsements ({names})"
        )

    return reasons


def detect_soft_anomalies(candidate, evidence, on_target_title, jd_concept_total):
    """Returns list of (tag, weight) pairs. Weight is a penalty in [0, 1]
    subtracted from the trust/fit score downstream. tag is human-readable
    for reasoning text."""
    anomalies = []

    # --- AI keyword stuffing: many concept-family hits, almost all coming
    # only from the (weak) skills_text source, with near-zero career-text
    # backing. This is the JD's central trap.
    skills_only_concepts = 0
    career_backed_concepts = 0
    for concept, info in evidence.items():
        if info["score"] <= 0:
            continue
        if info["best_source"] in ("career_description_text", "current_role_description_text"):
            career_backed_concepts += 1
        elif info["best_source"] == "skills_text":
            skills_only_concepts += 1

    if skills_only_concepts >= 5 and career_backed_concepts == 0:
        anomalies.append(("severe_keyword_stuffing", 0.35))
    elif skills_only_concepts >= 3 and career_backed_concepts <= 1:
        anomalies.append(("moderate_keyword_stuffing", 0.18))

    # --- Wrong-domain title with weak career evidence.
    title_l = candidate.current_title.lower()
    if any(t in f" {title_l} " for t in OFF_TARGET_TITLE_TERMS) and career_backed_concepts <= 1:
        anomalies.append(("off_target_title_no_evidence", 0.40))

    # --- Pure research without production deployment.
    text_blob = (candidate.summary + " " + candidate.career_description_text).lower()
    if any(t in text_blob for t in PURE_RESEARCH_TERMS):
        has_production = "production_ml" in evidence and evidence["production_ml"]["score"] > 0
        if not has_production:
            anomalies.append(("pure_research_no_production", 0.30))

    # --- Consulting-only career (no product-company experience at all).
    companies = [candidate.current_company] + [j.get("company", "") for j in candidate.career_history]
    companies_l = [c.lower() for c in companies if c]
    is_consulting_now = any(any(cc in c for cc in CONSULTING_COMPANIES) for c in companies_l[:1])
    all_consulting = companies_l and all(
        any(cc in c for cc in CONSULTING_COMPANIES) for c in companies_l
    )
    if all_consulting:
        anomalies.append(("consulting_only_career", 0.15))
    elif is_consulting_now:
        # Currently at consulting firm but has other experience — JD says
        # this is fine, no penalty.
        pass

    # --- CV/Speech/Robotics-only without NLP/IR exposure.
    has_non_nlp_domain = any(t in text_blob for t in NON_NLP_DOMAINS)
    has_nlp_rescue = any(t in text_blob for t in NLP_IR_RESCUE_TERMS)
    if has_non_nlp_domain and not has_nlp_rescue:
        anomalies.append(("cv_speech_robotics_only", 0.25))

    # --- Inactive for a long time (behavioral signal).
    last_active = _parse_date(candidate.signals.get("last_active_date"))
    if last_active:
        days_inactive = (date.today() - last_active).days
        if days_inactive > 180:
            anomalies.append(("inactive_180d_plus", 0.20))
        elif days_inactive > 90:
            anomalies.append(("inactive_90d_plus", 0.08))

    # --- Very low recruiter response rate.
    rrr = candidate.signals.get("recruiter_response_rate")
    if rrr is not None and rrr < 0.20:
        anomalies.append(("low_response_rate", 0.10))

    # --- Long notice period.
    notice = candidate.signals.get("notice_period_days")
    if notice is not None and notice > 120:
        anomalies.append(("long_notice_period", 0.08))

    # --- Outside India and not willing to relocate.
    willing = candidate.signals.get("willing_to_relocate", False)
    if candidate.country and candidate.country.lower() != "india" and not willing:
        anomalies.append(("outside_india_no_relocate", 0.15))

    # --- Title-chaser / job-hopper pattern (3+ jobs, each < 18 months).
    short_stints = [j for j in candidate.career_history if (j.get("duration_months") or 999) < 18]
    if len(candidate.career_history) >= 3 and len(short_stints) >= 3:
        anomalies.append(("job_hopper_pattern", 0.12))

    # --- Manager-only / no recent hands-on coding evidence.
    if "manager" in title_l or "lead" in title_l or "head of" in title_l:
        if career_backed_concepts == 0 and on_target_title:
            anomalies.append(("manager_no_recent_coding_evidence", 0.15))

    return anomalies
