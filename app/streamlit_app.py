"""
streamlit_app.py — Sandbox demo for the Redrob AI candidate ranking system.

Purpose (per submission spec section 10.5): accept a small candidate sample
(<=100 candidates), run the ranking pipeline end-to-end, and produce a
ranked CSV, completing within the compute budget on CPU. This does NOT
need to handle the full 100K pool — it's a reproducibility sanity check.

Run locally:
    streamlit run app/streamlit_app.py

Deploy: push this repo to GitHub, then point Streamlit Cloud at
app/streamlit_app.py with requirements.txt at the repo root.
"""

import csv
import io
import json
import os
import sys
import time

import streamlit as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from parser import Candidate
from scoring import score_candidate
from reasoning import build_reasoning
from validators import CANDIDATE_ID_PATTERN

MAX_SANDBOX_CANDIDATES = 100

st.set_page_config(page_title="Redrob AI Candidate Ranker — Sandbox", layout="wide")

st.title("Redrob AI Candidate Ranker — Sandbox")
st.caption(
    "Small-sample reproducibility demo. Upload up to 100 candidates "
    "(JSON array or JSONL) or use the bundled sample, and the pipeline "
    "below runs end-to-end: parsing → evidence extraction → honeypot "
    "detection → scoring → reasoning → ranked CSV."
)

with st.expander("How this maps to the full submission", expanded=False):
    st.markdown(
        "- This sandbox runs the **same `src/` code** as the full 100K "
        "pipeline (`src/rank.py`), just on a small uploaded sample.\n"
        "- The TF-IDF semantic layer is skipped here by default since it "
        "needs a reasonably large corpus to fit meaningful IDF weights; "
        "toggle it on if your sample is large enough.\n"
        "- The full 100K run (with semantic layer) takes ~2 minutes on a "
        "16GB CPU-only machine — see `docs/runtime_benchmark.md`.\n"
    )

source = st.radio(
    "Candidate source",
    ["Use bundled sample (50 candidates)", "Upload my own file"],
    horizontal=True,
)

raw_candidates = None

if source == "Use bundled sample (50 candidates)":
    sample_path = os.path.join(os.path.dirname(__file__), "sample_candidates.json")
    with open(sample_path, "r", encoding="utf-8") as f:
        raw_candidates = json.load(f)
    st.success(f"Loaded {len(raw_candidates)} bundled sample candidates.")
else:
    uploaded = st.file_uploader("Upload a JSON array or JSONL file", type=["json", "jsonl"])
    if uploaded is not None:
        content = uploaded.read().decode("utf-8")
        try:
            if uploaded.name.endswith(".jsonl"):
                raw_candidates = [json.loads(line) for line in content.splitlines() if line.strip()]
            else:
                raw_candidates = json.loads(content)
                if isinstance(raw_candidates, dict):
                    raw_candidates = [raw_candidates]
        except json.JSONDecodeError as e:
            st.error(f"Could not parse file: {e}")

use_semantic = st.checkbox(
    "Enable TF-IDF semantic layer (works best with 20+ candidates)",
    value=False,
)

if raw_candidates:
    if len(raw_candidates) > MAX_SANDBOX_CANDIDATES:
        st.warning(
            f"File has {len(raw_candidates)} candidates; sandbox is capped "
            f"at {MAX_SANDBOX_CANDIDATES} per the submission spec. Using "
            f"the first {MAX_SANDBOX_CANDIDATES}."
        )
        raw_candidates = raw_candidates[:MAX_SANDBOX_CANDIDATES]

    run = st.button("Run ranking pipeline", type="primary")

    if run:
        t0 = time.time()
        candidates = [Candidate(r) for r in raw_candidates]

        semantic_scores = [0.0] * len(candidates)
        if use_semantic and len(candidates) >= 5:
            from semantic import build_corpus_and_vectorizer, compute_semantic_scores
            vectorizer, jd_vector, matrix = build_corpus_and_vectorizer(candidates)
            semantic_scores = compute_semantic_scores(vectorizer, jd_vector, matrix)

        scored = [
            score_candidate(c, semantic_score=semantic_scores[i])
            for i, c in enumerate(candidates)
        ]
        scored.sort(key=lambda s: (-s.final_score, s.candidate.candidate_id))
        elapsed = time.time() - t0

        st.success(f"Ranked {len(scored)} candidates in {elapsed:.2f}s.")

        rows = []
        for rank, s in enumerate(scored, start=1):
            c = s.candidate
            reasoning = build_reasoning(s, rank)
            rows.append({
                "rank": rank,
                "candidate_id": c.candidate_id,
                "score": round(s.final_score, 4),
                "title": c.current_title,
                "company": c.current_company,
                "years_exp": c.years_of_experience,
                "honeypot": "YES" if s.hard_honeypot_reasons else "",
                "anomalies": ", ".join(s.soft_anomaly_tags),
                "reasoning": reasoning,
            })

        st.dataframe(
            rows,
            use_container_width=True,
            column_config={
                "score": st.column_config.NumberColumn(format="%.4f"),
                "reasoning": st.column_config.TextColumn(width="large"),
            },
            hide_index=True,
        )

        # Build downloadable CSV in the exact submission format.
        csv_buf = io.StringIO()
        writer = csv.writer(csv_buf)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for r in rows:
            writer.writerow([r["candidate_id"], r["rank"], f"{r['score']:.4f}", r["reasoning"]])

        st.download_button(
            "Download ranked CSV",
            data=csv_buf.getvalue(),
            file_name="sandbox_ranking.csv",
            mime="text/csv",
        )

        honeypot_count = sum(1 for s in scored if s.hard_honeypot_reasons)
        col1, col2, col3 = st.columns(3)
        col1.metric("Candidates ranked", len(scored))
        col2.metric("Hard honeypots flagged", honeypot_count)
        col3.metric("Runtime", f"{elapsed:.2f}s")
else:
    st.info("Select the bundled sample or upload a file to begin.")
