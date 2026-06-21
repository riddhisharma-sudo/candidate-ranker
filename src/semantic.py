"""
semantic.py — A lightweight, fully local TF-IDF similarity layer.

This exists to catch candidates who describe genuinely relevant work in
plain language without using any of our concept-family surface forms
verbatim (the JD explicitly calls this out: "A Tier 5 candidate may not
use the words 'RAG' or 'Pinecone' ... but if their career history shows
they built a recommendation system at a product company, they're a fit").

We deliberately do NOT use sentence-transformers/torch/hosted embeddings —
no GPU, no network, and we want startup time and memory to stay small and
predictable across a 100K-row corpus. scikit-learn's TfidfVectorizer +
cosine similarity against a hand-written JD reference text is enough to
serve as a *small* boost on top of the rule-based technical_fit; it is not
allowed to dominate the ranking on its own (see scoring.py's 0.90/0.10
blend).
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

JD_REFERENCE_TEXT = """
Senior AI engineer building production embeddings based retrieval systems
deployed to real users. Experience with vector databases or hybrid search
infrastructure such as pinecone weaviate qdrant milvus opensearch
elasticsearch faiss. Strong python production code quality. Designed
evaluation frameworks for ranking systems ndcg mrr map offline online
correlation ab test interpretation. Shipped end to end ranking search or
recommendation system to real users at meaningful scale. Built recommendation
engine, candidate matching system, search relevance, personalization,
re-ranking, cross encoder, dense retrieval, bm25 hybrid search, embedding
drift, index refresh, retrieval quality regression in production. Worked at
a product company, not purely a services or consulting firm. Owns the
intelligence layer, ranking, retrieval and matching systems for a
recruiting marketplace product.
"""


def build_corpus_and_vectorizer(candidates, max_features=20000):
    """Fits a TF-IDF vectorizer on the full candidate corpus + the JD
    reference text, so vocabulary and IDF weights reflect this dataset.
    Returns (vectorizer, jd_vector, candidate_matrix)."""
    texts = [c.all_text_blob() for c in candidates]
    vectorizer = TfidfVectorizer(
        max_features=max_features,
        ngram_range=(1, 2),
        min_df=2,
        stop_words="english",
    )
    candidate_matrix = vectorizer.fit_transform(texts)
    jd_vector = vectorizer.transform([JD_REFERENCE_TEXT])
    return vectorizer, jd_vector, candidate_matrix


def compute_semantic_scores(vectorizer, jd_vector, candidate_matrix):
    """Cosine similarity of every candidate row against the JD reference
    vector, min-max normalized into [0, 1] across the corpus so the scale
    is stable regardless of absolute TF-IDF magnitudes."""
    sims = cosine_similarity(candidate_matrix, jd_vector).ravel()
    lo, hi = sims.min(), sims.max()
    if hi - lo < 1e-9:
        return [0.0] * len(sims)
    return ((sims - lo) / (hi - lo)).tolist()
