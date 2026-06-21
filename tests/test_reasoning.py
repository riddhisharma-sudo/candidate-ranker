import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from parser import Candidate
from scoring import score_candidate
from reasoning import build_reasoning
from fixtures import (
    strong_fit_candidate, keyword_stuffer_candidate, hard_honeypot_candidate,
)


def test_reasoning_is_nonempty_and_grounded():
    c = Candidate(strong_fit_candidate())
    s = score_candidate(c)
    text = build_reasoning(s, rank=1)
    assert text
    assert "Senior AI Engineer" in text
    assert "7 yrs" in text or "7.0 yrs" in text


def test_reasoning_no_hallucinated_skills():
    """Every matched term mentioned in reasoning must trace back to the
    candidate's own evidence dict (no invented skills)."""
    c = Candidate(strong_fit_candidate())
    s = score_candidate(c)
    text = build_reasoning(s, rank=1).lower()
    all_matched_terms = set()
    for info in s.evidence.values():
        all_matched_terms.update(t.lower() for t in info["matched_terms"])
    # crude check: any quoted technical term sequence in the reasoning that
    # looks like a concept term should be in the matched set
    for term in ["pinecone", "qdrant", "milvus"]:
        if term in text:
            assert term in all_matched_terms


def test_honeypot_reasoning_flags_clearly():
    c = Candidate(hard_honeypot_candidate())
    s = score_candidate(c)
    text = build_reasoning(s, rank=99)
    assert "FLAGGED" in text


def test_reasoning_varies_across_candidates():
    c1 = score_candidate(Candidate(strong_fit_candidate()))
    c2 = score_candidate(Candidate(keyword_stuffer_candidate()))
    r1 = build_reasoning(c1, rank=1)
    r2 = build_reasoning(c2, rank=80)
    assert r1 != r2
