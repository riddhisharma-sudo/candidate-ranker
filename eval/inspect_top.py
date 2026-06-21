#!/usr/bin/env python3
"""
inspect_top.py — Pretty-prints the top-K rows of a debug CSV (produced by
rank.py --debug-csv) for quick manual sanity-checking.

Usage:
    python eval/inspect_top.py --debug outputs/top100_debug.csv --k 25
"""

import argparse
import csv


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--debug", required=True)
    p.add_argument("--k", type=int, default=25)
    args = p.parse_args()

    with open(args.debug, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    for row in rows[: args.k]:
        flags = []
        if row.get("hard_honeypot_count", "0") != "0":
            flags.append("HONEYPOT")
        if row.get("soft_anomaly_tags"):
            flags.append(row["soft_anomaly_tags"])
        flag_str = f"  [{' | '.join(flags)}]" if flags else ""
        print(
            f"#{row['rank']:>3}  {row['candidate_id']}  "
            f"score={float(row['final_score']):.4f}  "
            f"{row['current_title']} @ {row['current_company']} "
            f"({row['years_of_experience']}y, {row['location']}){flag_str}"
        )


if __name__ == "__main__":
    main()
