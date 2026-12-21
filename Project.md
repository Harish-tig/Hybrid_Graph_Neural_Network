# Project overview — PGI Hybrid GNN (V4)

## Motivation

Understanding regional education requires understanding the relationships between regions.
Neighbouring blocks share roads, markets, terrain and district administration; blocks far
apart may still face similar constraints; and each block's past shapes its present. Graph
Neural Networks provide a framework for learning from both regional characteristics and the
connections that link them. The potential of graph-based learning depends on the quality of
the data, the relevance of the relationships represented, and the completeness of the
underlying graph.

## Research question

Can hybrid GNNs, which combine a feature branch with a multi-relational graph branch,
predict sub-district PGI scores and support the identification of units that may need
attention, when evaluated honestly against strong models that use no graph?

## Data

- **Target:** PGI overall score per sub-district/block, 2021–2023, z-scored within each year
  over eligible rows. The six category scores are auxiliary targets (2021–22).
- **Exclusions:** in 2023, 4,939 rows belong to districts that report one identical score for
  every unit (district-broadcast) and are excluded from loss and evaluation.
- **Inputs:** 647 target-free features in 11 groups, from the Census 2011 Village Directory,
  Mission Antyodaya, population/area, elevation, terrain ruggedness, vegetation cover,
  satellite aggregates, scheduled-area and border status, and PGI school counts.
- **Linking:** a four-level crosswalk maps 7,401 PGI units to Census 2011 geography
  (98.58% at district level or better).

## Graph

24,057 nodes (21,696 unit-years, 2,259 district hubs, 102 state hubs) and 832,182 edges in
eight relations: contiguity, spatial kNN, administrative hierarchy, cross-state,
infrastructure similarity, terrain/climate similarity, governance regime and temporal.
Every relation has two edge attributes; per-relation degree caps keep the maximum unit
degree at 150.

## Models

| Model | Uses | Key idea |
|---|---|---|
| Ridge | features | regularised linear baseline |
| MLP | features | 3-layer network, main + 6 auxiliary heads |
| GAT_MLP_Fusion | features + graph | relational GATv2 attention, gated fusion with MLP branch |
| GraphSage_MLP | features + graph | relational mean aggregation, concatenation with MLP branch |

Protocol: 5-fold GroupKFold (districts kept together), 5 seeds, 1,000-resample district
bootstrap, paired tests, split-conformal 90% intervals, graph ablation with a random-graph
control, a 59-group fairness audit and 15 automated verification gates (all pass).

## Findings

1. Non-linearity helps most: MLP − Ridge RMSE −0.0182 [−0.0294, −0.0063].
2. The hybrid GNNs have the lowest errors. GraphSage_MLP − MLP is −0.0074 [−0.0116, −0.0034],
   significant for RMSE but not for Spearman. GAT and GraphSAGE are statistically tied.
3. The graph gain is small. The random-graph control gives no gain (ablation RMSE: no graph
   0.4580, best 0.4482 with R1+R2+R3, random 0.4577).
4. Learned relation weights stay near uniform (≈ 0.125): no relation is singled out.
5. Priority lists are shaped by data availability: 74% of GraphSage_MLP's 2023 worst-50 lacks
   satellite data (52% of the observed bottom 50; 46% overall), and only ~15 of its 50 match
   the observed bottom 50.

## Interpretation

These are experimental findings under the current data. Graph structure adds a small but
real improvement; most signal is in each region's own features. The main limits are in the
data: repeated 2023 scores within districts, coarse links for some units, and satellite
gaps. Better unit-level outcomes, complete coverage, current boundaries and relations that
reflect real flows between regions are expected to make graph learning more useful.
These are hypotheses for future work, not findings.

## Appropriate use

A decision-support prototype. Outputs are starting points for review by administrators and
domain experts and require field verification. The system does not allocate resources or
make policy decisions.

## History

V1 (contiguity graph, 18 features) → V2 (nested CV, pre-registered criteria) → V2.3
(alternative graphs) → V2.4 (target found to be district-level) → V3 (multi-relational;
**superseded** — inconsistent outputs, no paired CIs) → V4 (current, verified). See the
Research Journey page.
