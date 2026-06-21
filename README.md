# Senior AI Engineer Candidate Ranker — Redrob AI Challenge

Ranks ~100,000 candidate profiles against the Senior AI Engineer job
description the way a careful recruiter would: by checking whether claims
are backed by real career evidence, not just whether keywords appear
anywhere in the profile.

## What this is

A deterministic, fully local, CPU-only ranking pipeline:

1. **Source-aware evidence extraction** — a skill mentioned in a career
   description is trusted far more than the same skill merely listed in
   the skills array (see `docs/architecture.md`).
2. **Honeypot / anomaly detection** — flags logically impossible profiles
   (contradictory dates, "expert" skills with 0 months used) and
   suspicious-but-plausible patterns (keyword stuffing, off-target titles,
   pure research with no production evidence, consulting-only careers).
3. **A small local TF-IDF semantic layer** to catch candidates who
   describe relevant work in plain language without using any of our
   hand-coded technical terms verbatim.
4. **A weighted, fully auditable scoring formula** combining technical
   fit, hireability, and trust/consistency (full formula in
   `docs/scoring_formula.md`).
5. **Deterministic, hallucination-free reasoning text** — every fact in
   the reasoning column is read directly off the candidate's own record,
   never generated freely.

No GPU, no network calls, no hosted LLM/embedding API at scoring time.
Full 100K run: **~99 seconds, ~3.4 GB peak RAM** (budget: 5 min, 16 GB —
see `docs/runtime_benchmark.md`).

## Repository structure

```
src/            Core ranking pipeline (parser, evidence, anomalies,
                features, semantic, caps, scoring, reasoning, validators,
                rank.py CLI entrypoint)
eval/           Evaluation & diagnostic scripts (honeypot audit, gold-set
                NDCG/MAP estimate, reasoning quality check, run comparison)
tests/          pytest suite (31 tests) covering parsing, evidence
                extraction, anomaly detection, scoring properties, and
                submission validation
app/            Streamlit sandbox demo (small-sample reproducibility check)
docs/           Architecture notes, scoring formula writeup, runtime
                benchmark
data/           candidates.jsonl goes here (not committed — see below)
outputs/        Generated submission CSVs and debug artifacts (gitignored)
```

## Setup

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Place the organizer-provided `candidates.jsonl` at `data/candidates.jsonl`
(not committed to this repo — see `.gitignore`).

## Reproduce the submission CSV — single command

```bash
python src/rank.py --candidates data/candidates.jsonl --out submission.csv
```

This is the exact command used to produce the submitted ranking. It:

- streams and parses all 100,000 candidates,
- fits the local TF-IDF semantic layer on the candidate corpus,
- scores every candidate (technical / hireability / trust fit, anomaly
  detection, hard caps),
- sorts deterministically (score desc, then `candidate_id` asc as
  tie-break),
- writes the top 100 to `submission.csv` in the exact required format
  (`candidate_id,rank,score,reasoning`),
- runs an internal format validator and exits non-zero if anything is off.

### Useful flags

```bash
# Faster run, skips the TF-IDF semantic layer
python src/rank.py --candidates data/candidates.jsonl --out submission.csv --fast

# Print timing + honeypot/anomaly summary to stderr
python src/rank.py --candidates data/candidates.jsonl --out submission.csv --profile-runtime

# Also write full debug artifacts (top-100 with every feature breakdown)
python src/rank.py --candidates data/candidates.jsonl --out submission.csv \
    --debug-json outputs/debug.json --debug-csv outputs/debug.csv
```

## Running the tests

```bash
PYTHONPATH=src pytest tests/ -v
```

31 tests covering: defensive parsing of missing/malformed fields,
source-aware evidence extraction, hard-honeypot detection on synthetic
contradictory profiles, the core anti-keyword-stuffing property (a
career-backed candidate must outrank a skills-list-only candidate with
identical buzzwords), hireability down-weighting, and submission CSV
format validation.

## Evaluation / diagnostic scripts

```bash
# Honeypot detector sanity check across the full pool
python eval/diagnose_honeypots.py --candidates data/candidates.jsonl

# Pretty-print the top-K of a debug CSV for manual review
python eval/inspect_top.py --debug outputs/debug.csv --k 25

# Self-check reasoning text for emptiness/templating before submitting
python eval/check_reasoning_quality.py --submission submission.csv

# Local NDCG/MAP/P@10 estimate against a small hand-labeled gold set
# (NOT the organizer's hidden ground truth — see eval/metrics.py docstring)
python eval/metrics.py --submission submission.csv --gold eval/gold.csv

# Compare two ranking runs (e.g. before/after a formula change)
python eval/compare_runs.py --old outputs/v1_debug.csv --new outputs/v2_debug.csv
```

## Sandbox demo (small-sample reproducibility)

`app/streamlit_app.py` runs the same `src/` pipeline on a small bundled
sample (or an uploaded file, capped at 100 candidates) end-to-end in the
browser, producing a downloadable ranked CSV — per the submission spec's
sandbox requirement.

Run locally:

```bash
streamlit run app/streamlit_app.py
```

Deployed sandbox link: **[add your Streamlit Cloud / HF Spaces URL here
after deploying]**

## Honoring the honeypot warning

We did not special-case any specific honeypot candidate IDs. The detector
in `src/anomalies.py` works purely off internal logical consistency
(date/duration contradictions, implausible skill-proficiency combinations)
and generalizes to honeypots not seen during development — in our own
diagnostic run, **0 of the ~80 dataset honeypots appeared in our top
100**, well under the 10% disqualification threshold (see
`docs/runtime_benchmark.md` and `eval/diagnose_honeypots.py`).

## A note on AI assistance

This solution was built with AI pair-programming assistance (Claude). The
architecture decisions, scoring weights, and trade-offs documented in
`docs/architecture.md` reflect actual engineering judgment calls made and
owned by the author, who can walk through and defend every part of this
system.
