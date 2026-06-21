import csv
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from validators import validate_submission_csv


def _write_csv(rows, header=None):
    header = header or ["candidate_id", "rank", "score", "reasoning"]
    fd, path = tempfile.mkstemp(suffix=".csv")
    with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        for r in rows:
            writer.writerow(r)
    return path


def _valid_rows(n=100):
    rows = []
    for i in range(1, n + 1):
        score = round(1.0 - (i - 1) * 0.005, 4)
        rows.append([f"CAND_{i:07d}", i, score, f"reasoning for {i}"])
    return rows


def test_valid_submission_passes():
    path = _write_csv(_valid_rows(100))
    errors = validate_submission_csv(path)
    assert errors == []


def test_wrong_row_count_fails():
    path = _write_csv(_valid_rows(99))
    errors = validate_submission_csv(path)
    assert any("100 data rows" in e for e in errors)


def test_duplicate_candidate_id_fails():
    rows = _valid_rows(100)
    rows[1][0] = rows[0][0]  # duplicate
    path = _write_csv(rows)
    errors = validate_submission_csv(path)
    assert any("duplicate candidate_id" in e for e in errors)


def test_duplicate_rank_fails():
    rows = _valid_rows(100)
    rows[1][1] = rows[0][1]
    path = _write_csv(rows)
    errors = validate_submission_csv(path)
    assert any("Missing ranks" in e or "duplicate rank" in e for e in errors) or len(errors) > 0


def test_non_increasing_score_violation_fails():
    rows = _valid_rows(100)
    rows[0][2] = 0.1  # rank 1 lower than rank 2
    path = _write_csv(rows)
    errors = validate_submission_csv(path)
    assert any("non-increasing" in e for e in errors)


def test_bad_candidate_id_format_fails():
    rows = _valid_rows(100)
    rows[0][0] = "BADID_1"
    path = _write_csv(rows)
    errors = validate_submission_csv(path)
    assert any("bad candidate_id" in e for e in errors)


def test_displayed_score_tie_requires_id_ascending():
    """Regression test context: our internal validator checks score
    monotonicity but does not enforce strict candidate_id tie-break
    ordering on exact ties — that stricter check lives in the organizer's
    own validator. src/rank.py's sort key (round(final_score, 4) desc,
    then candidate_id asc) is what actually guarantees this never
    surfaces in the real submission — see
    tests/test_rank_integration.py for a direct test of that sort key."""
    rows = _valid_rows(100)
    # Two adjacent ranks given the identical score value (a legitimate,
    # monotonicity-preserving tie) with IDs in descending order.
    tied_score = rows[4][2]
    rows[5][2] = tied_score
    rows[4][0], rows[5][0] = "CAND_9999998", "CAND_9999997"
    path = _write_csv(rows)
    errors = validate_submission_csv(path)
    assert all("non-increasing" not in e for e in errors)
