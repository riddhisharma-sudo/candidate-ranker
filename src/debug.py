"""
debug.py — Writes human-inspectable debug artifacts (JSON + CSV) for the
top-N scored candidates, so we can sanity-check the ranker's behavior
without re-running the full pipeline.
"""

import csv
import json


def write_debug_json(path, scored_list, top_k=100):
    out = []
    for rank, s in enumerate(scored_list[:top_k], start=1):
        c = s.candidate
        out.append({
            "rank": rank,
            "candidate_id": c.candidate_id,
            "final_score": round(s.final_score, 6),
            "technical_fit": round(s.technical_fit, 4),
            "hireability_fit": round(s.hireability_fit, 4),
            "trust_consistency_fit": round(s.trust_consistency_fit, 4),
            "semantic_score": round(s.semantic_score, 4),
            "raw_score": round(s.raw_score, 4),
            "anomaly_penalty": round(s.anomaly_penalty, 4),
            "hard_honeypot_reasons": s.hard_honeypot_reasons,
            "soft_anomaly_tags": s.soft_anomaly_tags,
            "active_caps": s.active_caps,
            "current_title": c.current_title,
            "current_company": c.current_company,
            "years_of_experience": c.years_of_experience,
            "location": c.location,
            "country": c.country,
        })
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)


def write_debug_csv(path, scored_list, top_k=100):
    fields = [
        "rank", "candidate_id", "final_score", "technical_fit",
        "hireability_fit", "trust_consistency_fit", "semantic_score",
        "raw_score", "anomaly_penalty", "hard_honeypot_count",
        "soft_anomaly_tags", "active_caps", "current_title",
        "current_company", "years_of_experience", "location", "country",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for rank, s in enumerate(scored_list[:top_k], start=1):
            c = s.candidate
            writer.writerow({
                "rank": rank,
                "candidate_id": c.candidate_id,
                "final_score": round(s.final_score, 6),
                "technical_fit": round(s.technical_fit, 4),
                "hireability_fit": round(s.hireability_fit, 4),
                "trust_consistency_fit": round(s.trust_consistency_fit, 4),
                "semantic_score": round(s.semantic_score, 4),
                "raw_score": round(s.raw_score, 4),
                "anomaly_penalty": round(s.anomaly_penalty, 4),
                "hard_honeypot_count": len(s.hard_honeypot_reasons),
                "soft_anomaly_tags": "|".join(s.soft_anomaly_tags),
                "active_caps": "|".join(s.active_caps),
                "current_title": c.current_title,
                "current_company": c.current_company,
                "years_of_experience": c.years_of_experience,
                "location": c.location,
                "country": c.country,
            })
