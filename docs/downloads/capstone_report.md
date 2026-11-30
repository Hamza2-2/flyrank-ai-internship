# Did search signals transfer to unseen clients?

Hamza Afzal

## Abstract

We asked whether historical Google Search signals can rank which already-visible pages of unseen clients will lose impressions in the following 30 days. Using the FlyRank pseudonymized warehouse, we built features from the 90 days before each decision date, labelled decline from the next 30 days, and held test clients out of development. We froze a historical hand rule, a logistic regression and a random forest, selected the forest on a very small validation set (10 pages), and evaluated June 2026 on 12,308 pages from 9 unseen clients after one documented data-quality deviation. The selected forest scored average precision 0.427, below the decline base rate of 0.438, while the hand rule scored 0.577, although the client-bootstrap interval for the difference (-0.244 to 0.024) includes zero. We therefore recommend the transparent rule as a human review queue and do not recommend deploying either learned model.

## 1. Introduction and problem statement

A content editor can only inspect a few pages. The decision this work supports is **which pages to review first** because their search visibility may fall. A wrong pick costs review time or an unnecessary edit; a miss delays attention to a real decline. The study sits in the Ranking Signal Analysis lane: which safe search signals are associated with later movement, and what an editor can reasonably do with them.

## 2. Data

- **Release:** FlyRank internship warehouse, build v20260703, pinned revision `50cbf7c3909d07be4d1b5906b4d09e882e5acbf2`.
- **Tables:** `fact_content_daily_performance` (78,835,655 daily rows, reconciled to the release manifest) and `dim_clients` (only the search-data start date).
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

**Validation design:** time-aware (every training outcome ends before the validation decision, and validation ends before the test decision) and grouped by client (test clients never appear in development). Training rows fitted: 51,372. Single-signal check on development rows and test rows is descriptive and was computed after the result.

**Leakage checks:** features stop before the decision date; no outcome-derived column or ID is a feature; frozen model, data and code hashes were verified before evaluation.

### Protocol deviation

The June partition contains duplicate daily rows (6,390 excess rows affecting 355 of 409,205 June page records). The pipeline stopped. After June had been queried, but before any metric was computed, we adopted one rule: drop every affected page. Model, features, label and evaluation code were unchanged, and **none of the affected pages was among the test candidates**. June is still no longer an untouched sealed test in the strict sense.

## 4. Results

Test: 13,178 pre-eligible pages, 12,308 with a defined outcome (870 undefined and excluded from metrics). Base rate 0.438.

| Scorer | Average precision | ROC AUC | P@50 | P@100 | P@250 |
|---|---|---|---|---|---|
| Historical rule | 0.577 | 0.610 | 0.76 | 0.76 | 0.81 |
| Logistic regression | 0.487 | 0.535 | 0.74 | 0.66 | 0.65 |
| Random forest (selected on validation) | 0.427 | 0.453 | 0.78 | 0.67 | 0.54 |

![Average precision by scorer](../docs/assets/warehouse_average_precision.png)

![Precision by review budget](../docs/assets/warehouse_precision_at_k.png)

**Reading the table.** The forest's top 50 is slightly better than the rule's (0.78 against 0.76), but it falls behind from 100 pages on and its overall ordering is worse than random (ROC AUC 0.453). The difference in average precision (forest minus rule) has a client-bootstrap 95% interval of -0.244 to 0.024.

**Per held-out client the picture differs.**

| Group | Pages | Base rate | Rule AP | Forest AP |
|---|---|---|---|---|
| Held-out group 1 | 2 | 0.000 | n/a | n/a |
| Held-out group 2 | 578 | 0.324 | 0.399 | 0.433 |
| Held-out group 3 | 3,028 | 0.807 | 0.839 | 0.819 |
| Held-out group 4 | 1 | 1.000 | n/a | n/a |
| Held-out group 5 | 39 | 0.410 | 0.342 | 0.479 |
| Held-out group 6 | 221 | 0.661 | 0.675 | 0.592 |
| Held-out group 7 | 762 | 0.286 | 0.261 | 0.242 |
| Held-out group 8 | 17 | 0.118 | 0.117 | 0.625 |
| Held-out group 9 | 7,660 | 0.310 | 0.350 | 0.356 |

