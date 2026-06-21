#!/usr/bin/env python3
"""
metrics.py — Computes the same metric family the organizer uses
(NDCG@10, NDCG@50, MAP, P@10, composite) against a hand-labeled gold set,
so we can locally estimate ranking quality before submitting (the
organizer's real ground truth is hidden, so this is necessarily a proxy
using our own best-effort relevance labels).

Gold CSV format expected: candidate_id,relevance  (relevance is an integer
0-3 tier, matching the organizer's "tier 0..3+" language in the spec).

Usage:
    python eval/metrics.py --submission submission.csv --gold eval/gold.csv
"""

import argparse
import csv
import math


def load_submission_order(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = sorted(csv.DictReader(f), key=lambda r: int(r["rank"]))
    return [r["candidate_id"] for r in rows]


def load_gold(path):
    with open(path, newline="", encoding="utf-8") as f:
        return {r["candidate_id"]: int(r["relevance"]) for r in csv.DictReader(f)}


def dcg(relevances):
    return sum(rel / math.log2(i + 2) for i, rel in enumerate(relevances))


def ndcg_at_k(ranked_ids, gold, k):
    rels = [gold.get(cid, 0) for cid in ranked_ids[:k]]
    ideal = sorted(gold.values(), reverse=True)[:k]
    actual_dcg = dcg(rels)
    ideal_dcg = dcg(ideal)
    return actual_dcg / ideal_dcg if ideal_dcg > 0 else 0.0


def average_precision(ranked_ids, gold, relevance_threshold=1):
    hits, precisions = 0, []
    for i, cid in enumerate(ranked_ids, start=1):
        if gold.get(cid, 0) >= relevance_threshold:
            hits += 1
            precisions.append(hits / i)
    return sum(precisions) / hits if hits else 0.0


def precision_at_k(ranked_ids, gold, k, relevance_threshold=3):
    top = ranked_ids[:k]
    relevant = sum(1 for cid in top if gold.get(cid, 0) >= relevance_threshold)
    return relevant / k if k else 0.0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--submission", required=True)
    p.add_argument("--gold", required=True)
    args = p.parse_args()

    ranked_ids = load_submission_order(args.submission)
    gold = load_gold(args.gold)

    ndcg10 = ndcg_at_k(ranked_ids, gold, 10)
    ndcg50 = ndcg_at_k(ranked_ids, gold, 50)
    map_score = average_precision(ranked_ids, gold)
    p10 = precision_at_k(ranked_ids, gold, 10)

    composite = 0.50 * ndcg10 + 0.30 * ndcg50 + 0.15 * map_score + 0.05 * p10

    print(f"NDCG@10:    {ndcg10:.4f}")
    print(f"NDCG@50:    {ndcg50:.4f}")
    print(f"MAP:        {map_score:.4f}")
    print(f"P@10:       {p10:.4f}")
    print(f"Composite:  {composite:.4f}")
    n_overlap = len(set(ranked_ids) & set(gold.keys()))
    print(f"\nGold/submission overlap: {n_overlap}/{len(gold)} gold-labeled "
          f"candidates appear in the submission's top {len(ranked_ids)}.")
    print(f"(Note: gold labels are our own best-effort hand labels sampled "
          f"independently from the full 100K pool, NOT the organizer's "
          f"hidden ground truth, and NOT derived from this ranker's own "
          f"output. Because the submission only contains the top 100 of "
          f"100,000 candidates, most randomly-sampled 'tier 3' gold "
          f"candidates will correctly NOT appear in it — that is expected, "
          f"not a bug. This script is most useful for relative A/B "
          f"comparison between two versions of the ranker, not as an "
          f"absolute quality score.)")


if __name__ == "__main__":
    main()
