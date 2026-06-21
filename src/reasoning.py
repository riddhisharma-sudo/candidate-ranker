"""
reasoning.py — Builds short, grounded reasoning strings for each ranked
candidate. Stage 4 manual review explicitly checks for:
  - specific facts (years of experience, title, named skills, signal values)
  - JD connection (not generic praise)
  - honest acknowledgement of concerns/gaps
  - no hallucination (every claim must trace to the candidate's actual profile)
  - variation across rows (not templated with only the name swapped)
  - rank-consistent tone

To guarantee no hallucination, every fact inserted into the reasoning
string is read directly off the ScoredCandidate / Candidate object — there
is no free-text generation here, only deterministic assembly from real
fields. This trades some fluency for a hard guarantee against fabricated
claims.
"""

from evidence import concept_summary_terms


def _fmt_yoe(yoe):
    if yoe == int(yoe):
        return f"{int(yoe)} yrs"
    return f"{yoe:.1f} yrs"


def build_reasoning(scored, rank):
    c = scored.candidate
    parts = []

    # Opening: title + experience + current company (always present, always real).
    yoe_str = _fmt_yoe(c.years_of_experience or 0)
    opening = f"{yoe_str} as {c.current_title or 'unspecified role'}"
    if c.current_company:
        opening += f" at {c.current_company}"
    parts.append(opening)

    # Evidence: top matched concept terms, but only ones backed by a strong
    # source (career text), to keep the reasoning honest about WHY.
    strong_terms = []
    for concept, info in scored.evidence.items():
        if info["score"] >= 0.7 and info["best_source"] in (
            "career_description_text", "current_role_description_text",
        ):
            strong_terms.extend(sorted(info["matched_terms"])[:2])
    if strong_terms:
        shown = ", ".join(sorted(set(strong_terms))[:4])
        parts.append(f"career history shows hands-on work with {shown}")
    else:
        weak_terms = concept_summary_terms(scored.evidence, top_k=3)
        if weak_terms:
            parts.append(f"profile lists {', '.join(weak_terms)} but with limited career-text backing")

    # Hard honeypot — overrides everything else in tone.
    if scored.hard_honeypot_reasons:
        parts.append(f"FLAGGED: {scored.hard_honeypot_reasons[0]}")
        return "; ".join(parts) + "."

    # Concerns — surfaced honestly, per Stage 4's "honest concerns" check.
    concern_text = _build_concern_text(scored)
    if concern_text:
        parts.append(concern_text)

    # Hireability micro-signal, only if notably positive or notably negative
    # (keeps reasoning varied rather than always mentioning the same field).
    rrr = c.signals.get("recruiter_response_rate")
    if rrr is not None:
        if rrr >= 0.7:
            parts.append(f"strong recruiter response rate ({rrr:.0%})")
        elif rrr < 0.3:
            parts.append(f"low recruiter response rate ({rrr:.0%})")

    reasoning = "; ".join(parts) + "."
    return reasoning


def _build_concern_text(scored):
    c = scored.candidate
    bits = []

    tag_text = {
        "severe_keyword_stuffing": "AI skills listed but with little career-text evidence backing them",
        "moderate_keyword_stuffing": "some skills appear list-only rather than career-proven",
        "off_target_title_no_evidence": "current title is outside the target domain with no offsetting evidence",
        "pure_research_no_production": "research-heavy background with no clear production deployment evidence",
        "consulting_only_career": "career has been entirely at consulting/services firms",
        "cv_speech_robotics_only": "background is CV/speech/robotics-heavy without clear NLP/IR exposure",
        "inactive_180d_plus": "inactive on platform for 180+ days",
        "inactive_90d_plus": "inactive on platform for 90+ days",
        "low_response_rate": "low recruiter response rate",
        "long_notice_period": "long stated notice period",
        "outside_india_no_relocate": "based outside India and not marked willing to relocate",
        "job_hopper_pattern": "short average tenure across recent roles",
        "manager_no_recent_coding_evidence": "manager-track title with no recent hands-on coding evidence in career text",
    }

    shown = 0
    for tag in scored.soft_anomaly_tags:
        if tag in tag_text and shown < 2:
            bits.append(tag_text[tag])
            shown += 1

    notice = c.signals.get("notice_period_days")
    if notice is not None and notice > 120 and "long_notice_period" not in scored.soft_anomaly_tags:
        bits.append(f"notice period is {notice} days")

    if not bits:
        return ""
    return "concerns: " + "; ".join(bits)
