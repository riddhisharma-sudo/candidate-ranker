import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from parser import Candidate
from scoring import score_candidate
from fixtures import (
    strong_fit_candidate, keyword_stuffer_candidate,
    hard_honeypot_candidate, honeypot_expert_zero_duration_candidate,
    plain_language_tier5_candidate, unreachable_candidate,
)


def test_strong_candidate_scores_high():
    c = Candidate(strong_fit_candidate())
    s = score_candidate(c)
    assert s.final_score > 0.6


def test_keyword_stuffer_scores_low():
    c = Candidate(keyword_stuffer_candidate())
    s = score_candidate(c)
    assert s.final_score < 0.45


def test_hard_honeypot_capped_near_zero():
    c = Candidate(hard_honeypot_candidate())
    s = score_candidate(c)
    assert s.final_score <= 0.20
    assert s.hard_honeypot_reasons


def test_expert_zero_duration_honeypot_capped():
    c = Candidate(honeypot_expert_zero_duration_candidate())
    s = score_candidate(c)
    assert s.final_score <= 0.20


def test_strong_candidate_beats_keyword_stuffer():
    """Core anti-trap property: career-backed evidence must outrank a
    skills-list-only profile with the same buzzwords, regardless of title."""
    strong = score_candidate(Candidate(strong_fit_candidate()))
    stuffer = score_candidate(Candidate(keyword_stuffer_candidate()))
    assert strong.final_score > stuffer.final_score


def test_strong_candidate_beats_hard_honeypot():
    strong = score_candidate(Candidate(strong_fit_candidate()))
    honeypot = score_candidate(Candidate(hard_honeypot_candidate()))
    assert strong.final_score > honeypot.final_score


def test_plain_language_candidate_scores_meaningfully_above_zero():
    """JD explicitly wants plain-language candidates with real career
    evidence to be found even without buzzwords like RAG/Pinecone."""
    c = Candidate(plain_language_tier5_candidate())
    s = score_candidate(c)
    assert s.final_score > 0.3
    assert s.hard_honeypot_reasons == []


def test_unreachable_candidate_scores_lower_than_reachable_twin():
    """Same technical profile, but unreachable on hireability signals,
    must score lower — per JD's explicit instruction to down-weight
    unavailable candidates."""
    reachable = score_candidate(Candidate(strong_fit_candidate()))
    unreachable = score_candidate(Candidate(unreachable_candidate()))
    assert unreachable.final_score < reachable.final_score


def test_score_always_bounded():
    for fixture in [
        strong_fit_candidate(), keyword_stuffer_candidate(),
        hard_honeypot_candidate(), honeypot_expert_zero_duration_candidate(),
        plain_language_tier5_candidate(), unreachable_candidate(),
    ]:
        s = score_candidate(Candidate(fixture))
        assert 0.0 <= s.final_score <= 1.0
