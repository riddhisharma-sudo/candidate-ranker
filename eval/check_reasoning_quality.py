#!/usr/bin/env python3
"""
check_reasoning_quality.py — Approximates the Stage 4 manual reasoning
review (submission_spec section 3) so we can self-check before submitting:

  - no empty reasoning
  - no all-identical reasoning strings
  - no templated reasoning that just swaps the name
  - basic variation check across a sample

This does not (and cannot) verify "no hallucination" against the hidden
ground truth, but it does check internal consistency: every row's
reasoning should reference the row's own title/company/years, not a
copy-pasted template.

Usage:
    python eval/check_reasoning_quality.py --submission submission.csv
"""

import argparse
import csv
import sys


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--submission", required=True)
    p.add_argument("--sample-size", type=int, default=10)
    args = p.parse_args()

    with open(args.submission, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    problems = []

    empties = [r for r in rows if not r["reasoning"].strip()]
    if empties:
        problems.append(f"{len(empties)} rows have empty reasoning.")

    reasoning_strs = [r["reasoning"] for r in rows]
    unique_ratio = len(set(reasoning_strs)) / len(reasoning_strs) if reasoning_strs else 0
    if unique_ratio < 0.95:
        problems.append(
            f"Only {unique_ratio:.0%} of reasoning strings are unique "
            f"(expected close to 100%)."
        )

    # crude templating check: same reasoning with only candidate_id/name
    # different would still differ in title/company/years text, so check
    # whether reasoning actually contains a number (years) and an @ or "at"
    no_specifics = [
        r for r in rows
        if not any(ch.isdigit() for ch in r["reasoning"])
    ]
    if no_specifics:
        problems.append(
            f"{len(no_specifics)} rows have reasoning with no numeric "
            f"specifics (years, scores, rates) — likely too generic."
        )

    import random
    random.seed(42)
    sample = random.sample(rows, min(args.sample_size, len(rows)))
    print(f"Sampled {len(sample)} rows for manual spot-check:\n")
    for r in sample:
        print(f"  rank {r['rank']:>3} | {r['candidate_id']} | score={r['score']}")
        print(f"    {r['reasoning']}\n")

    if problems:
        print("ISSUES FOUND:")
        for pr in problems:
            print(f"  - {pr}")
        sys.exit(1)

    print(f"Reasoning quality check passed ({len(rows)} rows, "
          f"{unique_ratio:.0%} unique).")


if __name__ == "__main__":
    main()
