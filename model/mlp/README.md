# MLP — PGI Prediction & Priority-District Ranking

> **Purpose Limitation (Ethical AI)**: This model is for **decision support only**, not automated funding or punitive decisions. 2023 sub-district predictions in broadcast districts are model estimates (`district_broadcast` caveat) and require field verification.

## 1. Objective
Predict sub-district/block PGI overall scores (per-year z-scores, back-transformed to original scale) and rank the worst-performing sub-districts and districts for targeted governance support.

## 2. Data & Features
- **Nodes**: 21,696 unit-year nodes; **16,757 eligible** for training/evaluation; 4,939 2023 broadcast nodes predicted out-of-fold only.
- **Features**: 647 target-free features across 11 groups (`feature_manifest.csv`).

## 3. Graph Used
None (tabular features only).

## 4. Architecture
- **Description**: 3-layer PyTorch MLP (`Linear -> LayerNorm -> ReLU -> Dropout`) with shared backbone, main regression head, and 6 auxiliary PGI category heads (`0.3 * masked_aux_loss`). No graph.
- **Trainable Parameters**: 201,031

## 5. Training Protocol & Hyper-Parameters
- **CV Splits**: 5-fold GroupKFold (`splits_sha256`: `2f8e8f8608334590...`) keeping unit years and district siblings together; 10% district inner validation per fold.
- **Seeds**: 42–46 (5-seed ensemble per fold for neural models; deterministic for Ridge).
- **Mean train time / fold**: 23.33 s; **Mean inference time**: 0.0698 s.
- **Reload parity (`max_abs_diff`)**: 0.00e+00; **Final in-sample RMSE**: 0.3130 vs fresh init 1.0176.

## 6. Results (Eligible Test Nodes & District Aggregates)
- **95% District-Bootstrap CI (RMSE z)**: 0.4535 [0.4340, 0.4749]
- **95% District-Bootstrap CI (Spearman z)**: 0.8847 [0.8700, 0.8984]
- **Split-Conformal 90% Empirical Coverage**: 88.15%

### Regression Metrics (Overall & Per Year)
| scope | n_rows | rmse_z | mae_z | r2_z | spearman_z | kendall_z | rmse_orig | mae_orig | r2_orig | spearman_orig | kendall_orig |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| overall | 16757 | 0.4535 | 0.3384 | 0.7943 | 0.8855 | 0.7059 | 18.3014 | 13.6674 | 0.8886 | 0.9421 | 0.7924 |
| year_2021 | 7223 | 0.4700 | 0.3516 | 0.7791 | 0.8753 | 0.6913 | 18.0848 | 13.5299 | 0.7791 | 0.8753 | 0.6913 |
| year_2022 | 7223 | 0.4542 | 0.3402 | 0.7937 | 0.8875 | 0.7116 | 18.7935 | 14.0775 | 0.7937 | 0.8875 | 0.7116 |
| year_2023 | 2311 | 0.3954 | 0.2913 | 0.8437 | 0.8575 | 0.6623 | 17.3930 | 12.8158 | 0.8437 | 0.8575 | 0.6623 |

### Unit-Level Ranking Metrics (Bottom-K Eligible)
| scope | n_rows | k | precision_at_k | ndcg_at_k |
| --- | --- | --- | --- | --- |
| 2022_eligible | 7223 | 50 | 0.1200 | 0.8531 |
| 2022_eligible | 7223 | 100 | 0.2400 | 0.8605 |
| 2022_eligible | 7223 | 200 | 0.3600 | 0.8825 |
| 2023_eligible | 2311 | 50 | 0.2200 | 0.9211 |
| 2023_eligible | 2311 | 100 | 0.3000 | 0.9315 |
| 2023_eligible | 2311 | 200 | 0.3700 | 0.9393 |

### District-Level Metrics (School-Weighted Mean)
| year | n_districts | rmse_z | spearman_z | rmse_orig | spearman_orig | precision_at_20 | precision_at_50 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2021.0000 | 748.0000 | 0.4610 | 0.8823 | 17.7376 | 0.8823 | 0.6000 | 0.6600 |
| 2022.0000 | 748.0000 | 0.3956 | 0.9077 | 16.3703 | 0.9077 | 0.5000 | 0.6400 |
| 2023.0000 | 763.0000 | 0.4254 | 0.8915 | 18.7158 | 0.8915 | 0.6500 | 0.7000 |

