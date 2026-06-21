"""
scoring.py — Combines technical_fit, hireability_fit, and trust_consistency
into a single composite score per candidate, applies anomaly penalties and
hard caps, and returns a fully-explained ScoredCandidate.

Formula (weights chosen to reflect the JD's own stated priorities: it
spends most of its text on technical bar and explicit disqualifiers, then
a meaningful chunk on availability/hireability, with trust/consistency as
a smaller but non-trivial modifier since the org explicitly cares about
honeypots and profile credibility):

    technical_fit =
          0.24 * career_evidence_fit
        + 0.20 * retrieval_ranking_fit
        + 0.16 * role_title_fit
        + 0.14 * production_system_fit
        + 0.10 * skill_quality_fit
        + 0.08 * experience_fit
        + 0.05 * product_startup_fit
        + 0.03 * coding_recency_fit

    technical_fit_with_semantic = 0.90 * technical_fit + 0.10 * semantic_score

    hireability_fit =
          0.20 * recent_activity_fit
        + 0.18 * recruiter_response_fit
        + 0.14 * avg_response_time_fit
        + 0.12 * notice_period_fit
        + 0.12 * location_fit
        + 0.08 * work_mode_fit
        + 0.06 * relocation_fit
        + 0.05 * interview_followthrough_fit
        + 0.03 * offer_acceptance_fit
        + 0.02 * contact_verified_fit

    trust_consistency_fit =
          0.22 * profile_completeness_fit
        + 0.20 * skill_duration_consistency_fit
        + 0.16 * assessment_quality_fit
        + 0.14 * github_signal_fit
        + 0.12 * career_stability_fit
        + 0.08 * education_relevance_fit
        + 0.08 * data_consistency_fit

    raw_score = 0.72 * technical_fit_with_semantic
              + 0.18 * hireability_fit
              + 0.10 * trust_consistency_fit

    penalized_score = raw_score - sum(soft_anomaly_penalty_weights)
    final_score     = clamp(min(penalized_score, score_cap_from_caps.py), 0, 1)

The 0.72 / 0.18 / 0.10 split keeps the ranking primarily about "can this
person actually do the job" while still letting unreachable or untrustworthy
candidates be meaningfully down-weighted, per the JD's explicit instruction
to discount low-availability candidates.
"""

from dataclasses import dataclass, field

import features
from anomalies import detect_hard_honeypots, detect_soft_anomalies
from caps import apply_caps
from evidence import extract_concept_evidence
from jd import ON_TARGET_TITLE_TERMS


@dataclass
class ScoredCandidate:
    candidate: object
    technical_fit: float
    hireability_fit: float
    trust_consistency_fit: float
    semantic_score: float
    raw_score: float
    anomaly_penalty: float
    final_score: float
    hard_honeypot_reasons: list = field(default_factory=list)
    soft_anomaly_tags: list = field(default_factory=list)
    active_caps: list = field(default_factory=list)
    evidence: dict = field(default_factory=dict)


def _is_on_target_title(candidate):
    return any(t in candidate.current_title.lower() for t in ON_TARGET_TITLE_TERMS)


