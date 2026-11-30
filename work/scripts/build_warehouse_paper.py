"""Render the warehouse capstone paper from committed JSON receipts.

Writes work/capstone_report.md and docs/index.html. The earlier starter-snapshot paper is kept once as
docs/starter.html and work/starter_report.md. (build_site.py builds that older paper; do not re-run it over this one.)
"""
import json
import shutil
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[2]
OUT, DOCS = ROOT / "work/outputs", ROOT / "docs"
load = lambda name: json.loads((OUT / name).read_text(encoding="utf-8"))
m, c, p = load("warehouse_metrics.json"), load("warehouse_frozen_contract.json"), load("warehouse_paper_receipts.json")
T = m["test_metrics"]
rule, logit, forest = T["prior_rule"], T["logistic_regression"], T["random_forest"]
dev = m["protocol_deviation"]
lo, hi = m["client_bootstrap_ap_difference_95"]
base = rule["base_rate"]
n_train = c["fit_rows"]["training_fitted"]
n_val = p["validation_rows"]
elig = m["eligibility"]

# The prose below states these directions; fail loudly if a rerun changes them.
assert m["selected_model"] == "random_forest" and forest["average_precision"] < base < rule["average_precision"]
assert lo < 0 < hi and m["macro_client_model_ap"] > m["macro_client_rule_ap"] and dev["dropped_pages_in_test_candidates"] == 0

metric_rows = "\n".join(
    f"| {name} | {v['average_precision']:.3f} | {v['roc_auc']:.3f} | {v['precision_at_50']:.2f} | {v['precision_at_100']:.2f} | {v['precision_at_250']:.2f} |"
    for name, v in [("Historical rule", rule), ("Logistic regression", logit), ("Random forest (selected on validation)", forest)])
fmt = lambda v: "n/a" if v is None else f"{v:.3f}"
group_rows = "\n".join(f"| {g['group']} | {g['rows']:,} | {g['base_rate']:.3f} | {fmt(g['rule_ap'])} | {fmt(g['model_ap'])} |" for g in m["per_client_metrics"])
signal_rows = "\n".join(f"| `{s['signal']}` | {fmt(s['train_period_auc'])} | {fmt(s['june_unseen_clients_auc'])} |" for s in p["signals"])
case_rows = "\n".join(f"| {r['case']} | {r['prior_30d_change']} | {r['position_band']} | {', '.join(r['reason_codes'])} | {r['action']} | {r['wrong_if']} |" for r in p["rule_review_cases"])

