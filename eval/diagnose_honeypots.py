#!/usr/bin/env python3
"""
diagnose_honeypots.py — Runs honeypot detection across the full candidate
pool (not just the top 100) and reports counts/examples, so we can sanity
check our detector isn't over- or under-firing before trusting it.

Usage:
    python eval/diagnose_honeypots.py --candidates data/candidates.jsonl --max 100000
"""

import argparse
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from parser import load_any
from anomalies import detect_hard_honeypots


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--candidates", required=True)
    p.add_argument("--max", type=int, default=None)
    p.add_argument("--show-examples", type=int, default=5)
    args = p.parse_args()

    candidates = load_any(args.candidates)
    if args.max:
        candidates = candidates[: args.max]

    flagged = []
    reason_counts = {}
    for c in candidates:
        reasons = detect_hard_honeypots(c)
        if reasons:
            flagged.append((c, reasons))
            for r in reasons:
                key = r.split("(")[0].strip()[:40]
                reason_counts[key] = reason_counts.get(key, 0) + 1

    print(f"Total candidates checked: {len(candidates)}")
    print(f"Hard honeypots detected: {len(flagged)} "
          f"({len(flagged)/len(candidates):.2%})")
    print("\nReason breakdown (truncated keys):")
    for k, v in sorted(reason_counts.items(), key=lambda x: -x[1]):
        print(f"  {v:>5}  {k}")

    print(f"\nExample flagged candidates (showing {args.show_examples}):")
    for c, reasons in flagged[: args.show_examples]:
        print(f"  {c.candidate_id} ({c.current_title}): {reasons[0]}")


if __name__ == "__main__":
    main()
