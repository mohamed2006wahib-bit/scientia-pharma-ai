# Phase 3 uncertainty validation

`scientia/uncertainty.py` implements the finite-sample split-conformal absolute-residual quantile. In each of the three **training-only** outer chemical-cluster folds, a proper-fit set and a separate scaffold-disjoint calibration set were formed. The conformal half width used rank `ceil((n_cal+1) × 0.9)` of calibration absolute residuals. The held-out outer fold was not used to set its width.

| Outer fold | Fit | Calibration | Evaluation | Half width pIC50 | Observed coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 1,926 | 504 | 1,183 | 1.54 | 0.898 |
| 2 | 1,907 | 529 | 1,177 | 1.85 | 0.908 |
| 3 | 1,873 | 487 | 1,253 | 1.55 | 0.869 |

Pooled observed coverage: **0.891** across 3,613 evaluation rows. Mean full interval width: **3.289 pIC50**. For the 472 rows below fit similarity 0.35, observed coverage drops to **0.841**. This reveals distribution shift and should not be reported as a guaranteed 90% prospective interval. The fold-specific calibrations belong to fold-specific models; they are not silently substituted into the saved Phase 2 production artifact. Its existing `prediction_uncertainty` field remains an empirical group-CV residual envelope, now accompanied by Phase 3 validation results and a hard abstention signal outside its similarity domain.

`scientia.virtual_lab.evaluate` exposes the QSAR value, uncertainty half width, chemical similarity, and missing metrics separately. It sets `abstain_from_qsar_prioritization=true` for unavailable predictions or similarity below 0.35. The flag does not alter measured values or invent confidence probabilities. Machine-readable coverage and every outer-fold prediction are saved in `outputs/phase3/qsar_validation.json` and `prediction_rows.json`.
