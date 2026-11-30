"""ML-07 hand rule, shared with ML-08 so the baseline stays frozen. One reason code; no trend or last/prev-30 fields."""
import numpy as np
import pandas as pd

# CTR (percent units) medians of visible pages per position band, computed without labels.
BANDS = [0, 3, 10, 20, 50]
CTR_PEER_MEDIAN = [0.20, 0.24, 0.17, 0.09]


def score_pages(df):
    peer = pd.cut(df.avg_position, BANDS, labels=False)  # NaN for unmeasured (0) or beyond 50
    threshold = peer.map(dict(enumerate(CTR_PEER_MEDIAN)))
    fired = (df.impressions_90d >= 500) & (df.ctr < threshold)
    score = np.where(fired, (1 - df.ctr / threshold) * np.log1p(df.impressions_90d), 0.0)
    return pd.DataFrame({
        "score": score,
        "reason_code": np.where(fired, "ctr_below_position_peers", "rule_not_fired"),
        "action": np.where(fired, "review_title_and_snippet", "monitor"),
    }, index=df.index)


def precision_at_k(score, label, k):
    order = np.argsort(-np.asarray(score), kind="stable")[:k]
    return float(np.asarray(label)[order].mean())
