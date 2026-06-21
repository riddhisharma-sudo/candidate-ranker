"""
evidence.py — Source-aware evidence extraction.

The JD is explicit: "A candidate who has all the AI keywords listed as
skills but whose title is 'Marketing Manager' is not a fit." So a concept
match in a skills list is treated as much weaker evidence than the same
concept appearing in an actual job description of work performed.

For each candidate and each concept family in jd.CONCEPT_FAMILIES, we look
for matches in several text buckets, each carrying a different trust weight,
and combine them into a single per-concept evidence score in [0, 1].
"""

import re

from jd import CONCEPT_FAMILIES

# Trust weight per text source. Career/current-role descriptions are the
# strongest evidence (you actually wrote about doing the work). Skills-list
# membership alone is the weakest (anyone can list a skill).
SOURCE_WEIGHTS = {
    "career_description_text": 1.00,
    "current_role_description_text": 1.00,
    "current_title_text": 0.85,
    "past_title_text": 0.70,
    "summary_headline_text": 0.45,
    "company_industry_text": 0.35,
    "skills_text": 0.25,
    "education_text": 0.20,
}


def _term_in_text(term, text_lower):
    """Whole-ish word containment check; cheap and good enough for short
    multi-word technical terms."""
    return term in text_lower


def extract_concept_evidence(candidate):
    """Returns dict: concept_family -> {
        'score': float in [0,1],
        'matched_terms': set(),
        'best_source': str,
    }
    score is computed as the MAX trust-weighted hit across sources that
    contain at least one term from the family, then boosted slightly for
    multiple independent term hits in the same strong source (shows depth,
    not just a single buzzword).
    """
    text_cache = {
        src: getattr(candidate, src, "").lower()
        for src in SOURCE_WEIGHTS
    }

    out = {}
    for concept, terms in CONCEPT_FAMILIES.items():
        best_score = 0.0
        best_source = None
        matched_terms = set()
        strong_source_hits = 0

        for src, weight in SOURCE_WEIGHTS.items():
            text_lower = text_cache[src]
            if not text_lower:
                continue
            hits = [t for t in terms if _term_in_text(t, text_lower)]
            if not hits:
                continue
            matched_terms.update(hits)
            if src in ("career_description_text", "current_role_description_text"):
                strong_source_hits += len(hits)
            score_here = weight
            if score_here > best_score:
                best_score = score_here
                best_source = src

        # Small depth bonus: 2+ distinct terms found in a *strong* (career)
        # source suggests real depth, not a single name-drop. Capped so it
        # can't push score above 1.0.
        if strong_source_hits >= 2:
            best_score = min(1.0, best_score + 0.10)
        elif strong_source_hits >= 4:
            best_score = min(1.0, best_score + 0.18)

        out[concept] = {
            "score": best_score,
            "matched_terms": matched_terms,
            "best_source": best_source,
        }
    return out


def concept_summary_terms(evidence, top_k=4):
    """Flatten matched terms across all concepts with score > 0, for use
    in reasoning text. Returns top_k most "interesting" (longest / most
    specific) terms, sorted by concept score descending."""
    pairs = []
    for concept, info in evidence.items():
        if info["score"] <= 0:
            continue
        for term in info["matched_terms"]:
            pairs.append((info["score"], len(term), term))
    pairs.sort(key=lambda x: (-x[0], -x[1]))
    seen = set()
    result = []
    for _, _, term in pairs:
        if term in seen:
            continue
        seen.add(term)
        result.append(term)
        if len(result) >= top_k:
            break
    return result