body = f"""## Abstract

We asked whether historical Google Search signals can rank which already-visible pages of unseen clients will lose impressions in the following 30 days. Using the FlyRank pseudonymized warehouse, we built features from the 90 days before each decision date, labelled decline from the next 30 days, and held test clients out of development. We froze a historical hand rule, a logistic regression and a random forest, selected the forest on a very small validation set ({n_val} pages), and evaluated June 2026 on {elig['future_labels_defined']:,} pages from {m['test_client_groups']} unseen clients after one documented data-quality deviation. The selected forest scored average precision {forest['average_precision']:.3f}, below the decline base rate of {base:.3f}, while the hand rule scored {rule['average_precision']:.3f}, although the client-bootstrap interval for the difference ({lo:.3f} to {hi:.3f}) includes zero. We therefore recommend the transparent rule as a human review queue and do not recommend deploying either learned model.

## 1. Introduction and problem statement

A content editor can only inspect a few pages. The decision this work supports is **which pages to review first** because their search visibility may fall. A wrong pick costs review time or an unnecessary edit; a miss delays attention to a real decline. The study sits in the Ranking Signal Analysis lane: which safe search signals are associated with later movement, and what an editor can reasonably do with them.

## 2. Data

- **Release:** FlyRank internship warehouse, build v20260703, pinned revision `{m['revision']}`.
- **Tables:** `fact_content_daily_performance` ({m['fact_metadata_reconciliation']['daily_rows']:,} daily rows, reconciled to the release manifest) and `dim_clients` (only the search-data start date).
- **Grain of the study:** one page (client x content item) at one decision date.
- **Decision dates:** 2025-12-01 and 2026-02-01 (training), 2026-04-01 (validation), 2026-06-01 (test).
- **Windows:** features from [D-90, D), reference rate from [D-30, D), outcome from [D, D+30).
- **Excluded:** the 90-day query table (its fixed window overlaps the outcome), current content metadata (historical availability unproved), analytics fields (availability differs by client). IDs are used only for joins and splits.
- No client names, domains, URLs, queries or raw rows are published.

## 3. Methodology

**Eligibility, using only pre-decision data:** client search history starting at least 90 days earlier; at least 72 observed days of 90 and 24 of each recent 30; at least 100 impressions in the reference window. `gsc_data_available IS TRUE` defines an observed day; false or missing is not zero traffic.

**Label:** decline = observed daily impression rate in the outcome window below 80% of the reference rate, requiring at least 24 observed outcome days.

**Features (14):** log impressions and clicks, click-through rate, impression-weighted position and its variation, prior 30-day momentum, coverage and activity counts, and measurement flags.

**Baseline rule:** 0.65 x prior-decline momentum + 0.20 x visibility percentile + 0.15 x visibility x position opportunity. No outcome information is fitted.

**Models:** logistic regression (C=1) and a random forest (120 trees, depth 8, minimum leaf 50), fixed in advance. Selection used validation average precision only; the models were then fitted on development data and frozen with file hashes.

**Validation design:** time-aware (every training outcome ends before the validation decision, and validation ends before the test decision) and grouped by client (test clients never appear in development). Training rows fitted: {n_train:,}. Single-signal check on development rows and test rows is descriptive and was computed after the result.

**Leakage checks:** features stop before the decision date; no outcome-derived column or ID is a feature; frozen model, data and code hashes were verified before evaluation.

### Protocol deviation

The June partition contains duplicate daily rows ({dev['excess_rows']:,} excess rows affecting {dev['june_pages_dropped']} of {dev['june_pages_before']:,} June page records). The pipeline stopped. After June had been queried, but before any metric was computed, we adopted one rule: drop every affected page. Model, features, label and evaluation code were unchanged, and **none of the affected pages was among the test candidates**. June is still no longer an untouched sealed test in the strict sense.

## 4. Results

Test: {elig['predecision_test_candidates']:,} pre-eligible pages, {elig['future_labels_defined']:,} with a defined outcome ({elig['undefined_future_labels']:,} undefined and excluded from metrics). Base rate {base:.3f}.

| Scorer | Average precision | ROC AUC | P@50 | P@100 | P@250 |
|---|---|---|---|---|---|
{metric_rows}

![Average precision by scorer](assets/warehouse_average_precision.png)

![Precision by review budget](assets/warehouse_precision_at_k.png)

**Reading the table.** The forest's top 50 is slightly better than the rule's ({forest['precision_at_50']:.2f} against {rule['precision_at_50']:.2f}), but it falls behind from 100 pages on and its overall ordering is worse than random (ROC AUC {forest['roc_auc']:.3f}). The difference in average precision (forest minus rule) has a client-bootstrap 95% interval of {lo:.3f} to {hi:.3f}.

**Per held-out client the picture differs.**

| Group | Pages | Base rate | Rule AP | Forest AP |
|---|---|---|---|---|
{group_rows}

Averaged equally over the clients that have both outcomes, the forest is ahead ({m['macro_client_model_ap']:.3f} against {m['macro_client_rule_ap']:.3f}), largely because of one 17-page group. In the two largest groups both scorers sit close to the base rate, and those two hold {p['test']['two_largest_client_share']:.0%} of test pages. Much of the pooled gap therefore reflects how scores order clients with different decline rates, not better ordering inside a client.

**Why the models struggled.** Decline was far rarer in development rows ({p['train']['base_rate']:.3f}) than in June ({base:.3f}), and several signals changed direction:

| Signal (single-signal ROC AUC for decline) | Development, Dec and Feb | June, unseen clients |
|---|---|---|
{signal_rows}

![Signal direction on development and test rows](assets/warehouse_signals.png)

Prior momentum kept its direction (AUC below 0.5 means a recent fall goes with further decline) and was stronger in June. Position, position variation and activity counts moved from one side of 0.5 to the other, so a model fitted on them learned relationships that did not hold.

## 5. Limitations and honest framing

- **Validation was {n_val} pages.** Model selection between the two candidates carries almost no information.
- **Nine test clients, two dominant.** Intervals are wide and results are sensitive to which clients are held out.
- **Retrospective backtest.** Historical data-arrival times are unknown, so real-time availability is assumed.
- **Outcome coverage.** Pages without 24 observed outcome days are excluded, which can bias results.
- **Deviation.** The duplicate-row rule was set after June was first queried.
- Results are **observed and directional**. They do not show causes, Google ranking factors, or that editing a page will recover traffic.

## 6. Ranked recommendations

**Action playbook:** (1) rank pages by the historical rule; (2) check tracking and seasonality before touching content; (3) for page-one or page-two pages with low click-through, review title and snippet; (4) otherwise check indexing, freshness and competing pages; (5) record the decision and re-check after 30 days; (6) do not automate edits.

The top 20 test candidates by the rule are below. Using the rule rather than the validation-selected forest was decided after seeing the June result. Labels are synthetic, values are rounded, and no page content was reviewed.

| Case | Prior 30-day change | Position | Reason codes | Action | Wrong if |
|---|---|---|---|---|---|
{case_rows}

## 7. Reproducibility

Code and notebooks: [repository](https://github.com/Hamza2-2/flyrank-ai-internship). Pipeline: `work/scripts/warehouse_extension.py` (stages inspect, develop, aggregate, freeze), then `work/scripts/evaluate_june_deviation.py`, `warehouse_receipts.py` and `build_warehouse_paper.py`. Receipts: [metrics](downloads/warehouse_metrics.json), [frozen contract](downloads/warehouse_frozen_contract.json), [paper aggregates](downloads/warehouse_paper_receipts.json). Capstone notebook: [capstone.ipynb](https://github.com/Hamza2-2/flyrank-ai-internship/blob/main/work/notebooks/capstone.ipynb). Access to the gated dataset is required to rerun. An earlier exploratory [study on the 30,000-row starter snapshot](starter.html) is kept separately and its numbers are not comparable.

## 8. Acknowledgments and data credit

[Built on the FlyRank ML Internship dataset](https://flyrank.ai).
"""

