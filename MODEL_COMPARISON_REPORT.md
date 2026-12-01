# Model comparison report

Dataset: `CHEMBL220-IC50-direct-1affe215032b`. Frozen holdout manifest SHA-256: `c5aceed5a52ba6b1ffd35b97e59dede890d9583ee426c423f50a7f7b8d91d4af`. Phase 1 scaffolds were excluded from the new holdout. Selection used only three-fold group CV on training data.

| Representation | Model | CV MAE | CV RMSE |
| --- | --- | ---: | ---: |
| morgan_descriptors | extra_trees | 0.690 | 0.966 |
| morgan1024_r2 | extra_trees | 0.694 | 0.968 |
| morgan2048_r3 | extra_trees | 0.703 | 0.970 |
| morgan1024_r2 | random_forest | 0.705 | 0.972 |
| maccs167 | extra_trees | 0.721 | 0.972 |
| descriptors9 | extra_trees | 0.829 | 1.080 |
| descriptors9 | svr | 0.865 | 1.140 |
| morgan1024_r2 | dummy | 1.001 | 1.277 |
| morgan_descriptors | ridge | 1.121 | 1.532 |
| morgan1024_r2 | ridge | 1.124 | 1.530 |
| morgan2048_r3 | ridge | 1.376 | 1.884 |

Selected by CV: **morgan_descriptors + extra_trees**. New untouched scaffold holdout: MAE 0.683, RMSE 0.932, R² 0.510, Spearman 0.676, Pearson 0.715.

CV 90th percentile absolute residual: 1.511 pIC50; observed holdout coverage: 0.905. This is an empirical error envelope, not a confidence probability.

## Similarity slices

- below_0.35: n=70, MAE=1.1365191904440313
- 0.35_to_0.6: n=199, MAE=0.9453457805750147
- at_least_0.6: n=633, MAE=0.5500741789926672

## Activity slices

- pic50_below_5: n=182, MAE=0.8708577148159717
- pic50_5_to_7: n=495, MAE=0.46985596698082144
- pic50_at_least_7: n=225, MAE=0.9991213387371333

## Aligned historical-model comparison

The frozen Phase 1 model was evaluated once on the same new 902-molecule holdout, whose scaffolds were absent from its training dataset. Phase 1: MAE **1.088**, RMSE **1.352**, R² **-0.031**, Spearman **0.233**. Phase 2: MAE **0.683**, RMSE **0.932**, R² **0.510**, Spearman **0.676**. The comparison supports improvement on this distribution but bundles data, filtering, features, and algorithm changes. The original Phase 1 holdout metrics came from a different, previously viewed split.

## Near-duplicate audit

- test_count: 902
- max_train_similarity_at_least_0.9: 176
- max_train_similarity_at_least_0.95: 133
- max_train_similarity_equal_1: 71
- median_max_train_similarity: 0.7101449275362319
- test_similarity_below_0.9_count: 726
- test_similarity_below_0.9_metrics: {'mae': 0.7349558676647426, 'rmse': 0.9850693281902964, 'r2': 0.411290299189084, 'spearman': 0.6068425005811751}

The holdout has no identical canonical SMILES or shared Bemis-Murcko scaffolds with training. High Tanimoto similarity can still occur across different scaffolds and may make some predictions easier. The split was not altered after this audit.

XGBoost, LightGBM, and CatBoost were not installed in this environment and were not evaluated. Adding new model choices after viewing this holdout would require another untouched evaluation set for a fair final comparison.

## Phase 3 training-only stress test

The original v2 model artifact was preserved without retraining or tuning. Using the already selected Extra Trees/Morgan-descriptor configuration, three-fold chemical-cluster validation **within the original training set** achieved MAE **0.792**, RMSE **1.060**, R² **0.294**, Spearman **0.532**. Compared with the inspected scaffold holdout (MAE 0.683, R² 0.510), this reveals weaker generalization under a harder split; training sizes and evaluation distributions also differ. Details, similarity slices, and overlap checks are in `QSAR_GENERALIZATION_REPORT.md` and `outputs/phase3/qsar_validation.json`. No Phase 3 model was promoted.
