import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from parser import Candidate
from evidence import extract_concept_evidence
from anomalies import detect_hard_honeypots, detect_soft_anomalies
from fixtures import (
    strong_fit_candidate, keyword_stuffer_candidate,
    hard_honeypot_candidate, honeypot_expert_zero_duration_candidate,
)


def test_strong_candidate_has_no_hard_honeypot():
    c = Candidate(strong_fit_candidate())
    reasons = detect_hard_honeypots(c)
    assert reasons == []


def test_current_job_with_end_date_is_honeypot():
    c = Candidate(hard_honeypot_candidate())
    reasons = detect_hard_honeypots(c)
    assert len(reasons) > 0


def test_expert_zero_duration_skills_is_honeypot():
    c = Candidate(honeypot_expert_zero_duration_candidate())
    reasons = detect_hard_honeypots(c)
    assert any("expert" in r for r in reasons)


def test_keyword_stuffer_triggers_soft_anomaly():
    c = Candidate(keyword_stuffer_candidate())
    evidence = extract_concept_evidence(c)
    anomalies = detect_soft_anomalies(c, evidence, on_target_title=False, jd_concept_total=len(evidence))
    tags = [t for t, _ in anomalies]
    assert "off_target_title_no_evidence" in tags or "severe_keyword_stuffing" in tags


def test_strong_candidate_has_minimal_anomalies():
    c = Candidate(strong_fit_candidate())
    evidence = extract_concept_evidence(c)
    anomalies = detect_soft_anomalies(c, evidence, on_target_title=True, jd_concept_total=len(evidence))
    tags = [t for t, _ in anomalies]
    assert "severe_keyword_stuffing" not in tags
    assert "off_target_title_no_evidence" not in tags
