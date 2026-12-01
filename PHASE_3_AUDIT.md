# Phase 3 baseline audit — 2026-12-01

The Phase 2 baseline was inspected before edits. `python -m pytest tests -q` returned **20 passed in 7.87 seconds**. The saved ChEMBL220 v2 report declares 3,613 training and 902 held-out molecules, with MAE 0.6828 pIC50, RMSE 0.9318, R² 0.5104, and Spearman 0.6761 on the latter. The dataset file contains 4,515 usable molecules. The near-duplicate audit records 176 of 902 held-out compounds at Morgan Tanimoto ≥0.9 and 71 fingerprint-identical comparisons. These figures are verified against saved machine-readable files; the inspected holdout is not used for new model selection.

Before Phase 3 changes, copies of the v2 model, model report, dataset, split, and near-duplicate audit were stored in `baselines/phase2/`. The copied model SHA-256 is `DCF8282C80A7268419FFC3169FFA63D52F9DAB2E6C92F3D0969883E08B0A7500`. The live model file was not retrained or replaced.

## Existing modules and limits

| Component | Baseline state | Scientific limit |
| --- | --- | --- |
| ChEMBL acquisition and cleaning | Complete for AChE demonstration | Assay protocol heterogeneity remains |
| Morgan/descriptor QSAR | Complete, versioned v2 artifact | Scaffold holdout still contains close analogues |
| Applicability domain | Similarity threshold and training membership | Threshold 0.35 is heuristic |
| Uncertainty | Group-CV absolute residual envelope | Not separately calibrated or a confidence probability |
| Literature and LangGraph | Bounded workflow with one real screening revision | Abstract-level evidence and finite target catalog |
| API | Versioned `/api/v1` contracts | No virtual-lab module statuses in baseline |
| ADMET | RDKit descriptors and rules only | No executed pretrained model or measured endpoints |
| Docking | Absent | No executable, structure preparation, or reference redock |

## Environment

Windows 11, Python 3.12.10, 8 logical CPUs, approximately 15.85 GiB RAM, Quadro M1200 4 GiB. Baseline dependencies are isolated in `.deps`. At audit, `vina`, `meeko`, `admet_ai`, `torch`, `gemmi`, and `prody` imports were absent. The Phase 3 validation protocol, benchmark, and isolated optional dependencies are documented in the dedicated reports.
