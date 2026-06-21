"""
parser.py — Loads candidates.jsonl (or .json) and produces a stable,
flattened view of each candidate that downstream modules consume.

Design choices:
- Streaming line-by-line read for the 100K JSONL (keeps memory bounded).
- Defensive .get() access everywhere — organizer has warned the schema
  could have edge cases, and a single malformed row should not crash a
  100K-candidate run.
- Produces *separate* text buckets per source (career text vs skills text
  vs headline text) rather than one merged blob, because evidence.py needs
  to weight each source differently (career-backed claims > skills-list
  claims).
"""

import json
from datetime import date, datetime


def _safe_get(d, *keys, default=None):
    cur = d
    for k in keys:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(k, default)
    return cur


def _parse_date(s):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


class Candidate:
    """Flattened, defensively-parsed view of one candidate record."""

    __slots__ = (
        "raw", "candidate_id", "name", "headline", "summary", "location",
        "country", "years_of_experience", "current_title", "current_company",
        "current_company_size", "current_industry",
        "career_history", "education", "skills", "certifications", "languages",
        "signals",
        # derived text buckets
        "current_role_description_text", "career_description_text",
        "past_title_text", "current_title_text", "summary_headline_text",
        "company_industry_text", "skills_text", "education_text",
    )

    def __init__(self, raw):
        self.raw = raw
        self.candidate_id = raw.get("candidate_id", "")

        profile = raw.get("profile", {}) or {}
        self.name = profile.get("anonymized_name", "")
        self.headline = profile.get("headline", "") or ""
        self.summary = profile.get("summary", "") or ""
        self.location = profile.get("location", "") or ""
        self.country = profile.get("country", "") or ""
        self.years_of_experience = profile.get("years_of_experience", 0) or 0
        self.current_title = profile.get("current_title", "") or ""
        self.current_company = profile.get("current_company", "") or ""
        self.current_company_size = profile.get("current_company_size", "") or ""
        self.current_industry = profile.get("current_industry", "") or ""

        self.career_history = raw.get("career_history", []) or []
        self.education = raw.get("education", []) or []
        self.skills = raw.get("skills", []) or []
        self.certifications = raw.get("certifications", []) or []
        self.languages = raw.get("languages", []) or []
        self.signals = raw.get("redrob_signals", {}) or {}

        self._build_text_buckets()

    def _build_text_buckets(self):
        current_descs = []
        past_descs = []
        past_titles = []

        for job in self.career_history:
            desc = (job.get("description") or "").strip()
            title = (job.get("title") or "").strip()
            if job.get("is_current"):
                if desc:
                    current_descs.append(desc)
            else:
                if desc:
                    past_descs.append(desc)
                if title:
                    past_titles.append(title)

        self.current_role_description_text = " ".join(current_descs)
        self.career_description_text = " ".join(current_descs + past_descs)
        self.past_title_text = " ".join(past_titles)
        self.current_title_text = self.current_title

        self.summary_headline_text = f"{self.headline} {self.summary}".strip()
        self.company_industry_text = (
            f"{self.current_industry} "
            + " ".join(j.get("industry", "") or "" for j in self.career_history)
        ).strip()

        skill_bits = []
        for s in self.skills:
            name = s.get("name", "")
            prof = s.get("proficiency", "")
            skill_bits.append(f"{name} ({prof})")
        self.skills_text = ", ".join(skill_bits)

        edu_bits = []
        for e in self.education:
            edu_bits.append(
                f"{e.get('degree', '')} {e.get('field_of_study', '')} "
                f"{e.get('institution', '')}"
            )
        self.education_text = " ".join(edu_bits)

    # ---- convenience accessors -------------------------------------------------

    def skill_names_lower(self):
        return [s.get("name", "").lower() for s in self.skills if s.get("name")]

    def skill_map(self):
        """name (lower) -> skill dict, last one wins on dup."""
        out = {}
        for s in self.skills:
            n = s.get("name")
            if n:
                out[n.lower()] = s
        return out

    def total_career_span_years(self):
        """Span from earliest start_date to latest end_date/today, in years."""
        starts, ends = [], []
        for job in self.career_history:
            sd = _parse_date(job.get("start_date"))
            ed = _parse_date(job.get("end_date")) if job.get("end_date") else date.today()
            if sd:
                starts.append(sd)
            if ed:
                ends.append(ed)
        if not starts or not ends:
            return None
        return (max(ends) - min(starts)).days / 365.25

    def all_text_blob(self):
        """Single combined blob (used only for the semantic/TF-IDF layer)."""
        return " ".join([
            self.headline, self.summary, self.current_title,
            self.career_description_text, self.skills_text, self.education_text,
        ])


def iter_candidates(path):
    """Stream candidates from a .jsonl file (one JSON object per line)."""
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError:
                continue
            yield Candidate(raw)


def load_candidates_json(path):
    """Load a .json array file (used for the small sample_candidates.json)."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [Candidate(raw) for raw in data]


def load_any(path):
    """Dispatch on extension: .jsonl -> streaming generator (list-ified),
    .json -> array load. Returns a list either way (caller controls memory
    by not calling this on the full 100K file if streaming matters)."""
    if str(path).endswith(".jsonl") or str(path).endswith(".jsonl.gz"):
        if str(path).endswith(".gz"):
            import gzip
            with gzip.open(path, "rt", encoding="utf-8") as f:
                out = []
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        out.append(Candidate(json.loads(line)))
                    except json.JSONDecodeError:
                        continue
                return out
        return list(iter_candidates(path))
    return load_candidates_json(path)
