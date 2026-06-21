"""
jd.py — Encodes the Senior AI Engineer (Redrob AI) job description as
structured, checkable concepts instead of a flat keyword bag.

The JD is deliberately written to punish keyword-matching: it explicitly
calls out keyword-stuffers, plain-language Tier-5 candidates, framework
tourists, and title-chasers as anti-patterns. So this module groups terms
into *concept families* and elsewhere (evidence.py) we check WHERE a term
appears (career description vs. skills list) before trusting it.
"""

# ---------------------------------------------------------------------------
# Core technical concept families for "AI Engineer — retrieval/ranking"
# Each family is a list of surface forms (lowercased) that count as evidence
# for that concept. Families are scored independently, then combined.
# ---------------------------------------------------------------------------

CONCEPT_FAMILIES = {
    "embeddings": [
        "embedding", "embeddings", "sentence-transformers", "sentence transformers",
        "bge", "e5", "openai embeddings", "text embedding", "dense vector",
        "word2vec", "doc2vec", "embedding drift",
    ],
    "vector_search": [
        "vector database", "vector db", "pinecone", "weaviate", "qdrant",
        "milvus", "faiss", "opensearch", "elasticsearch", "vector index",
        "ann search", "approximate nearest neighbor", "hnsw", "pgvector",
    ],
    "hybrid_retrieval": [
        "hybrid search", "hybrid retrieval", "bm25", "dense retrieval",
        "sparse retrieval", "reranking", "re-ranking", "rerank", "cross-encoder",
        "cross encoder", "bi-encoder", "bi encoder", "retrieval augmented",
        "rag",
    ],
    "ranking_systems": [
        "ranking system", "learning to rank", "learning-to-rank", "ltr",
        "recommendation system", "recommender system", "search relevance",
        "candidate ranking", "matching system", "personalization",
        "xgboost ranking", "neural ranking",
    ],
    "eval_frameworks": [
        "ndcg", "mrr", "map@", "mean average precision", "precision@",
        "recall@", "p@10", "offline evaluation", "online evaluation",
        "a/b test", "ab test", "offline-to-online", "evaluation framework",
        "relevance judgment",
    ],
    "llm_systems": [
        "llm", "large language model", "fine-tuning", "fine tuning",
        "lora", "qlora", "peft", "prompt engineering", "gpt", "claude",
        "transformer", "instruction tuning",
    ],
    "production_ml": [
        "deployed to production", "production deployment", "deployed model",
        "model serving", "ml pipeline", "ml infrastructure", "inference latency",
        "model monitoring", "production ml", "shipped to real users",
        "served in production", "scaled to millions", "deployed to real users",
        "ml system in production", "production inference",
    ],
    "distributed_systems": [
        "distributed system", "kubernetes", "kafka", "spark", "microservice",
        "load balanc", "sharding", "horizontal scal", "high availability",
    ],
}

# Wrong-domain / disqualifying title fragments (per JD: "CV, speech, robotics
# without NLP/IR" is explicitly NOT wanted; pure non-technical titles are an
# obvious mismatch for an AI engineering role).
OFF_TARGET_TITLE_TERMS = [
    "hr ", "human resources", "sales", "accountant", "marketing manager",
    "graphic designer", "content writer", "customer support", "civil engineer",
    "mechanical engineer", "operations manager", "business analyst",
    "project manager", "recruiter", "talent acquisition", "qa engineer",
    "quality analyst", "electrical engineer", "interior design",
]

# Titles that directly match the role family (used for title_fit scoring).
ON_TARGET_TITLE_TERMS = [
    "ai engineer", "ml engineer", "machine learning engineer",
    "applied scientist", "data scientist", "nlp engineer",
    "search engineer", "retrieval engineer", "ranking engineer",
    "recommendation", "research engineer", "ai/ml engineer",
]

# Consulting/services companies the JD explicitly flags as a weak signal
# UNLESS the candidate also has prior product-company experience.
CONSULTING_COMPANIES = [
    "tcs", "tata consultancy", "infosys", "wipro", "accenture",
    "cognizant", "capgemini", "hcl", "tech mahindra", "mindtree",
    "ltimindtree", "mphasis", "persistent systems",
]

# CV/Speech/Robotics-only domain terms (penalized if NOT paired with NLP/IR).
NON_NLP_DOMAINS = [
    "computer vision", "speech recognition", "robotics", "image classification",
    "object detection", "autonomous", "lidar", "slam",
]
NLP_IR_RESCUE_TERMS = [
    "nlp", "natural language", "retrieval", "search", "ranking", "embeddings",
    "information retrieval", "text mining", "language model",
]

# JD target geography (Tier-1 Indian cities + open relocation).
TARGET_LOCATIONS = [
    "pune", "noida", "delhi ncr", "delhi", "mumbai", "hyderabad",
    "bangalore", "bengaluru", "gurugram", "gurgaon",
]

# Pure-research lab terms (JD explicit hard disqualifier when NOT paired with
# any production deployment evidence).
PURE_RESEARCH_TERMS = [
    "research scientist", "research fellow", "postdoctoral", "phd researcher",
    "academic lab", "research institute", "research only",
]

# Framework-tourist / shallow LangChain-OpenAI-chatbot-only pattern.
SHALLOW_LLM_WRAPPER_TERMS = [
    "langchain tutorial", "built a chatbot", "openai api wrapper",
    "called openai", "used chatgpt api", "simple rag demo",
]

JD_TEXT_SUMMARY = (
    "Senior AI Engineer, Redrob AI (Series A). 5-9 yrs band (flexible). "
    "Needs production embeddings/retrieval + vector DB or hybrid search "
    "operational experience, strong Python, and rigorous ranking evaluation "
    "(NDCG/MRR/MAP/AB-testing) experience. Wants shipper-researcher hybrid, "
    "not pure research-only, not recent-LangChain-only, not architecture-only "
    "(must still write code). Explicitly rejects: title-chasers, framework "
    "tourists, consulting-only careers, CV/speech/robotics-only without NLP/IR, "
    "closed-source-only 5+ yr careers. Prefers Pune/Noida or NCR/Mumbai/"
    "Hyderabad/Bangalore, short notice period, currently reachable on platform."
)