Averaged equally over the clients that have both outcomes, the forest is ahead (0.507 against 0.426), largely because of one 17-page group. In the two largest groups both scorers sit close to the base rate, and those two hold 87% of test pages. Much of the pooled gap therefore reflects how scores order clients with different decline rates, not better ordering inside a client.

**Why the models struggled.** Decline was far rarer in development rows (0.145) than in June (0.438), and several signals changed direction:

| Signal (single-signal ROC AUC for decline) | Development, Dec and Feb | June, unseen clients |
|---|---|---|
| `log_impressions90` | 0.583 | 0.569 |
| `log_clicks90` | 0.512 | 0.527 |
| `log_impressions30` | 0.593 | 0.547 |
| `ctr90_pct` | 0.420 | 0.482 |
| `position90` | 0.476 | 0.568 |
| `position30` | 0.483 | 0.555 |
| `position_variation90` | 0.413 | 0.538 |
| `prior_momentum_pct` | 0.479 | 0.390 |
| `coverage90` | 0.452 | 0.612 |
| `coverage30` | 0.504 | 0.517 |
| `has_position` | 0.500 | 0.500 |
| `has_complete_clicks90` | 0.500 | 0.500 |
| `active_impression_days90` | 0.452 | 0.612 |
| `days_since_last_impression` | 0.502 | 0.506 |

![Signal direction on development and test rows](../docs/assets/warehouse_signals.png)

Prior momentum kept its direction (AUC below 0.5 means a recent fall goes with further decline) and was stronger in June. Position, position variation and activity counts moved from one side of 0.5 to the other, so a model fitted on them learned relationships that did not hold.

## 5. Limitations and honest framing

- **Validation was 10 pages.** Model selection between the two candidates carries almost no information.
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
| R01 | -90% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R02 | -75% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R03 | -85% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R04 | -80% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R05 | -95% | 1-10 | prior_impression_decline, page_one_or_two | Check what changed: indexing, freshness, competing pages | the drop is seasonal or a tracking change |
| R06 | -90% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R07 | -70% | 1-10 | prior_impression_decline, page_one_or_two | Check what changed: indexing, freshness, competing pages | the drop is seasonal or a tracking change |
| R08 | -75% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R09 | -75% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R10 | -70% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R11 | -70% | 1-10 | prior_impression_decline, page_one_or_two | Check what changed: indexing, freshness, competing pages | the drop is seasonal or a tracking change |
| R12 | -85% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R13 | -70% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R14 | -65% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R15 | -90% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R16 | -85% | 11-20 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R17 | -75% | 1-10 | prior_impression_decline, page_one_or_two | Check what changed: indexing, freshness, competing pages | the drop is seasonal or a tracking change |
| R18 | -65% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R19 | -80% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |
| R20 | -70% | 1-10 | prior_impression_decline, page_one_or_two, low_ctr_measured_position | Check title and snippet against query intent | the drop is seasonal or a tracking change |

## 7. Reproducibility

Code and notebooks: [repository](https://github.com/Hamza2-2/flyrank-ai-internship). Pipeline: `work/scripts/warehouse_extension.py` (stages inspect, develop, aggregate, freeze), then `work/scripts/evaluate_june_deviation.py`, `warehouse_receipts.py` and `build_warehouse_paper.py`. Receipts: [metrics](../docs/downloads/warehouse_metrics.json), [frozen contract](../docs/downloads/warehouse_frozen_contract.json), [paper aggregates](../docs/downloads/warehouse_paper_receipts.json). Capstone notebook: [capstone.ipynb](https://github.com/Hamza2-2/flyrank-ai-internship/blob/main/work/notebooks/capstone.ipynb). Access to the gated dataset is required to rerun. An earlier exploratory [study on the 30,000-row starter snapshot](starter_report.md) is kept separately and its numbers are not comparable.

## 8. Acknowledgments and data credit

[Built on the FlyRank ML Internship dataset](https://flyrank.ai).
