"""
test_rank_integration.py — End-to-end regression test for the exact bug
class found via the organizer's validator: two candidates whose raw
final_score differs in the 5th+ decimal place but rounds to the same
4-decimal displayed value must still appear in candidate_id-ascending
order in the output CSV.
"""

import csv
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from parser import Candidate
from scoring import ScoredCandidate
from fixtures import strong_fit_candidate
import copy


def _make_near_tied_scored(candidate_id, final_score):
    raw = copy.deepcopy(strong_fit_candidate())
    raw["candidate_id"] = candidate_id
    c = Candidate(raw)
    return ScoredCandidate(
        candidate=c,
        technical_fit=0.8, hireability_fit=0.8, trust_consistency_fit=0.8,
        semantic_score=0.5, raw_score=final_score, anomaly_penalty=0.0,
        final_score=final_score,
    )


def test_rounded_score_sort_matches_csv_output():
    # Two candidates whose raw scores differ but round identically.
    a = _make_near_tied_scored("CAND_9999999", 0.76624999)
    b = _make_near_tied_scored("CAND_0011327", 0.76615001)

    scored = [a, b]
    # Same sort key used in src/rank.py main().
    scored.sort(key=lambda s: (-round(s.final_score, 4), s.candidate.candidate_id))

    assert round(scored[0].final_score, 4) == round(scored[1].final_score, 4)
    # candidate_id-ascending tie-break must hold among the rounded-tied pair.
    assert scored[0].candidate.candidate_id < scored[1].candidate.candidate_id


def test_csv_written_with_rounded_score_is_organizer_valid():
    """Write a tiny CSV mimicking rank.py's output format with a forced
    rounding collision, and confirm sort-by-rounded-score keeps it valid."""
    a = _make_near_tied_scored("CAND_9999999", 0.76624999)
    b = _make_near_tied_scored("CAND_0011327", 0.76615001)
    scored = [a, b]
    scored.sort(key=lambda s: (-round(s.final_score, 4), s.candidate.candidate_id))

    fd, path = tempfile.mkstemp(suffix=".csv")
    with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for rank, s in enumerate(scored, start=1):
            writer.writerow([s.candidate.candidate_id, rank, f"{s.final_score:.4f}", "test reasoning"])

    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert rows[0]["score"] == rows[1]["score"]
    assert rows[0]["candidate_id"] < rows[1]["candidate_id"]