def score_candidate(candidate, semantic_score=0.0):
    evidence = extract_concept_evidence(candidate)
    signals = candidate.signals

    # --- technical fit ---
    tech_components = {
        "career_evidence_fit": features.career_evidence_fit(evidence),
        "retrieval_ranking_fit": features.retrieval_ranking_fit(evidence),
        "role_title_fit": features.role_title_fit(candidate),
        "production_system_fit": features.production_system_fit(evidence),
        "skill_quality_fit": features.skill_quality_fit(candidate, evidence),
        "experience_fit": features.experience_fit(candidate),
        "product_startup_fit": features.product_startup_fit(candidate),
        "coding_recency_fit": features.coding_recency_fit(candidate),
    }
    technical_fit = (
        0.24 * tech_components["career_evidence_fit"]
        + 0.20 * tech_components["retrieval_ranking_fit"]
        + 0.16 * tech_components["role_title_fit"]
        + 0.14 * tech_components["production_system_fit"]
        + 0.10 * tech_components["skill_quality_fit"]
        + 0.08 * tech_components["experience_fit"]
        + 0.05 * tech_components["product_startup_fit"]
        + 0.03 * tech_components["coding_recency_fit"]
    )
    technical_fit_with_semantic = 0.90 * technical_fit + 0.10 * semantic_score

    # --- hireability fit ---
    hire_components = {
        "recent_activity_fit": features.recent_activity_fit(signals),
        "recruiter_response_fit": features.recruiter_response_fit(signals),
        "avg_response_time_fit": features.avg_response_time_fit(signals),
        "notice_period_fit": features.notice_period_fit(signals),
        "location_fit": features.location_fit(candidate),
        "work_mode_fit": features.work_mode_fit(signals),
        "relocation_fit": features.relocation_fit(candidate, signals),
        "interview_followthrough_fit": features.interview_followthrough_fit(signals),
        "offer_acceptance_fit": features.offer_acceptance_fit(signals),
        "contact_verified_fit": features.contact_verified_fit(signals),
    }
    hireability_fit = (
        0.20 * hire_components["recent_activity_fit"]
        + 0.18 * hire_components["recruiter_response_fit"]
        + 0.14 * hire_components["avg_response_time_fit"]
        + 0.12 * hire_components["notice_period_fit"]
        + 0.12 * hire_components["location_fit"]
        + 0.08 * hire_components["work_mode_fit"]
        + 0.06 * hire_components["relocation_fit"]
        + 0.05 * hire_components["interview_followthrough_fit"]
        + 0.03 * hire_components["offer_acceptance_fit"]
        + 0.02 * hire_components["contact_verified_fit"]
    )

    # --- trust / consistency fit ---
    hard_honeypot_reasons = detect_hard_honeypots(candidate)
    trust_components = {
        "profile_completeness_fit": features.profile_completeness_fit(signals),
        "skill_duration_consistency_fit": features.skill_duration_consistency_fit(candidate),
        "assessment_quality_fit": features.assessment_quality_fit(signals),
        "github_signal_fit": features.github_signal_fit(signals),
        "career_stability_fit": features.career_stability_fit(candidate),
        "education_relevance_fit": features.education_relevance_fit(candidate),
        "data_consistency_fit": features.data_consistency_fit(candidate, hard_honeypot_reasons),
    }
    trust_consistency_fit = (
        0.22 * trust_components["profile_completeness_fit"]
        + 0.20 * trust_components["skill_duration_consistency_fit"]
        + 0.16 * trust_components["assessment_quality_fit"]
        + 0.14 * trust_components["github_signal_fit"]
        + 0.12 * trust_components["career_stability_fit"]
        + 0.08 * trust_components["education_relevance_fit"]
        + 0.08 * trust_components["data_consistency_fit"]
    )

    raw_score = (
        0.72 * technical_fit_with_semantic
        + 0.18 * hireability_fit
        + 0.10 * trust_consistency_fit
    )

    on_target_title = _is_on_target_title(candidate)
    soft_anomalies = detect_soft_anomalies(candidate, evidence, on_target_title, len(evidence))
    anomaly_penalty = sum(weight for _, weight in soft_anomalies)
    soft_tags = [tag for tag, _ in soft_anomalies]

    penalized_score = raw_score - anomaly_penalty
    final_score, active_caps = apply_caps(
        penalized_score, candidate, hard_honeypot_reasons, soft_tags
    )
    final_score = max(0.0, min(1.0, final_score))

    return ScoredCandidate(
        candidate=candidate,
        technical_fit=technical_fit_with_semantic,
        hireability_fit=hireability_fit,
        trust_consistency_fit=trust_consistency_fit,
        semantic_score=semantic_score,
        raw_score=raw_score,
        anomaly_penalty=anomaly_penalty,
        final_score=final_score,
        hard_honeypot_reasons=hard_honeypot_reasons,
        soft_anomaly_tags=soft_tags,
        active_caps=active_caps,
        evidence=evidence,
    )
