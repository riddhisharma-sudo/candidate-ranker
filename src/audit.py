"""
audit.py — Post-ranking sanity checks: honeypot rate in top-100, score
monotonicity, and basic distribution sanity. Used by rank.py at the end of
a run and by eval/diagnose_honeypots.py for deeper inspection.
"""


def honeypot_rate_in_top_n(scored_list, n=100):
    top = scored_list[:n]
    if not top:
        return 0.0
    flagged = sum(1 for s in top if s.hard_honeypot_reasons)
    return flagged / len(top)


def score_is_non_increasing(scored_list):
    for i in range(len(scored_list) - 1):
        if scored_list[i].final_score < scored_list[i + 1].final_score:
            return False, i
    return True, None


def summarize_run(scored_list, top_n=100):
    top = scored_list[:top_n]
    hp_rate = honeypot_rate_in_top_n(scored_list, top_n)
    monotonic, fail_idx = score_is_non_increasing(top)
    soft_anomaly_count = sum(1 for s in top if s.soft_anomaly_tags)
    return {
        "top_n": top_n,
        "honeypot_rate_in_top_n": hp_rate,
        "honeypot_count_in_top_n": int(hp_rate * top_n),
        "score_monotonic": monotonic,
        "score_monotonic_fail_index": fail_idx,
        "soft_anomaly_count_in_top_n": soft_anomaly_count,
        "top_score": top[0].final_score if top else None,
        "bottom_score": top[-1].final_score if top else None,
    }
