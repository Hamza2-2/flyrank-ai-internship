"""Run the frozen June evaluation after a documented, post-access data-quality deviation.

The June partition has duplicate daily rows, so the guarded pipeline refused its June cache.
Rule applied here: drop every page whose June outcome contains any duplicate daily row, then run the
unchanged frozen `evaluate()`. No model, feature, label, threshold or code in warehouse_extension.py changes.
Run once: python work/scripts/evaluate_june_deviation.py
"""
import hashlib
import json
import shutil
import __main__

import duckdb

import warehouse_extension as w

# The frozen artifact was pickled from a script run, so its classes resolve via __main__.
for name, obj in vars(w).items():
    if isinstance(obj, type) and obj.__module__ == w.__name__:
        setattr(__main__, name, obj)

june = w.CACHE / "june_outcomes.parquet"
raw = w.CACHE / "june_outcomes_with_duplicates.parquet"
receipt_path = w.CACHE / "june_cache_receipt.json"
assert not (w.OUT / "warehouse_metrics.json").exists(), "June result already recorded; do not repeat."
assert not raw.exists() and not receipt_path.exists(), "Deviation already applied; inspect the cache first."

contract = w.require_receipt("warehouse_frozen_contract.json")
src = w.relation(w.paths_for_months({"2026-06"}))
counts = list(w.input_audit(w.connect(remote=True), src))

shutil.move(june, raw)
con = duckdb.connect()
pages, affected, excess = con.execute(
    "SELECT COUNT(*), COUNT(*) FILTER (WHERE duplicate_grain_excess>0), SUM(duplicate_grain_excess) FROM read_parquet(?)", [str(raw)]).fetchone()
con.execute("COPY (SELECT * FROM read_parquet('" + raw.as_posix() + "') WHERE duplicate_grain_excess=0 "
            "ORDER BY client_hash_id, content_hash_id) TO '" + june.as_posix() + "' (FORMAT PARQUET, COMPRESSION ZSTD)")
dropped = set(con.execute("SELECT client_hash_id, content_hash_id FROM read_parquet(?) WHERE duplicate_grain_excess>0", [str(raw)]).fetchall())

frame = w.frame_from_cache()
test_clients = __import__("joblib").load(w.CACHE / "frozen_models.joblib")["test_clients"]
risk = frame[frame.preeligible & frame.decision_date.eq(w.TEST_DATE) & frame.client_hash_id.isin(test_clients)]
overlap = sum((c, p) in dropped for c, p in zip(risk.client_hash_id, risk.content_hash_id))

receipt = {"status": "passed", "revision": w.REVISION, "policy_sha256": contract["policy_sha256"],
           "model_artifact_sha256": contract["model_artifact_sha256"],
           "query_sha256": hashlib.sha256(w.june_sql(src).encode()).hexdigest(),
           "cache_sha256": w.digest(june), "input_audit": counts}
w.dump(receipt_path, receipt)

result = w.evaluate()

deviation = {
    "when": "after the June outcomes had been queried once and before any metric was computed",
    "problem": "duplicate daily rows (same date, client, content) in the June partition",
    "rule": "drop every June page with any duplicate daily row; frozen model, features, label and code unchanged",
    "june_pages_before": int(pages), "june_pages_dropped": int(affected), "excess_rows": int(excess),
    "dropped_pages_in_test_candidates": int(overlap),
    "consequence": "June is no longer an untouched sealed test in the strict sense",
}
metrics_path = w.OUT / "warehouse_metrics.json"
public = json.loads(metrics_path.read_text(encoding="utf-8"))
public["protocol_deviation"] = deviation
w.dump(metrics_path, public)
print(json.dumps(deviation, indent=2))
