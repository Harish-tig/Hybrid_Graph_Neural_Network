# Ridge — PGI Prediction & Priority-District Ranking

> **Purpose Limitation (Ethical AI)**: This model is for **decision support only**, not automated funding or punitive decisions. 2023 sub-district predictions in broadcast districts are model estimates (`district_broadcast` caveat) and require field verification.

## 1. Objective
Predict sub-district/block PGI overall scores (per-year z-scores, back-transformed to original scale) and rank the worst-performing sub-districts and districts for targeted governance support.

## 2. Data & Features
- **Nodes**: 21,696 unit-year nodes; **16,757 eligible** for training/evaluation; 4,939 2023 broadcast nodes predicted out-of-fold only.
- **Features**: 647 target-free features across 11 groups (`feature_manifest.csv`).

## 3. Graph Used
None (tabular features only).

## 4. Architecture
- **Description**: L2-regularized linear regression (`RidgeCV` over log-spaced alphas) fit on fold-wise median-imputed and standardized tabular features. Main target only; no graph message passing.
- **Trainable Parameters**: 648

## 5. Training Protocol & Hyper-Parameters
- **CV Splits**: 5-fold GroupKFold (`splits_sha256`: `2f8e8f8608334590...`) keeping unit years and district siblings together; 10% district inner validation per fold.
- **Seeds**: 42–46 (5-seed ensemble per fold for neural models; deterministic for Ridge).
- **Mean train time / fold**: 3.43 s; **Mean inference time**: 0.0080 s.
- **Reload parity (`max_abs_diff`)**: 0.00e+00; **Final in-sample RMSE**: 0.3723 vs fresh init 1.0000.

## 6. Results (Eligible Test Nodes & District Aggregates)
- **95% District-Bootstrap CI (RMSE z)**: 0.4717 [0.4523, 0.4932]
- **95% District-Bootstrap CI (Spearman z)**: 0.8717 [0.8548, 0.8875]
- **Split-Conformal 90% Empirical Coverage**: 89.78%

### Regression Metrics (Overall & Per Year)
| scope | n_rows | rmse_z | mae_z | r2_z | spearman_z | kendall_z | rmse_orig | mae_orig | r2_orig | spearman_orig | kendall_orig |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| overall | 16757 | 0.4718 | 0.3579 | 0.7774 | 0.8724 | 0.6868 | 19.0625 | 14.4624 | 0.8792 | 0.9346 | 0.7786 |
| year_2021 | 7223 | 0.4867 | 0.3732 | 0.7632 | 0.8623 | 0.6714 | 18.7265 | 14.3616 | 0.7632 | 0.8623 | 0.6714 |
| year_2022 | 7223 | 0.4682 | 0.3528 | 0.7808 | 0.8797 | 0.7001 | 19.3762 | 14.5998 | 0.7808 | 0.8797 | 0.7001 |
| year_2023 | 2311 | 0.4345 | 0.3261 | 0.8112 | 0.8446 | 0.6476 | 19.1151 | 14.3477 | 0.8112 | 0.8446 | 0.6476 |

### Unit-Level Ranking Metrics (Bottom-K Eligible)
| scope | n_rows | k | precision_at_k | ndcg_at_k |
| --- | --- | --- | --- | --- |
| 2022_eligible | 7223 | 50 | 0.1400 | 0.8578 |
| 2022_eligible | 7223 | 100 | 0.2700 | 0.8694 |
| 2022_eligible | 7223 | 200 | 0.4100 | 0.8893 |
| 2023_eligible | 2311 | 50 | 0.3400 | 0.9295 |
| 2023_eligible | 2311 | 100 | 0.3200 | 0.9293 |
| 2023_eligible | 2311 | 200 | 0.3400 | 0.9365 |

### District-Level Metrics (School-Weighted Mean)
| year | n_districts | rmse_z | spearman_z | rmse_orig | spearman_orig | precision_at_20 | precision_at_50 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2021.0000 | 748.0000 | 0.4701 | 0.8714 | 18.0888 | 0.8714 | 0.6500 | 0.6400 |
| 2022.0000 | 748.0000 | 0.4043 | 0.8981 | 16.7311 | 0.8981 | 0.6000 | 0.6600 |
| 2023.0000 | 763.0000 | 0.4159 | 0.8768 | 18.2954 | 0.8768 | 0.6000 | 0.6400 |

