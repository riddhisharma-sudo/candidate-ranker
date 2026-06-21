#!/usr/bin/env python3
"""
rank.py — CLI entry point. Produces the submission CSV from a candidates
file (jsonl, jsonl.gz, or json array).

Usage:
    python src/rank.py --candidates ./data/candidates.jsonl --out ./submission.csv

Optional flags:
    --debug-json PATH     write top-100 debug JSON
    --debug-csv PATH      write top-100 debug CSV
    --profile-runtime     print timing breakdown to stderr
    --fast                skip the TF-IDF semantic layer (faster, slightly
                           weaker on plain-language Tier-5 candidates)
    --no-semantic          alias for --fast (kept for clarity in README)
    --top-k N              number of rows in the output CSV (default 100,
                            per the submission spec — do not change for the
                            real submission)
"""

import argparse
import csv
import sys
import time

from parser import load_any
from reasoning import build_reasoning
from scoring import score_candidate
from validators import validate_submission_csv
from audit import summarize_run


def parse_args():
    p = argparse.ArgumentParser(description="Rank candidates against the Redrob JD.")
    p.add_argument("--candidates", required=True, help="Path to candidates.jsonl / .json / .jsonl.gz")
    p.add_argument("--out", required=True, help="Path to write the submission CSV")
    p.add_argument("--debug-json", default=None)
    p.add_argument("--debug-csv", default=None)
    p.add_argument("--profile-runtime", action="store_true")
    p.add_argument("--fast", action="store_true", help="Skip TF-IDF semantic layer")
    p.add_argument("--no-semantic", action="store_true", help="Alias for --fast")
    p.add_argument("--top-k", type=int, default=100)
    return p.parse_args()


def main():
    args = parse_args()
    use_semantic = not (args.fast or args.no_semantic)

    t0 = time.time()
    candidates = load_any(args.candidates)
    load_time = time.time() - t0
    if not candidates:
        print("ERROR: no candidates loaded.", file=sys.stderr)
        sys.exit(1)

    semantic_scores = [0.0] * len(candidates)
    semantic_time = 0.0
    if use_semantic:
        t1 = time.time()
        try:
            from semantic import build_corpus_and_vectorizer, compute_semantic_scores
            vectorizer, jd_vector, matrix = build_corpus_and_vectorizer(candidates)
            semantic_scores = compute_semantic_scores(vectorizer, jd_vector, matrix)
        except ImportError:
            print("WARNING: scikit-learn not available, skipping semantic layer.", file=sys.stderr)
        semantic_time = time.time() - t1

    t2 = time.time()
    scored = [
        score_candidate(c, semantic_score=semantic_scores[i])
        for i, c in enumerate(candidates)
    ]
    scoring_time = time.time() - t2

    # Deterministic sort: round to the same precision written to the CSV
    # FIRST, then sort on that rounded value (desc) with candidate_id (asc)
    # as the tie-break. Sorting on the raw unrounded float can produce an
    # order where two rows display an identical 4-decimal score but are
    # NOT in candidate_id order, which fails the organizer's tie-break
    # check even though our internal ordering was technically consistent
    # with the more precise score.
    scored.sort(key=lambda s: (-round(s.final_score, 4), s.candidate.candidate_id))

    top_n = scored[: args.top_k]

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for rank, s in enumerate(top_n, start=1):
            reasoning = build_reasoning(s, rank)
            writer.writerow([
                s.candidate.candidate_id,
                rank,
                f"{s.final_score:.4f}",
                reasoning,
            ])

    total_time = time.time() - t0

    if args.debug_json:
        from debug import write_debug_json
        write_debug_json(args.debug_json, scored, top_k=max(args.top_k, 100))
    if args.debug_csv:
        from debug import write_debug_csv
        write_debug_csv(args.debug_csv, scored, top_k=max(args.top_k, 100))

    errors = validate_submission_csv(args.out)
    summary = summarize_run(scored, top_n=args.top_k)

    if args.profile_runtime:
        print(f"candidates loaded: {len(candidates)}", file=sys.stderr)
        print(f"semantic: {'enabled' if use_semantic else 'disabled'}", file=sys.stderr)
        print(f"hard honeypots in pool: "
              f"{sum(1 for s in scored if s.hard_honeypot_reasons)}", file=sys.stderr)
        print(f"hard honeypots in top {args.top_k}: "
              f"{summary['honeypot_count_in_top_n']}", file=sys.stderr)
        print(f"soft anomaly count in top {args.top_k}: "
              f"{summary['soft_anomaly_count_in_top_n']}", file=sys.stderr)
        print(f"top score: {summary['top_score']:.6f}", file=sys.stderr)
        print(f"rank {args.top_k} score: {summary['bottom_score']:.6f}", file=sys.stderr)
        print(f"load_time: {load_time:.2f}", file=sys.stderr)
        print(f"semantic_time: {semantic_time:.2f}", file=sys.stderr)
        print(f"scoring_time: {scoring_time:.2f}", file=sys.stderr)
        print(f"total_time: {total_time:.2f}", file=sys.stderr)

    if errors:
        print(f"WARNING: internal validator found {len(errors)} issue(s):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Wrote {len(top_n)} ranked candidates to {args.out}")


if __name__ == "__main__":
    main()
