#!/usr/bin/env python3
"""
compare_runs.py — Compares two debug CSVs (e.g. from two different scoring
formula iterations) to see how the top-N list changed: which candidates
entered/left, and how much ranks shifted for ones that stayed.

Usage:
    python eval/compare_runs.py --old outputs/v1_debug.csv --new outputs/v2_debug.csv
"""

import argparse
import csv


def load_ranks(path):
    with open(path, newline="", encoding="utf-8") as f:
        return {r["candidate_id"]: int(r["rank"]) for r in csv.DictReader(f)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--old", required=True)
    p.add_argument("--new", required=True)
    args = p.parse_args()

    old_ranks = load_ranks(args.old)
    new_ranks = load_ranks(args.new)

    old_set, new_set = set(old_ranks), set(new_ranks)
    entered = new_set - old_set
    left = old_set - new_set
    stayed = old_set & new_set

    print(f"Old top-N: {len(old_ranks)}  New top-N: {len(new_ranks)}")
    print(f"Entered: {len(entered)}  Left: {len(left)}  Stayed: {len(stayed)}")

    shifts = [(cid, old_ranks[cid], new_ranks[cid]) for cid in stayed]
    shifts.sort(key=lambda x: abs(x[1] - x[2]), reverse=True)

    print("\nBiggest rank shifts among candidates present in both runs:")
    for cid, old_r, new_r in shifts[:15]:
        direction = "UP" if new_r < old_r else "DOWN"
        print(f"  {cid}: {old_r} -> {new_r}  ({direction} {abs(old_r - new_r)})")

    if entered:
        print(f"\nNewly entered (sample of {min(10,len(entered))}):")
        for cid in list(entered)[:10]:
            print(f"  {cid}  (new rank {new_ranks[cid]})")

    if left:
        print(f"\nDropped out (sample of {min(10,len(left))}):")
        for cid in list(left)[:10]:
            print(f"  {cid}  (was rank {old_ranks[cid]})")


if __name__ == "__main__":
    main()