## 7. Fairness Audit
- **Total flagged subgroups** (across states, schedule status, SC/ST/OBC tertiles, govt-school share, nightlights, border, link level, satellite): **42** of 59 evaluated groups.
| dimension | group | n_rows | mae_z | mean_signed_err_z | sel_rate_ratio |
| --- | --- | --- | --- | --- | --- |
| scheduled_status | Fifth Schedule | 1597 | 0.4575 | 0.0132 | 0.3005 |
| scheduled_status | Sixth Schedule | 321 | 0.3967 | -0.0693 | 7.0392 |
| scheduled_status | Unknown | 8 | 0.5451 | -0.5451 | 0.0000 |
| st_tertile | ST_High | 5586 | 0.3831 | 0.0006 | 1.6431 |
| st_tertile | ST_Low | 5586 | 0.3449 | 0.0104 | 0.5728 |
| sc_tertile | SC_High | 5586 | 0.3307 | 0.0175 | 0.6515 |
| obc_tertile | OBC_High | 5586 | 0.3557 | 0.0039 | 0.5835 |
| obc_tertile | OBC_Low | 5586 | 0.3792 | 0.0062 | 1.5787 |
| govt_school_share_tertile | GovtShare_Low | 5586 | 0.3451 | -0.0130 | 0.4833 |
| link_level_group | L3-L4 | 4978 | 0.3406 | 0.0061 | 0.3937 |

## 8. Explainability (Feature-Group Importance)
| group | importance |
| --- | --- |
| 9_environment_climate | 5.7643 |
| 10_federal_institutional | 2.8656 |
| 5_economy_livelihood | 1.8391 |
| 4_basic_services_conn | 1.3932 |
| 3_health_nutrition | 1.2580 |
| 2_school_infra_learning | 1.0807 |
| 1_scale_school_comp | 0.5679 |
| 8_terrain_remoteness | 0.4655 |
| 11_data_quality | 0.4653 |
| 7_demography_size | 0.3600 |
| 6_governance_capacity | 0.2708 |

## 9. Worst-PGI List (2023 Top-10 Shown)
Full lists saved in `results/worst_50_subdistricts_2023.csv`, `results/worst_50_subdistricts_2023_eligible.csv`, `results/bottom_20_districts_2023.csv`, and `results/bottom_50_districts_2023.csv`.
| state name | dist name | subdistrict name | pred_orig | pred_percentile | target_granularity | weakest_category | quality_flags |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MEGHALAYA | SOUTH GARO HILLS | RONGARA | 153.69 | 0.01 | district_broadcast | N/A (main target only) | L1|no_sat|broadcast_caveat |
| MANIPUR | PHERZAWL | Thanlon | 167.61 | 0.03 | district_broadcast | N/A (main target only) | L2|no_sat|broadcast_caveat |
| MANIPUR | KAMJONG | KAMJONG | 177.51 | 0.04 | subdistrict_eligible | N/A (main target only) | L2|no_sat |
| MEGHALAYA | EAST GARO HILLS | SONGSAK | 180.79 | 0.06 | district_broadcast | N/A (main target only) | L1|no_sat|broadcast_caveat |
| MEGHALAYA | SOUTH GARO HILLS | BAGHMARA | 181.31 | 0.07 | district_broadcast | N/A (main target only) | L1|no_sat|broadcast_caveat |
| MEGHALAYA | WEST JAINTIA HILLS | LASKEIN | 182.34 | 0.08 | district_broadcast | N/A (main target only) | L1|no_sat|broadcast_caveat |
| MEGHALAYA | WEST JAINTIA HILLS | THADLASKEIN | 182.54 | 0.10 | district_broadcast | N/A (main target only) | L1|no_sat|broadcast_caveat |
| BIHAR | MADHUBANI | LAUKAHA (KHUTAUNA) | 182.93 | 0.11 | subdistrict_eligible | N/A (main target only) | L1|sat |
| MEGHALAYA | SOUTH GARO HILLS | GASUAPARA | 183.25 | 0.12 | district_broadcast | N/A (main target only) | L1|no_sat|broadcast_caveat |
| MEGHALAYA | NORTH GARO HILLS | SONGSAK | 183.78 | 0.14 | district_broadcast | N/A (main target only) | L2|no_sat|broadcast_caveat |

## 10. Export Status & How to Load
| format | status | path | size_bytes | max_abs_diff |
| --- | --- | --- | --- | --- |
| joblib | ok | ridge_final.joblib | 3428 | 0.00e+00 |
| onnx | ok | ridge_final.onnx | 3491 | 8.34e-07 |
| tflite | ok | ridge_final.tflite | 3684 | 9.54e-07 |

## 11. Ethical Notes, Limitations & Misuse Risks
- **Stigmatization risk**: Rankings must never be used to label or penalize communities; they indicate where infrastructure, teacher, or health-nutrition support is most needed.
- **2023 broadcast caveat**: 573 districts in 2023 report uniform district scores; unit-level rankings inside those districts are model-estimated.
- **Optuna mild optimism**: Hyperparameters were tuned on Fold-0 inner validation before freezing.

## 12. Model Card
- **Model**: `Ridge` (v4)
- **Intended Users**: State/district education planners & governance researchers.
- **Out-of-Scope Uses**: Automated budget cuts, teacher/school sanctions, individual student evaluation.

## 13. Reproduction
```bash
v4/venv/bin/jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=v4-venv v4/Ridge/Ridge.ipynb
```
