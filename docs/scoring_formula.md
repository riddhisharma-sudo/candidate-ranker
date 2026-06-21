# Scoring formula

All component features are normalized to `[0, 1]`. See `src/features.py`
for the exact implementation of every `*_fit` function referenced below.

## 1. Technical fit (72% of raw score)

```
technical_fit =
      0.24 * career_evidence_fit        # embeddings/vector/hybrid/ranking concept scores
    + 0.20 * retrieval_ranking_fit       # hybrid retrieval + ranking systems + eval frameworks
    + 0.16 * role_title_fit              # current title matches the role family
    + 0.14 * production_system_fit       # evidence of shipping to production, not just research
    + 0.10 * skill_quality_fit           # relevant skills weighted by duration + endorsements
    + 0.08 * experience_fit              # triangular preference centered on the 5-9y band
    + 0.05 * product_startup_fit         # product company vs pure-services; size fit
    + 0.03 * coding_recency_fit          # penalizes pure-management titles with no IC signal

technical_fit_with_semantic = 0.90 * technical_fit + 0.10 * semantic_score
```

## 2. Hireability fit (18% of raw score)

```
hireability_fit =
      0.20 * recent_activity_fit         # platform activity recency
    + 0.18 * recruiter_response_fit      # recruiter_response_rate signal
    + 0.14 * avg_response_time_fit       # avg_response_time_hours signal
    + 0.12 * notice_period_fit           # shorter notice periods favored
    + 0.12 * location_fit                # Pune/Noida highest, other JD cities next
    + 0.08 * work_mode_fit               # hybrid/flexible preferred
    + 0.06 * relocation_fit              # willing_to_relocate if not already in a target city
    + 0.05 * interview_followthrough_fit
    + 0.03 * offer_acceptance_fit
    + 0.02 * contact_verified_fit
```

## 3. Trust / consistency fit (10% of raw score)

```
trust_consistency_fit =
      0.22 * profile_completeness_fit
    + 0.20 * skill_duration_consistency_fit   # softer cousin of the hard honeypot check
    + 0.16 * assessment_quality_fit
    + 0.14 * github_signal_fit
    + 0.12 * career_stability_fit
    + 0.08 * education_relevance_fit
    + 0.08 * data_consistency_fit             # 0 if hard honeypot, else 1
```

## 4. Combination, penalties, caps

```
raw_score = 0.72 * technical_fit_with_semantic
          + 0.18 * hireability_fit
          + 0.10 * trust_consistency_fit

penalized_score = raw_score - sum(soft_anomaly_penalty_weights)

final_score = clamp(min(penalized_score, applicable_score_cap), 0, 1)
```

Where `applicable_score_cap` comes from `src/caps.py`:

| Condition                              | Max score |
|-----------------------------------------|-----------|
| Hard honeypot (any)                      | 0.20      |
| Off-target title, no career evidence     | 0.35      |
| Severe keyword stuffing                  | 0.42      |
| CV/speech/robotics-only, no NLP overlap  | 0.48      |
| Outside India, not willing to relocate   | 0.58      |
| <3 years of experience                   | 0.58      |
| Pure research, no production evidence    | 0.65      |
| Inactive 180+ days                       | 0.70      |
| Long notice period (>120 days)           | 0.82      |
| Low recruiter response rate (<20%)       | 0.82      |

## Why these specific weights

The JD spends the large majority of its text describing the *technical*
bar in detail (specific tools, specific evaluation methodology, explicit
anti-patterns) and a smaller but real amount of text on availability and
profile trust. The 0.72 / 0.18 / 0.10 split mirrors that emphasis while
still ensuring an unreachable or untrustworthy candidate cannot win purely
on technical strength — a candidate scoring near-perfect technical_fit but
with `recruiter_response_rate` near zero and 200+ day notice period will
still lose meaningfully versus an equally-strong, reachable candidate,
which is the explicit instruction in the JD's hireability section.

## Tie-breaking

When `final_score` ties exactly (rare, but possible after rounding),
`rank.py` sorts secondarily by `candidate_id` ascending, giving a fully
deterministic, reproducible ordering across runs.
