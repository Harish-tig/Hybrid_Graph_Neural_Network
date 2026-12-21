# GAT_MLP_Fusion — PGI Prediction & Priority-District Ranking

> **Purpose Limitation (Ethical AI)**: This model is for **decision support only**, not automated funding or punitive decisions. 2023 sub-district predictions in broadcast districts are model estimates (`district_broadcast` caveat) and require field verification.

## 1. Objective
Predict sub-district/block PGI overall scores (per-year z-scores, back-transformed to original scale) and rank the worst-performing sub-districts and districts for targeted governance support.

## 2. Data & Features
- **Nodes**: 21,696 unit-year nodes; **16,757 eligible** for training/evaluation; 4,939 2023 broadcast nodes predicted out-of-fold only.
- **Features**: 647 target-free features across 11 groups (`feature_manifest.csv`).

## 3. Graph Used
Full 8-relation multi-relational graph (24057 nodes, 832182 edges) with per-relation GATv2 attention and relation-level attention weights.

## 4. Architecture
- **Description**: 2-layer per-relation GATv2 (4 attention heads, `edge_dim=2`, edge dropout) with relation-level attention, gated-fused (`h = g * h_graph + (1 - g) * h_mlp`) with the MLP branch, feeding main and 6 auxiliary heads.
- **Trainable Parameters**: 114,633

## 5. Training Protocol & Hyper-Parameters
- **CV Splits**: 5-fold GroupKFold (`splits_sha256`: `2f8e8f8608334590...`) keeping unit years and district siblings together; 10% district inner validation per fold.
- **Seeds**: 42–46 (5-seed ensemble per fold for neural models; deterministic for Ridge).
- **Mean train time / fold**: 320.00 s; **Mean inference time**: 1.1000 s.
- **Reload parity (`max_abs_diff`)**: 0.00e+00; **Final in-sample RMSE**: 0.3003 vs fresh init 1.2802.

## 6. Results (Eligible Test Nodes & District Aggregates)
- **95% District-Bootstrap CI (RMSE z)**: 0.4474 [0.4280, 0.4690]
- **95% District-Bootstrap CI (Spearman z)**: 0.8867 [0.8726, 0.9003]
- **Split-Conformal 90% Empirical Coverage**: 87.91%

### Regression Metrics (Overall & Per Year)
| scope | n_rows | rmse_z | mae_z | r2_z | spearman_z | kendall_z | rmse_orig | mae_orig | r2_orig | spearman_orig | kendall_orig |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| overall | 16757 | 0.4473 | 0.3334 | 0.7999 | 0.8875 | 0.7084 | 18.0466 | 13.4636 | 0.8917 | 0.9429 | 0.7940 |
| year_2021 | 7223 | 0.4629 | 0.3460 | 0.7857 | 0.8786 | 0.6950 | 17.8120 | 13.3143 | 0.7857 | 0.8786 | 0.6950 |
| year_2022 | 7223 | 0.4519 | 0.3377 | 0.7958 | 0.8876 | 0.7117 | 18.7010 | 13.9749 | 0.7958 | 0.8876 | 0.7117 |
| year_2023 | 2311 | 0.3782 | 0.2803 | 0.8570 | 0.8671 | 0.6745 | 16.6375 | 12.3323 | 0.8570 | 0.8671 | 0.6745 |

### Unit-Level Ranking Metrics (Bottom-K Eligible)
| scope | n_rows | k | precision_at_k | ndcg_at_k |
| --- | --- | --- | --- | --- |
| 2022_eligible | 7223 | 50 | 0.1200 | 0.8462 |
| 2022_eligible | 7223 | 100 | 0.2900 | 0.8703 |
| 2022_eligible | 7223 | 200 | 0.3850 | 0.8877 |
| 2023_eligible | 2311 | 50 | 0.2600 | 0.9230 |
| 2023_eligible | 2311 | 100 | 0.3400 | 0.9357 |
| 2023_eligible | 2311 | 200 | 0.4250 | 0.9479 |

