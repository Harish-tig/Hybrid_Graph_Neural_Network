# GraphSage_MLP — PGI Prediction & Priority-District Ranking

> **Purpose Limitation (Ethical AI)**: This model is for **decision support only**, not automated funding or punitive decisions. 2023 sub-district predictions in broadcast districts are model estimates (`district_broadcast` caveat) and require field verification.

## 1. Objective
Predict sub-district/block PGI overall scores (per-year z-scores, back-transformed to original scale) and rank the worst-performing sub-districts and districts for targeted governance support.

## 2. Data & Features
- **Nodes**: 21,696 unit-year nodes; **16,757 eligible** for training/evaluation; 4,939 2023 broadcast nodes predicted out-of-fold only.
- **Features**: 647 target-free features across 11 groups (`feature_manifest.csv`).

## 3. Graph Used
Full 8-relation multi-relational graph (24057 nodes, 832182 edges: R1 Contiguity, R2 Spatial kNN, R3 Admin Hierarchy, R4 Cross-State, R5 Infra Sim, R6 Terrain/Climate Sim, R7 Governance Regime, R8 Temporal).

## 4. Architecture
- **Description**: 2-layer per-relation GraphSAGE (mean aggregation with edge attributes concatenated in factored linear form + learned relation softmax weights) concatenated with a 2-layer MLP branch, feeding main and 6 auxiliary heads.
- **Trainable Parameters**: 243,783

## 5. Training Protocol & Hyper-Parameters
- **CV Splits**: 5-fold GroupKFold (`splits_sha256`: `2f8e8f8608334590...`) keeping unit years and district siblings together; 10% district inner validation per fold.
- **Seeds**: 42–46 (5-seed ensemble per fold for neural models; deterministic for Ridge).
- **Mean train time / fold**: 157.86 s; **Mean inference time**: 0.4662 s.
- **Reload parity (`max_abs_diff`)**: 0.00e+00; **Final in-sample RMSE**: 0.3180 vs fresh init 1.0091.

## 6. Results (Eligible Test Nodes & District Aggregates)
- **95% District-Bootstrap CI (RMSE z)**: 0.4462 [0.4274, 0.4668]
- **95% District-Bootstrap CI (Spearman z)**: 0.8867 [0.8728, 0.9000]
- **Split-Conformal 90% Empirical Coverage**: 88.71%

### Regression Metrics (Overall & Per Year)
| scope | n_rows | rmse_z | mae_z | r2_z | spearman_z | kendall_z | rmse_orig | mae_orig | r2_orig | spearman_orig | kendall_orig |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| overall | 16757 | 0.4461 | 0.3340 | 0.8010 | 0.8876 | 0.7077 | 18.0017 | 13.4899 | 0.8922 | 0.9434 | 0.7942 |
| year_2021 | 7223 | 0.4619 | 0.3465 | 0.7866 | 0.8781 | 0.6940 | 17.7755 | 13.3337 | 0.7866 | 0.8781 | 0.6940 |
| year_2022 | 7223 | 0.4476 | 0.3366 | 0.7997 | 0.8897 | 0.7133 | 18.5215 | 13.9277 | 0.7997 | 0.8897 | 0.7133 |
| year_2023 | 2311 | 0.3871 | 0.2866 | 0.8501 | 0.8589 | 0.6627 | 17.0298 | 12.6097 | 0.8501 | 0.8589 | 0.6627 |

### Unit-Level Ranking Metrics (Bottom-K Eligible)
| scope | n_rows | k | precision_at_k | ndcg_at_k |
| --- | --- | --- | --- | --- |
| 2022_eligible | 7223 | 50 | 0.1200 | 0.8349 |
| 2022_eligible | 7223 | 100 | 0.2500 | 0.8568 |
| 2022_eligible | 7223 | 200 | 0.4050 | 0.8866 |
| 2023_eligible | 2311 | 50 | 0.3000 | 0.9280 |
| 2023_eligible | 2311 | 100 | 0.3100 | 0.9329 |
| 2023_eligible | 2311 | 200 | 0.3750 | 0.9425 |

### District-Level Metrics (School-Weighted Mean)
| year | n_districts | rmse_z | spearman_z | rmse_orig | spearman_orig | precision_at_20 | precision_at_50 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2021.0000 | 748.0000 | 0.4535 | 0.8852 | 17.4490 | 0.8852 | 0.6000 | 0.6600 |
| 2022.0000 | 748.0000 | 0.3862 | 0.9101 | 15.9827 | 0.9101 | 0.6000 | 0.6600 |
| 2023.0000 | 763.0000 | 0.4106 | 0.8926 | 18.0639 | 0.8926 | 0.7000 | 0.6600 |

### Learned Relation Weights
| relation | weight |
| --- | --- |
| R1_Contiguity | 0.1202 |
| R2_Spatial_kNN | 0.1213 |
| R3_Admin_Hierarchy | 0.1304 |
| R4_Cross_State | 0.1253 |
| R5_Infra_Sim | 0.1246 |
| R6_Terrain_Climate_Sim | 0.1255 |
| R7_Governance_Regime | 0.1273 |
| R8_Temporal | 0.1254 |

