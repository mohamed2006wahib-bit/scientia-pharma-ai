# Phase 3 QSAR generalization

The frozen Phase 2 model remains `CHEMBL220_v2`. No hyperparameters or weights were selected from the previously inspected 902-molecule scaffold holdout. Phase 3 instead rebuilt the **already selected** Extra Trees configuration in three disjoint folds of the 3,613 Phase 2 training molecules. Morgan radius-2, 1024-bit Tanimoto 0.6 Butina groups defined the outer folds (951 clusters; largest 54). A scaffold-disjoint portion of each fit fold was reserved for interval calibration. Canonical SMILES and Bemis–Murcko scaffold overlap between the original training and held-out sets are both zero.

| Evaluation | n | MAE pIC50 | RMSE | R² | Spearman |
| --- | ---: | ---: | ---: | ---: | ---: |
| Phase 2 model, inspected scaffold holdout | 902 | 0.683 | 0.932 | 0.510 | 0.676 |
| Phase 3 training-only chemical-cluster CV | 3,613 | 0.792 | 1.060 | 0.294 | 0.532 |

These are different training sizes and evaluation distributions, so the second row is a stress test rather than a direct replacement estimate for the deployed model. The cluster-CV MAE is 0.109 pIC50 higher and R² is 0.216 lower. Butina centroid clusters can still have close molecules across clusters; 47 validation rows had maximum fit Tanimoto ≥0.9.

| Maximum fit similarity | n | Cluster-CV MAE | Cluster-CV R² | Empirical interval coverage |
| --- | ---: | ---: | ---: | ---: |
| <0.35 | 472 | 0.981 | −0.131 | 0.841 |
| 0.35–<0.6 | 2,143 | 0.849 | 0.260 | 0.879 |
| 0.6–<0.9 | 951 | 0.582 | 0.542 | 0.940 |
| ≥0.9 | 47 | 0.533 | 0.564 | 0.957 |

On the frozen, previously inspected holdout, the 70 molecules below similarity 0.35 have MAE 1.137 and R² −0.180; the 176 at or above 0.9 have MAE 0.468 and R² 0.760. All difficult samples remain in the totals. The out-of-domain flag is therefore material to candidate review. No new model was promoted because no candidate change was justified by untouched external validation.

Reproduce with `python -m scripts.phase3_validation` after setting the repository and `.deps` in `PYTHONPATH`. Exact per-row predictions, fold sizes, similarity slices, and plots are in `outputs/phase3/qsar_validation.json`, `prediction_rows.json`, and sibling PNG files. Runtime in this environment: **67.44 seconds**.