### District-Level Metrics (School-Weighted Mean)
| year | n_districts | rmse_z | spearman_z | rmse_orig | spearman_orig | precision_at_20 | precision_at_50 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2021.0000 | 748.0000 | 0.4575 | 0.8832 | 17.6058 | 0.8832 | 0.6000 | 0.6600 |
| 2022.0000 | 748.0000 | 0.3965 | 0.9059 | 16.4088 | 0.9059 | 0.5500 | 0.6000 |
| 2023.0000 | 763.0000 | 0.4029 | 0.8922 | 17.7252 | 0.8922 | 0.6500 | 0.6800 |

### Learned Relation Weights
| relation | weight |
| --- | --- |
| R1_Contiguity | 0.1245 |
| R2_Spatial_kNN | 0.1248 |
| R3_Admin_Hierarchy | 0.1252 |
| R4_Cross_State | 0.1255 |
| R5_Infra_Sim | 0.1249 |
| R6_Terrain_Climate_Sim | 0.1247 |
| R7_Governance_Regime | 0.1260 |
| R8_Temporal | 0.1244 |

### Graph Ablations (5 folds x 2 seeds)
| stage | rmse_z | spearman_z | p_at_100_2023 | rmse_ci_lo | rmse_ci_hi | spearman_ci_lo | spearman_ci_hi |
| --- | --- | --- | --- | --- | --- | --- | --- |
| no_graph | 0.4580 | 0.8826 | 0.2900 | 0.4389 | 0.4792 | 0.8661 | 0.8952 |
| R1_R2 | 0.4542 | 0.8842 | 0.3300 | 0.4348 | 0.4768 | 0.8677 | 0.8965 |
| +R3 | 0.4482 | 0.8873 | 0.3000 | 0.4286 | 0.4721 | 0.8710 | 0.8995 |
| +R4 | 0.4527 | 0.8850 | 0.2900 | 0.4337 | 0.4761 | 0.8693 | 0.8973 |
| +R5_R6 | 0.4543 | 0.8844 | 0.2700 | 0.4350 | 0.4774 | 0.8679 | 0.8970 |
| +R7 | 0.4548 | 0.8845 | 0.3000 | 0.4359 | 0.4779 | 0.8686 | 0.8971 |
| +R8_full | 0.4544 | 0.8842 | 0.2600 | 0.4349 | 0.4773 | 0.8679 | 0.8965 |
| random_graph_same_degree | 0.4577 | 0.8819 | 0.2300 | 0.4396 | 0.4786 | 0.8660 | 0.8943 |

### Ethical-AI Sensitivity Runs
| variant | rmse_z | spearman_z | flagged_subgroups |
| --- | --- | --- | --- |
| base_no_caste_with_state | 0.4473 | 0.8875 | 40 |
| plus_caste_features | 0.4556 | 0.8834 | 41 |
| no_state_onehot | 0.4666 | 0.8777 | 43 |

## 7. Fairness Audit
- **Total flagged subgroups** (across states, schedule status, SC/ST/OBC tertiles, govt-school share, nightlights, border, link level, satellite): **40** of 59 evaluated groups.
| dimension | group | n_rows | mae_z | mean_signed_err_z | sel_rate_ratio |
| --- | --- | --- | --- | --- | --- |
| scheduled_status | Fifth Schedule | 1597 | 0.4249 | 0.0322 | 0.1127 |
| scheduled_status | Sixth Schedule | 321 | 0.3864 | -0.0797 | 7.1638 |
| st_tertile | ST_High | 5586 | 0.3603 | 0.0005 | 1.6861 |
| st_tertile | ST_Low | 5586 | 0.3107 | -0.0002 | 0.5620 |
| sc_tertile | SC_High | 5586 | 0.3123 | 0.0133 | 0.5799 |
| obc_tertile | OBC_High | 5586 | 0.3319 | 0.0015 | 0.5656 |
| obc_tertile | OBC_Low | 5586 | 0.3421 | -0.0019 | 1.5822 |
| govt_school_share_tertile | GovtShare_Low | 5586 | 0.3213 | -0.0253 | 0.5298 |
| link_level_group | L3-L4 | 4978 | 0.3185 | -0.0045 | 0.4459 |

