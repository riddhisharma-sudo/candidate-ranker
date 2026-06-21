import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from parser import Candidate
from fixtures import strong_fit_candidate, hard_honeypot_candidate


def test_candidate_basic_fields():
    c = Candidate(strong_fit_candidate())
    assert c.candidate_id == "CAND_0000001"
    assert c.current_title == "Senior AI Engineer"
    assert c.years_of_experience == 7


def test_text_buckets_separate_sources():
    c = Candidate(strong_fit_candidate())
    assert "hybrid search" in c.career_description_text.lower()
    assert "faiss" in c.skills_text.lower()
    # skills text should NOT leak into career_description_text
    assert "expert" not in c.career_description_text.lower()


def test_career_span_computation():
    c = Candidate(strong_fit_candidate())
    span = c.total_career_span_years()
    assert span is not None
    assert span > 3.5  # ~53 months


def test_missing_optional_fields_dont_crash():
    raw = strong_fit_candidate()
    del raw["education"]
    c = Candidate(raw)
    assert c.education == []
    assert c.education_text == ""
