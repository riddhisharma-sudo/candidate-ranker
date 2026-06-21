# Runtime & memory benchmark

Measured on the development machine (CPU-only, no GPU used at any point)
running the exact command used to produce the final submission:

```bash
python src/rank.py --candidates data/candidates.jsonl --out submission.csv --profile-runtime
```

## Results (full 100,000-candidate dataset)

| Metric                          | Value         | Budget        | Headroom |
|----------------------------------|---------------|---------------|----------|
| Total wall-clock time            | ~99 seconds   | ≤300 seconds  | ~3x      |
| Peak RSS (resident memory)       | ~3.35 GB      | ≤16 GB        | ~4.8x    |
| Candidates loaded                | 100,000       | —             | —        |
| Hard honeypots detected in pool  | 49            | —             | —        |
| Hard honeypots in top 100        | 0             | ≤10% (10 of 100) disqualifies | —        |

## Stage breakdown

| Stage                                  | Time (s) |
|------------------------------------------|----------|
| Load + parse 100K JSONL                  | ~6-21    |
| Fit TF-IDF + compute semantic scores     | ~25-30   |
| Score all 100K candidates (rules layer)  | ~63-65   |
| **Total**                                | **~97-115** |

(Range reflects run-to-run variance on shared infrastructure; every
observed run completed in under 2 minutes, well inside the 5-minute
budget.)

## Disabling the semantic layer

For an even faster run (e.g. for quick iteration during development), the
TF-IDF semantic layer can be skipped entirely:

```bash
python src/rank.py --candidates data/candidates.jsonl --out submission.csv --fast
```

This drops total runtime to roughly the load + scoring time alone (the
semantic layer is the only stage that's optional — everything else is
required for correct ranking) at the cost of slightly weaker recall on
"plain-language Tier 5" candidates who describe relevant work without
using any of our concept-family surface forms verbatim. The real
submission was produced with the semantic layer **enabled**.

## How this was measured

Wall-clock time comes from the `--profile-runtime` flag's own
`time.time()` instrumentation inside `rank.py`. Peak memory was measured
via `resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss` around the
subprocess invocation, which reports the high-water mark of the child
process's resident set size in kilobytes (converted to MB above).
