"""
fixtures.py — Minimal synthetic candidate dicts used across the test
suite. Kept deliberately small and self-contained (no dependency on the
organizer's real 100K dataset) so tests run fast and don't require the
data file to be present.
"""

import copy

BASE_SIGNALS = {
    "profile_completeness_score": 80,
    "signup_date": "2023-01-01",
    "last_active_date": "2026-06-10",
    "open_to_work_flag": True,
    "profile_views_received_30d": 20,
    "applications_submitted_30d": 2,
    "recruiter_response_rate": 0.7,
    "avg_response_time_hours": 10,
    "skill_assessment_scores": {"Python": 85},
    "connection_count": 100,
    "endorsements_received": 50,
    "notice_period_days": 30,
    "expected_salary_range_inr_lpa": {"min": 30, "max": 40},
    "preferred_work_mode": "hybrid",
    "willing_to_relocate": True,
    "github_activity_score": 60,
    "search_appearance_30d": 10,
    "saved_by_recruiters_30d": 2,
    "interview_completion_rate": 0.9,
    "offer_acceptance_rate": 0.8,
    "verified_email": True,
    "verified_phone": True,
    "linkedin_connected": True,
}


def strong_fit_candidate():
    """A genuinely strong fit: AI Engineer, production retrieval/ranking
    evidence in career text, Pune-based, reachable."""
    return {
        "candidate_id": "CAND_0000001",
        "profile": {
            "anonymized_name": "Test Strong",
            "headline": "Senior AI Engineer | Retrieval & Ranking",
            "summary": "Built production hybrid search and ranking systems.",
            "location": "Pune",
            "country": "India",
            "years_of_experience": 7,
            "current_title": "Senior AI Engineer",
            "current_company": "RealProductCo",
            "current_company_size": "201-500",
            "current_industry": "Software",
        },
        "career_history": [
            {
                "company": "RealProductCo",
                "title": "Senior AI Engineer",
                "start_date": "2022-01-01",
                "end_date": None,
                "duration_months": 53,
                "is_current": True,
                "industry": "Software",
                "company_size": "201-500",
                "description": (
                    "Built a hybrid search system combining BM25 and dense "
                    "retrieval with FAISS, deployed to production serving "
                    "real users. Designed the evaluation framework using "
                    "NDCG and MRR for offline-to-online correlation, and "
                    "ran A/B tests to validate ranking improvements. Used "
                    "embeddings from sentence-transformers and a "
                    "cross-encoder reranking stage."
                ),
            },
        ],
        "education": [
            {
                "institution": "IIT Bombay",
                "degree": "B.Tech",
                "field_of_study": "Computer Science",
                "start_year": 2014,
                "end_year": 2018,
                "grade": "8.5 CGPA",
                "tier": "tier_1",
            }
        ],
        "skills": [
            {"name": "FAISS", "proficiency": "expert", "endorsements": 30, "duration_months": 36},
            {"name": "BM25", "proficiency": "advanced", "endorsements": 20, "duration_months": 30},
            {"name": "Python", "proficiency": "expert", "endorsements": 40, "duration_months": 60},
        ],
        "redrob_signals": BASE_SIGNALS,
    }


def keyword_stuffer_candidate():
    """A skills-list keyword stuffer with an off-target title and no
    career-text evidence — the JD's explicit central trap."""
    return {
        "candidate_id": "CAND_0000002",
        "profile": {
            "anonymized_name": "Test Stuffer",
            "headline": "Marketing Manager",
            "summary": "Marketing professional with a passion for branding.",
            "location": "Mumbai",
            "country": "India",
            "years_of_experience": 6,
            "current_title": "Marketing Manager",
            "current_company": "BrandCo",
            "current_company_size": "51-200",
            "current_industry": "FMCG",
        },
        "career_history": [
            {
                "company": "BrandCo",
                "title": "Marketing Manager",
                "start_date": "2020-01-01",
                "end_date": None,
                "duration_months": 77,
                "is_current": True,
                "industry": "FMCG",
                "company_size": "51-200",
                "description": (
                    "Led brand campaigns, managed social media presence, "
                    "and coordinated with agencies on creative direction."
                ),
            },
        ],
        "education": [],
        "skills": [
            {"name": "RAG", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
            {"name": "Pinecone", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
            {"name": "FAISS", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
            {"name": "LLM Fine-tuning", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
            {"name": "NDCG", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
        ],
        "redrob_signals": BASE_SIGNALS,
    }


def hard_honeypot_candidate():
    """Logically impossible profile: current job's end_date is set AND
    duration_months wildly contradicts the start_date."""
    c = copy.deepcopy(strong_fit_candidate())
    c["candidate_id"] = "CAND_0000003"
    c["career_history"][0]["end_date"] = "2021-01-01"  # current job has an end_date
    c["career_history"][0]["start_date"] = "2022-01-01"  # ends before it starts
    return c


def honeypot_expert_zero_duration_candidate():
    """Multiple 'expert' skills with 0 months used and no endorsements —
    the JD's own example honeypot pattern."""
    c = copy.deepcopy(strong_fit_candidate())
    c["candidate_id"] = "CAND_0000004"
    c["skills"] = [
        {"name": "RAG", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
        {"name": "Pinecone", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
        {"name": "Qdrant", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
        {"name": "FAISS", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
    ]
    return c


def plain_language_tier5_candidate():
    """No buzzwords like 'RAG' or 'Pinecone', but career history clearly
    describes building a recommendation system at a product company."""
    return {
        "candidate_id": "CAND_0000005",
        "profile": {
            "anonymized_name": "Test PlainLanguage",
            "headline": "Backend Engineer",
            "summary": "Backend engineer who built our personalization system.",
            "location": "Bangalore",
            "country": "India",
            "years_of_experience": 6,
            "current_title": "Backend Engineer",
            "current_company": "ShopCo",
            "current_company_size": "501-1000",
            "current_industry": "E-commerce",
        },
        "career_history": [
            {
                "company": "ShopCo",
                "title": "Backend Engineer",
                "start_date": "2020-01-01",
                "end_date": None,
                "duration_months": 77,
                "is_current": True,
                "industry": "E-commerce",
                "company_size": "501-1000",
                "description": (
                    "Built the system that decides what products to show "
                    "each shopper on the homepage, using collaborative "
                    "filtering and a learning-to-rank model trained on "
                    "click and purchase data. Owned the full pipeline from "
                    "candidate generation to final ranking, deployed to "
                    "serve all homepage traffic, and ran controlled "
                    "experiments to measure engagement lift."
                ),
            },
        ],
        "education": [],
        "skills": [
            {"name": "Python", "proficiency": "advanced", "endorsements": 20, "duration_months": 50},
            {"name": "SQL", "proficiency": "advanced", "endorsements": 15, "duration_months": 50},
        ],
        "redrob_signals": BASE_SIGNALS,
    }


def unreachable_candidate():
    """Strong technical fit but very low availability/hireability signals."""
    c = copy.deepcopy(strong_fit_candidate())
    c["candidate_id"] = "CAND_0000006"
    c["redrob_signals"] = dict(BASE_SIGNALS)
    c["redrob_signals"]["last_active_date"] = "2025-01-01"  # long inactive
    c["redrob_signals"]["recruiter_response_rate"] = 0.05
    c["redrob_signals"]["notice_period_days"] = 150
    return c