title = "Did search signals transfer to unseen clients?"
if not (DOCS / "starter.html").exists():
    shutil.copy(DOCS / "index.html", DOCS / "starter.html")
    shutil.copy(ROOT / "work/capstone_report.md", ROOT / "work/starter_report.md")
(ROOT / "work/capstone_report.md").write_text(f"# {title}\n\nHamza Afzal\n\n" + body.replace("](assets/", "](../docs/assets/").replace("](downloads/", "](../docs/downloads/").replace("](starter.html)", "](starter_report.md)"), encoding="utf-8")
for name in ["warehouse_average_precision.png", "warehouse_precision_at_k.png", "warehouse_signals.png"]:
    shutil.copy(ROOT / "work/figures" / name, DOCS / "assets" / name)
for name in ["warehouse_metrics.json", "warehouse_frozen_contract.json", "warehouse_paper_receipts.json"]:
    shutil.copy(OUT / name, DOCS / "downloads" / name)
html = markdown.markdown(body, extensions=["tables", "toc"])
html = html.replace("<table>", '<div style="overflow-x:auto"><table>').replace("</table>", "</table></div>").replace("<img ", '<img style="max-width:100%;height:auto" ')
(DOCS / "index.html").write_text(
    '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
    '<meta name="description" content="A time-aware, client-held-out backtest of search signals for content-decline review.">'
    f'<title>{title} | Hamza Afzal</title><link rel="stylesheet" href="assets/style.css"><link rel="icon" href="assets/favicon.svg" type="image/svg+xml"></head><body>'
    '<a class="skip" href="#main">Skip to content</a><header class="nav"><a class="brand" href="portfolio.html">HAMZA AFZAL</a>'
    '<nav aria-label="Main navigation"><a href="index.html">Research paper</a><a href="portfolio.html">Portfolio</a>'
    '<a href="https://github.com/Hamza2-2/flyrank-ai-internship">Source</a></nav></header>'
    f'<section class="hero"><p class="eyebrow">FLYRANK AI INTERNSHIP · RANKING SIGNAL ANALYSIS</p><h1>{title}</h1>'
    '<p class="lede">A time-aware backtest of content-decline ranking on the full pseudonymized search warehouse.</p>'
    '<p class="byline">Hamza Afzal</p></section>'
    f'<main id="main" style="max-width:900px;margin:0 auto;padding:24px 16px">{html}<p><a href="portfolio.html">See the backend proof and request an interview →</a></p></main></body></html>', encoding="utf-8")
print("paper written")
