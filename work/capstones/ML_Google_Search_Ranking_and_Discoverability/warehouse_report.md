# Warehouse extension: retrospective time-aware signal backtest

This report was generated only after actual gated execution. Source: FlyRank/internship-warehouse, revision `50cbf7c3909d07be4d1b5906b4d09e882e5acbf2`. Features use report dates strictly prior to 2026-06-01; June 1–30 is the observed forward-window outcome and test clients were absent from development. Historical ingestion/as-of vintages are unavailable, so real-time finalization at each decision date is an assumption; this is not prospective live data collection. Contract SHA-256: `8458d0b0cb2d44a4c6dae80700e79ec9268196a5d9fc22dd9414c33343440d32`.

Validation-selected method: random_forest. Test base rate: 0.4378; model AP 0.4266, rule AP 0.5774; model precision@50 0.7800, rule 0.7600.

Prior-eligible test candidates: 13,178; adequately observed outcome labels: 12,308; undefined labels: 870. The outcome-observed subset is a selection limit. Prior-only risk recommendations include undefined-outcome candidates and never use future labels as inputs.

The rule is a new historical-momentum/visibility/position comparator, not the starter freshness/depth rule. No current dim_content or fixed-window query facts are used. Client bootstrap uncertainty, macro metrics (excluding single-class discrimination), effective K, cohort-flow counts and environment are recorded in `work/outputs/warehouse_metrics.json`; recommendations are bounded and synthetic-ID-safe. Source and executed notebook provide reproduction. No refresh intervention, causal benefit or Google algorithm claim is established.

[Built on the FlyRank ML Internship dataset](https://flyrank.ai). The original starter paper remains distinct; integrate this genuine extension only after editor review. (Since integrated into the [paper](https://hamza2-2.github.io/flyrank-ai-internship/); editor review remains pending.)

## Protocol deviation

The June partition contains duplicate daily rows. The affected pages were dropped after June had been queried and before any metric was computed; none was a test candidate. See `work/outputs/warehouse_metrics.json` (`protocol_deviation`). June is not an untouched sealed test in the strict sense.
