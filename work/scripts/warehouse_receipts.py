"""Public aggregates for the warehouse paper, from the private cache of the completed run. No IDs are written.

Everything computed here is POST-HOC description (made after the June result): the signal table, the
rule-ranked review cases and the figures. No model is refitted.
"""
import json
import __main__

import duckdb
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

import warehouse_extension as w

for name, obj in vars(w).items():
    if isinstance(obj, type) and obj.__module__ == w.__name__:
        setattr(__main__, name, obj)

metrics = json.loads((w.OUT / "warehouse_metrics.json").read_text(encoding="utf-8"))
frozen = joblib.load(w.CACHE / "frozen_models.joblib")
frame = w.frame_from_cache()
test_clients = set(frozen["test_clients"])
risk = frame[frame.preeligible & frame.decision_date.eq(w.TEST_DATE) & frame.client_hash_id.isin(test_clients)]
june = duckdb.connect().execute("SELECT client_hash_id,content_hash_id,observed_future,impressions_future FROM read_parquet(?)",
                                [str(w.CACHE / "june_outcomes.parquet")]).df()
risk = risk.drop(columns=["observed_future", "impressions_future", "label", "label_defined"]).merge(
    june, on=["client_hash_id", "content_hash_id"], how="left", validate="one_to_one")
rate = risk.impressions_future / risk.observed_future.replace(0, np.nan)
defined = risk.observed_future.ge(24) & np.isfinite(rate)
test = risk[defined]
y = ((rate[defined] / test.prior_rate) < .8).astype(int)
assert len(test) == metrics["eligibility"]["future_labels_defined"]

dev = frame[frame.label_defined & frame.decision_date.isin(pd.to_datetime(w.TRAIN_DATES)) & ~frame.client_hash_id.isin(test_clients)]
split_clients = dev.client_hash_id.nunique()


def auc(values, labels):
    ok = values.notna()
    return float(roc_auc_score(labels[ok], values[ok])) if labels[ok].nunique() == 2 else None


signals = [{"signal": f, "train_period_auc": auc(dev[f], dev.label.astype(int)), "june_unseen_clients_auc": auc(test[f], y)}
           for f in w.FEATURES]

score = frozen["baseline"].score(risk)
cases = []
for rank, pos in enumerate(np.argsort(-score, kind="stable")[:20], 1):
    r = risk.iloc[pos]
    codes = []
    if r.prior_momentum_pct < -20: codes.append("prior_impression_decline")
    if pd.notna(r.position30) and r.position30 <= 20: codes.append("page_one_or_two")
    if pd.notna(r.position30) and r.position30 <= 20 and r.ctr90_pct < .5: codes.append("low_ctr_measured_position")
    if not codes: codes.append("high_prior_visibility")
    action = ("Check title and snippet against query intent" if "low_ctr_measured_position" in codes
              else "Check what changed: indexing, freshness, competing pages" if "prior_impression_decline" in codes
              else "Monitor")
    cases.append({"case": f"R{rank:02d}",
                  "prior_30d_change": "unmeasured" if pd.isna(r.prior_momentum_pct) else f"{int(round(r.prior_momentum_pct / 5) * 5)}%",
                  "position_band": "unmeasured" if pd.isna(r.position30) else ("1-10" if r.position30 <= 10 else "11-20" if r.position30 <= 20 else "21+"),
                  "reason_codes": codes, "action": action,
                  "wrong_if": "the drop is seasonal or a tracking change" if "prior_impression_decline" in codes else "traffic is stable and the page already serves its queries"})

counts = frame[frame.label_defined | frame.preeligible]
out = {
    "note": "post-hoc public aggregates; no identifiers",
    "train": {"rows": int(len(dev)), "clients": int(split_clients), "base_rate": float(dev.label.mean())},
    "test": {"rows": int(len(test)), "clients": int(test.client_hash_id.nunique()),
             "two_largest_client_share": float(test.client_hash_id.value_counts().head(2).sum() / len(test))},
    "validation_rows": int(metrics["validation_metrics"][metrics["selected_model"]]["rows"]),
    "signals": signals,
    "rule_review_cases": cases,
}
w.dump(w.OUT / "warehouse_paper_receipts.json", out)

FIG = w.ROOT / "work/figures"
scores = {"Historical rule": frozen["baseline"].score(test),
          "Logistic regression": frozen["models"]["logistic_regression"].predict_proba(test[w.FEATURES])[:, 1],
          "Random forest (selected)": frozen["models"]["random_forest"].predict_proba(test[w.FEATURES])[:, 1]}
ks = [20, 50, 100, 250, 500, 1000, 2000]
fig, ax = plt.subplots(figsize=(8, 4.5))
for name, s in scores.items():
    order = np.argsort(-s, kind="stable")
    ax.plot(ks, [y.to_numpy()[order[:k]].mean() for k in ks], marker="o", label=name)
ax.axhline(y.mean(), color="grey", ls="--", label="Base rate")
ax.set(xscale="log", xlabel="Pages reviewed (K)", ylabel="Share that declined (precision@K)", ylim=(0, 1),
       title="June 2026, unseen clients: precision by review budget")
ax.set_xticks(ks, [str(k) for k in ks]); ax.legend(); fig.tight_layout(); fig.savefig(FIG / "warehouse_precision_at_k.png", dpi=140); plt.close(fig)
fig, ax = plt.subplots(figsize=(8, 3.6))
names = list(scores)
ap = [metrics["test_metrics"][k]["average_precision"] for k in ["prior_rule", "logistic_regression", "random_forest"]]
ax.barh(names, ap, color="#156360"); ax.axvline(y.mean(), color="grey", ls="--", label="Base rate")
for i, v in enumerate(ap): ax.text(v + .005, i, f"{v:.3f}", va="center")
ax.set(xlim=(0, .7), xlabel="Average precision", title="June 2026, unseen clients: average precision"); ax.legend(); ax.invert_yaxis()
fig.tight_layout(); fig.savefig(FIG / "warehouse_average_precision.png", dpi=140); plt.close(fig)
s = pd.DataFrame(signals).set_index("signal")
fig, ax = plt.subplots(figsize=(8, 5.5))
s.plot.barh(ax=ax, color=["#9bbfbd", "#156360"]); ax.axvline(.5, color="grey", ls="--")
ax.set(xlim=(.2, .8), xlabel="Single-signal ROC AUC for future decline (0.5 = no ranking value)", title="Do signals keep their direction on unseen clients?")
ax.invert_yaxis(); ax.legend(["Training decisions", "June, unseen clients"]); fig.tight_layout(); fig.savefig(FIG / "warehouse_signals.png", dpi=140); plt.close(fig)

print(json.dumps({k: v for k, v in out.items() if k != "rule_review_cases"}, indent=1))
print(pd.DataFrame(cases).to_string())