## 7. Fairness Audit
- **Total flagged subgroups** (across states, schedule status, SC/ST/OBC tertiles, govt-school share, nightlights, border, link level, satellite): **41** of 59 evaluated groups.
| dimension | group | n_rows | mae_z | mean_signed_err_z | sel_rate_ratio |
| --- | --- | --- | --- | --- | --- |
| scheduled_status | Fifth Schedule | 1597 | 0.4332 | 0.0215 | 0.2254 |
| scheduled_status | Sixth Schedule | 321 | 0.3931 | -0.1231 | 7.0392 |
| scheduled_status | Unknown | 8 | 0.3449 | 0.3449 | 0.0000 |
| st_tertile | ST_High | 5586 | 0.3655 | -0.0172 | 1.7577 |
| st_tertile | ST_Low | 5586 | 0.3182 | 0.0136 | 0.5656 |
| sc_tertile | SC_High | 5586 | 0.3134 | 0.0136 | 0.6014 |
| obc_tertile | OBC_High | 5586 | 0.3415 | 0.0029 | 0.5763 |
| obc_tertile | OBC_Low | 5586 | 0.3464 | -0.0114 | 1.6789 |
| govt_school_share_tertile | GovtShare_Low | 5586 | 0.3293 | -0.0197 | 0.5298 |
| link_level_group | L3-L4 | 4978 | 0.3240 | -0.0035 | 0.4539 |

## 8. Explainability (Feature-Group Importance)
| group | importance |
| --- | --- |
| 9_environment_climate | 0.1050 |
| 10_federal_institutional | 0.0755 |
| 5_economy_livelihood | 0.0624 |
| 4_basic_services_conn | 0.0494 |
| 2_school_infra_learning | 0.0205 |
| 1_scale_school_comp | 0.0169 |
| 3_health_nutrition | 0.0144 |
| 11_data_quality | 0.0063 |
| 8_terrain_remoteness | 0.0058 |
| 6_governance_capacity | 0.0036 |
| 7_demography_size | 0.0022 |

## 9. Worst-PGI List (2023 Top-10 Shown)
Full lists saved in `results/worst_50_subdistricts_2023.csv`, `results/worst_50_subdistricts_2023_eligible.csv`, `results/bottom_20_districts_2023.csv`, and `results/bottom_50_districts_2023.csv`.
| state name | dist name | subdistrict name | pred_orig | pred_percentile | target_granularity | weakest_category | quality_flags |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MEGHALAYA | WEST KHASI HILLS | MAWSHYNRUT | 179.26 | 0.01 | district_broadcast | cat3_ifse | L1|no_sat|broadcast_caveat |
| MEGHALAYA | SOUTH GARO HILLS | BAGHMARA | 179.82 | 0.03 | district_broadcast | cat3_ifse | L1|no_sat|broadcast_caveat |
| MEGHALAYA | SOUTH WEST KHASI HILLS | RANIKOR | 179.90 | 0.04 | district_broadcast | cat3_ifse | L1|no_sat|broadcast_caveat |
| MEGHALAYA | SOUTH WEST KHASI HILLS | MAWKYRWAT | 179.92 | 0.06 | district_broadcast | cat3_ifse | L1|no_sat|broadcast_caveat |
| MEGHALAYA | NORTH GARO HILLS | RESUBELPARA | 180.06 | 0.07 | district_broadcast | cat3_ifse | L1|no_sat|broadcast_caveat |
| MEGHALAYA | EAST KHASI HILLS | MAWSYNRAM | 180.08 | 0.08 | subdistrict_eligible | cat3_ifse | L1|no_sat |
| MEGHALAYA | NORTH GARO HILLS | KHARKUTTA | 180.09 | 0.10 | district_broadcast | cat3_ifse | L1|no_sat|broadcast_caveat |
| MEGHALAYA | NORTH GARO HILLS | BAJENGDOBA | 180.12 | 0.11 | district_broadcast | cat3_ifse | L3|no_sat|broadcast_caveat |
| MEGHALAYA | EAST KHASI HILLS | SOHIONG | 180.13 | 0.12 | subdistrict_eligible | cat3_ifse | L3|no_sat |
| MEGHALAYA | EAST KHASI HILLS | MAWPAT | 180.14 | 0.14 | subdistrict_eligible | cat3_ifse | L3|no_sat |

## 10. Export Status & How to Load
| format | status | path | size_bytes | max_abs_diff |
| --- | --- | --- | --- | --- |
| pt | ok | mlp_final.pt | 809806 | NaN |
| onnx | ok | mlp_final.onnx | 802109 | 4.77e-07 |
| tflite | ok | mlp_final.tflite | 809104 | 3.58e-07 |

## 11. Ethical Notes, Limitations & Misuse Risks
- **Stigmatization risk**: Rankings must never be used to label or penalize communities; they indicate where infrastructure, teacher, or health-nutrition support is most needed.
- **2023 broadcast caveat**: 573 districts in 2023 report uniform district scores; unit-level rankings inside those districts are model-estimated.
- **Optuna mild optimism**: Hyperparameters were tuned on Fold-0 inner validation before freezing.

## 12. Model Card
- **Model**: `MLP` (v4)
- **Intended Users**: State/district education planners & governance researchers.
- **Out-of-Scope Uses**: Automated budget cuts, teacher/school sanctions, individual student evaluation.

## 13. Reproduction
```bash
v4/venv/bin/jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=v4-venv v4/MLP/MLP.ipynb
```
