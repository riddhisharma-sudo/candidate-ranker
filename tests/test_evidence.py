import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from parser import Candidate
from evidence import extract_concept_evidence
from fixtures import strong_fit_candidate, keyword_stuffer_candidate


def test_strong_candidate_has_career_backed_evidence():
    c = Candidate(strong_fit_candidate())
    evidence = extract_concept_evidence(c)
    assert evidence["vector_search"]["score"] > 0
    assert evidence["vector_search"]["best_source"] in (
        "career_description_text", "current_role_description_text",
    )
    assert evidence["hybrid_retrieval"]["score"] > 0
    assert evidence["eval_frameworks"]["score"] > 0


def test_keyword_stuffer_evidence_is_skills_only():
    c = Candidate(keyword_stuffer_candidate())
    evidence = extract_concept_evidence(c)
    # Should find SOME matches (skills list has RAG, Pinecone, etc.)
    matched = [k for k, v in evidence.items() if v["score"] > 0]
    assert matched, "expected at least one concept match from the skills list"
    for concept in matched:
        # None of these should be career-backed — it's a pure skills dump.
        assert evidence[concept]["best_source"] == "skills_text"


def test_evidence_score_bounded():
    c = Candidate(strong_fit_candidate())
    evidence = extract_concept_evidence(c)
    for info in evidence.values():
        assert 0.0 <= info["score"] <= 1.0
