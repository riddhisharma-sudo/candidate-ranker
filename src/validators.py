"""
validators.py — Internal pre-flight validation of the submission CSV,
mirroring the organizer's validate_submission.py rules (section 2-3 of the
submission spec) so we catch format errors before ever uploading.

This is intentionally a near-duplicate of the organizer's checks (rewritten
independently, not copied) so we have a fast in-process check we can call
from rank.py and from tests without shelling out.
"""

import csv
import re
from pathlib import Path

REQUIRED_HEADER = ["candidate_id", "rank", "score", "reasoning"]
CANDIDATE_ID_PATTERN = re.compile(r"^CAND_[0-9]{7}$")
EXPECTED_DATA_ROWS = 100


def validate_submission_csv(path):
    """Returns a list of error strings; empty list means valid."""
    errors = []
    p = Path(path)

    if p.suffix.lower() != ".csv":
        errors.append("Filename must use a .csv extension.")

    try:
        with open(p, "r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            try:
                header = next(reader)
            except StopIteration:
                errors.append("File is empty; missing header row.")
                return errors

            if header != REQUIRED_HEADER:
                errors.append(
                    f"Header must be exactly {REQUIRED_HEADER}, found {header}."
                )

            rows = [r for r in reader if any(cell.strip() for cell in r)]
    except UnicodeDecodeError:
        errors.append("File must be UTF-8 encoded.")
        return errors
    except OSError as e:
        errors.append(f"Cannot read file: {e}")
        return errors

    if len(rows) != EXPECTED_DATA_ROWS:
        errors.append(f"Expected exactly {EXPECTED_DATA_ROWS} data rows, found {len(rows)}.")

    seen_ids, seen_ranks = set(), set()
    by_rank = []

    for i, cells in enumerate(rows):
        row_num = i + 2
        if len(cells) != len(REQUIRED_HEADER):
            errors.append(f"Row {row_num}: expected {len(REQUIRED_HEADER)} columns, got {len(cells)}.")
            continue
        row = dict(zip(REQUIRED_HEADER, cells))
        cid = row["candidate_id"].strip()

        if not CANDIDATE_ID_PATTERN.match(cid):
            errors.append(f"Row {row_num}: bad candidate_id format '{cid}'.")
        elif cid in seen_ids:
            errors.append(f"Row {row_num}: duplicate candidate_id '{cid}'.")
        else:
            seen_ids.add(cid)

        try:
            rank = int(row["rank"].strip())
            if not 1 <= rank <= 100:
                errors.append(f"Row {row_num}: rank {rank} out of range 1-100.")
            elif rank in seen_ranks:
                errors.append(f"Row {row_num}: duplicate rank {rank}.")
            else:
                seen_ranks.add(rank)
        except ValueError:
            errors.append(f"Row {row_num}: rank is not an integer.")
            rank = None

        try:
            score = float(row["score"].strip())
        except ValueError:
            errors.append(f"Row {row_num}: score is not a float.")
            score = None

        if rank is not None and score is not None:
            by_rank.append((rank, score, cid))

    missing = set(range(1, EXPECTED_DATA_ROWS + 1)) - seen_ranks
    if missing:
        errors.append(f"Missing ranks: {sorted(missing)}")

    by_rank.sort(key=lambda x: x[0])
    for i in range(len(by_rank) - 1):
        r1, s1, _ = by_rank[i]
        r2, s2, _ = by_rank[i + 1]
        if s1 < s2:
            errors.append(f"Score not non-increasing: rank {r1} ({s1}) < rank {r2} ({s2}).")

    return errors
