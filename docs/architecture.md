# Architecture

## Why this design

The JD is unusually explicit about what it does *not* want: keyword
stuffers, title-chasers, framework tourists, pure-research candidates,
consulting-only careers, CV/speech/robotics specialists without NLP/IR
overlap, and honeypot profiles with internally-contradictory data. A
single embedding-similarity score or a flat keyword-match score would be
fooled by most of these on its own. So the system is built in layers,
each targeting a specific failure mode:

```
candidates.jsonl (100K rows, streamed)
        │
        ▼
   parser.py        — flattens each candidate into separate text buckets
        │              per source (career text vs skills list vs headline),
        │              because WHERE a claim appears matters as much as
        │              WHETHER it appears.
        ▼
  evidence.py        — for each JD concept family (embeddings, vector
        │              search, hybrid retrieval, ranking, eval frameworks,
        │              LLM systems, production ML, distributed systems),
        │              finds matches per text bucket and trust-weights
        │              them: career-text hits >> skills-list hits.
        ▼
 anomalies.py         — two-tier check:
        │                hard honeypots (logically impossible profiles —
        │                dates that contradict, durations that don't add
        │                up, "expert" skills with 0 months used) → these
        │                get force-capped near zero.
        │                soft anomalies (keyword stuffing, off-target
        │                title, pure research, consulting-only, CV/speech
        │                without NLP, long inactivity, job-hopping) →
        │                these get additive penalties + a score ceiling.
        ▼
 features.py          — converts evidence + anomalies + raw signals into
        │                ~25 normalized [0,1] feature values across three
        │                groups: technical_fit, hireability_fit,
        │                trust_consistency_fit.
        ▼
 semantic.py           — a small, fully local TF-IDF cosine-similarity
        │                layer against a hand-written JD reference text,
        │                contributing only 10% of technical_fit. This
        │                exists specifically to catch "Tier 5" candidates
        │                who describe relevant work in plain language
        │                without using any of our concept-family surface
        │                forms verbatim.
        ▼
  scoring.py            — weighted combination (0.72 technical / 0.18
        │                 hireability / 0.10 trust), anomaly penalties
        │                 subtracted, then hard caps applied.
        ▼
   caps.py               — final ceiling: hard honeypots → ≤0.20;
        │                  specific soft-anomaly tags → tag-specific
        │                  ceilings (e.g. severe keyword stuffing → ≤0.42)
        │                  so no combination of other strong signals can
        │                  let a red-flagged profile reach the top.
        ▼
 reasoning.py            — deterministic, template-free assembly of
        │                  reasoning text built ONLY from fields actually
        │                  read off the candidate object — no free-text
        │                  generation, so no hallucination risk.
        ▼
   rank.py (CLI)          — sorts, writes submission.csv, runs an internal
                            validator pass, prints a runtime/quality
                            summary.
```

## Key design decisions

**Source-aware evidence, not flat keyword matching.** A skill listed in
the `skills` array is much weaker evidence than the same term appearing in
a `career_history[].description`. This single design choice is what
prevents a "Marketing Manager" with `RAG`, `Pinecone`, `FAISS` listed as
skills from outranking a real AI engineer — the skills-list match alone
caps out around 0.25 trust weight per `evidence.py`'s `SOURCE_WEIGHTS`.

**Hard caps, not just additive penalties.** An additive penalty can be
"diluted" by an unusually high score on other dimensions. A genuinely
strong technical profile that also happens to be a hard honeypot (because,
say, a duration field is corrupted) should never reach the top purely on
the strength of its other components — so `caps.py` applies a hard ceiling
on top of the additive penalty, independent of how high `raw_score` is.

**TF-IDF, not hosted embeddings.** The runtime constraint (CPU-only, no
network, ≤5 min on 100K rows) rules out calling an embeddings API and
makes loading a large local sentence-transformer model risky on time/RAM
budget. A `TfidfVectorizer` fit on the candidate corpus itself, compared
via cosine similarity to a single hand-written JD reference paragraph,
gives a meaningful "did this person describe similar work in different
words" signal in a few seconds of CPU time with no external dependency
risk. It is deliberately capped at 10% of `technical_fit` so it nudges,
rather than dominates, the ranking — we don't fully trust a bag-of-words
similarity score to be the primary signal on its own.

**Deterministic reasoning, not LLM-generated reasoning.** Stage 4's
manual review explicitly checks for hallucination. Rather than prompting
an LLM to write reasoning text (which risks fabricating a skill or
project the candidate doesn't actually have), `reasoning.py` only ever
inserts facts read directly off the `Candidate`/`ScoredCandidate` objects.
This trades some prose fluency for a hard guarantee against fabrication.

## What we deliberately did NOT do

- **No GPU / hosted embedding model.** Ruled out by the compute
  constraint and to keep the pipeline reproducible without API keys.
- **No LLM-as-judge reranking.** Same reason, plus determinism: the
  organizer needs to reproduce the exact ranking inside their sandbox, and
  an LLM call introduces non-determinism and an external dependency.
- **No training a supervised ranking model.** There's no labeled training
  set provided (the ground truth is hidden), so a hand-tuned, fully
  explainable rule+TF-IDF hybrid is both more defensible in the Stage 5
  interview and more robust to the deliberately adversarial honeypot rows
  than a model fit to noise.