## 8. Explainability (Feature-Group Importance)
| group | importance |
| --- | --- |
| 9_environment_climate | 0.0754 |
| 10_federal_institutional | 0.0523 |
| 4_basic_services_conn | 0.0451 |
| 5_economy_livelihood | 0.0423 |
| 2_school_infra_learning | 0.0214 |
| 1_scale_school_comp | 0.0177 |
| 3_health_nutrition | 0.0106 |
| 11_data_quality | 0.0057 |
| 8_terrain_remoteness | 0.0029 |
| 6_governance_capacity | 0.0029 |
| 7_demography_size | 0.0009 |

## 9. Worst-PGI List (2023 Top-10 Shown)
Full lists saved in `results/worst_50_subdistricts_2023.csv`, `results/worst_50_subdistricts_2023_eligible.csv`, `results/bottom_20_districts_2023.csv`, and `results/bottom_50_districts_2023.csv`.
| state name | dist name | subdistrict name | pred_orig | pred_percentile | target_granularity | weakest_category | quality_flags |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MEGHALAYA | SOUTH WEST KHASI HILLS | MAWKYRWAT | 175.67 | 0.01 | district_broadcast | N/A (main target only) | L1|no_sat|broadcast_caveat |
| MEGHALAYA | NORTH GARO HILLS | BAJENGDOBA | 176.10 | 0.03 | district_broadcast | N/A (main target only) | L3|no_sat|broadcast_caveat |
| MEGHALAYA | SOUTH WEST KHASI HILLS | RANIKOR | 176.70 | 0.04 | district_broadcast | N/A (main target only) | L1|no_sat|broadcast_caveat |
| MEGHALAYA | NORTH GARO HILLS | SONGSAK | 177.57 | 0.06 | district_broadcast | N/A (main target only) | L2|no_sat|broadcast_caveat |
| MEGHALAYA | EAST KHASI HILLS | MAWSYNRAM | 179.19 | 0.07 | subdistrict_eligible | N/A (main target only) | L1|no_sat |
| MEGHALAYA | NORTH GARO HILLS | KHARKUTTA | 179.55 | 0.08 | district_broadcast | N/A (main target only) | L1|no_sat|broadcast_caveat |
| MEGHALAYA | NORTH GARO HILLS | RESUBELPARA | 179.59 | 0.10 | district_broadcast | N/A (main target only) | L1|no_sat|broadcast_caveat |
| MEGHALAYA | EAST KHASI HILLS | SOHIONG | 181.89 | 0.11 | subdistrict_eligible | N/A (main target only) | L3|no_sat |
| MEGHALAYA | EAST KHASI HILLS | PYNURSLA | 182.18 | 0.12 | subdistrict_eligible | N/A (main target only) | L1|no_sat |
| MEGHALAYA | SOUTH GARO HILLS | RONGARA | 182.23 | 0.14 | district_broadcast | N/A (main target only) | L1|no_sat|broadcast_caveat |

## 10. Export Status & How to Load
| format | status | path | size_bytes | max_abs_diff |
| --- | --- | --- | --- | --- |
| pt | ok | gat_mlp_fusion_final.pt | 471962 | NaN |
| torchscript | ok | gat_mlp_fusion_final.ts | 27180302 | 0.00e+00 |
| onnx | skipped_timeout | NaN | 0 | NaN |
| tflite | not_supported | NaN | 0 | NaN |

## 11. Ethical Notes, Limitations & Misuse Risks
- **Stigmatization risk**: Rankings must never be used to label or penalize communities; they indicate where infrastructure, teacher, or health-nutrition support is most needed.
- **2023 broadcast caveat**: 573 districts in 2023 report uniform district scores; unit-level rankings inside those districts are model-estimated.
- **Optuna mild optimism**: Hyperparameters were tuned on Fold-0 inner validation before freezing.

## 12. Model Card
- **Model**: `GAT_MLP_Fusion` (v4)
- **Intended Users**: State/district education planners & governance researchers.
- **Out-of-Scope Uses**: Automated budget cuts, teacher/school sanctions, individual student evaluation.

## 13. Reproduction
```bash
v4/venv/bin/jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=v4-venv v4/GAT_MLP_Fusion/GAT_MLP_Fusion.ipynb
```