## 7. Fairness Audit
- **Total flagged subgroups** (across states, schedule status, SC/ST/OBC tertiles, govt-school share, nightlights, border, link level, satellite): **41** of 59 evaluated groups.
| dimension | group | n_rows | mae_z | mean_signed_err_z | sel_rate_ratio |
| --- | --- | --- | --- | --- | --- |
| scheduled_status | Fifth Schedule | 1597 | 0.4252 | 0.0244 | 0.1628 |
| scheduled_status | Sixth Schedule | 321 | 0.4194 | -0.0766 | 7.1638 |
| scheduled_status | Unknown | 8 | 0.3660 | 0.3660 | 0.0000 |
| st_tertile | ST_High | 5586 | 0.3615 | -0.0003 | 1.6932 |
| st_tertile | ST_Low | 5586 | 0.3132 | 0.0120 | 0.5728 |
| sc_tertile | SC_High | 5586 | 0.3123 | 0.0143 | 0.6086 |
| obc_tertile | OBC_High | 5586 | 0.3362 | 0.0056 | 0.5763 |
| obc_tertile | OBC_Low | 5586 | 0.3415 | 0.0029 | 1.6216 |
| govt_school_share_tertile | GovtShare_Low | 5586 | 0.3238 | -0.0159 | 0.5083 |
| link_level_group | L3-L4 | 4978 | 0.3168 | 0.0038 | 0.4258 |

## 8. Explainability (Feature-Group Importance)
| group | importance |
| --- | --- |
| 9_environment_climate | 0.0983 |
| 5_economy_livelihood | 0.0642 |
| 10_federal_institutional | 0.0621 |
| 4_basic_services_conn | 0.0441 |
| 2_school_infra_learning | 0.0269 |
| 1_scale_school_comp | 0.0160 |
| 3_health_nutrition | 0.0148 |
| 11_data_quality | 0.0069 |
| 8_terrain_remoteness | 0.0051 |
| 6_governance_capacity | 0.0040 |
| 7_demography_size | 0.0024 |

## 9. Worst-PGI List (2023 Top-10 Shown)
Full lists saved in `results/worst_50_subdistricts_2023.csv`, `results/worst_50_subdistricts_2023_eligible.csv`, `results/bottom_20_districts_2023.csv`, and `results/bottom_50_districts_2023.csv`.
| state name | dist name | subdistrict name | pred_orig | pred_percentile | target_granularity | weakest_category | quality_flags |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MEGHALAYA | EAST KHASI HILLS | MAWKYNREW | 180.12 | 0.01 | subdistrict_eligible | cat3_ifse | L1|no_sat |
| MEGHALAYA | EAST KHASI HILLS | KHADARSHNONG-LAITKROH | 180.25 | 0.03 | subdistrict_eligible | cat3_ifse | L1|no_sat |
| MEGHALAYA | EAST KHASI HILLS | PYNURSLA | 180.31 | 0.04 | subdistrict_eligible | cat2_ect | L1|no_sat |
| MEGHALAYA | EAST KHASI HILLS | SOHIONG | 180.56 | 0.06 | subdistrict_eligible | cat2_ect | L3|no_sat |
| MEGHALAYA | EAST KHASI HILLS | MYLLIEM | 180.64 | 0.07 | subdistrict_eligible | cat3_ifse | L1|no_sat |
| MEGHALAYA | EAST KHASI HILLS | MAWPHLANG | 180.64 | 0.08 | subdistrict_eligible | cat3_ifse | L1|no_sat |
| MEGHALAYA | EAST KHASI HILLS | SHELLA BHOLAGANJ | 180.80 | 0.10 | subdistrict_eligible | cat3_ifse | L1|no_sat |
| MEGHALAYA | EAST KHASI HILLS | MAWLAI | 180.82 | 0.11 | subdistrict_eligible | cat3_ifse | L3|no_sat |
| MEGHALAYA | EAST KHASI HILLS | MAWPAT | 180.84 | 0.12 | subdistrict_eligible | cat2_ect | L3|no_sat |
| MEGHALAYA | WEST JAINTIA HILLS | THADLASKEIN | 181.42 | 0.14 | district_broadcast | cat3_ifse | L1|no_sat|broadcast_caveat |

## 10. Export Status & How to Load
| format | status | path | size_bytes | max_abs_diff |
| --- | --- | --- | --- | --- |
| pt | ok | graphsage_mlp_final.pt | 1001924 | NaN |
| torchscript | ok | graphsage_mlp_final.ts | 27725790 | 0.00e+00 |
| onnx | parity_warning | graphsage_mlp_final.onnx | 292504673 | 3.58e-01 |
| tflite | not_supported | NaN | 0 | NaN |

## 11. Ethical Notes, Limitations & Misuse Risks
- **Stigmatization risk**: Rankings must never be used to label or penalize communities; they indicate where infrastructure, teacher, or health-nutrition support is most needed.
- **2023 broadcast caveat**: 573 districts in 2023 report uniform district scores; unit-level rankings inside those districts are model-estimated.
- **Optuna mild optimism**: Hyperparameters were tuned on Fold-0 inner validation before freezing.

## 12. Model Card
- **Model**: `GraphSage_MLP` (v4)
- **Intended Users**: State/district education planners & governance researchers.
- **Out-of-Scope Uses**: Automated budget cuts, teacher/school sanctions, individual student evaluation.

## 13. Reproduction
```bash
v4/venv/bin/jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=v4-venv v4/GraphSage_MLP/GraphSage_MLP.ipynb
```
