# SCIENTIA Pharma Phase 3 delivery — 2026-12-01

## Preserved baseline and scientific evaluation

The Phase 2 AChE model, dataset, split, and similarity audit were copied to `baselines/phase2/` with recorded hashes before changes. The live v2 model artifact was **not modified or promoted**. The original 20-test baseline passed before Phase 3. The 902-molecule scaffold holdout had already been inspected, so Phase 3 model decisions used only the original 3,613 training molecules.

Three-fold chemical-cluster validation of the **preselected** v2 Extra Trees configuration gave MAE **0.792** pIC50, RMSE **1.060**, R² **0.294**, Spearman **0.532** across all 3,613 out-of-fold predictions. The inspected Phase 2 holdout result was MAE **0.683**, R² **0.510**. Lower-similarity cluster-validation compounds (Tanimoto <0.35, n=472) had MAE **0.981**, R² **−0.131**. The 176 highly similar Phase 2 holdout entries and 71 fingerprint-identical pairs remain in the reported totals. No difficult rows were discarded. No model replacement is justified without an untouched external accuracy evaluation. See `QSAR_GENERALIZATION_REPORT.md`.

Split-conformal calibration on scaffold-disjoint calibration subsets inside each cluster fold produced half widths **1.54**, **1.85**, and **1.55** pIC50, pooled empirical coverage **0.891**, and mean full width **3.289** pIC50. Coverage below similarity 0.35 was **0.841**. These are fold-specific empirical results, not a calibrated confidence probability or a production interval for the saved v2 model. The API now flags out-of-domain QSAR predictions for abstention and reports each reliability component independently. See `UNCERTAINTY_VALIDATION_REPORT.md`.

## Virtual laboratory modules

| Module | Phase 3 state | Evidence |
| --- | --- | --- |
| Structure, descriptors, property rules | Completed | Real RDKit calculations in screening and API |
| QSAR and chemical similarity | Completed | Preserved v2 artifact and cluster validation |
| Scientific reliability/evaluation | Completed | Separate typed metrics, missing-data list, abstention flag |
| AChE docking | Completed as bounded research demonstration | 4EY7 donepezil redock top-pose RMSD **0.383 Å** versus a 2 Å criterion; top Vina score **−12.16 kcal/mol**; 12.52-second redock |
| Pretrained ADMET | Completed as model prediction integration | ADMET-AI 2.0.1 CPU inference, seven documented endpoints; no independent measured accuracy claim |
| Excretion ADMET endpoints | Unavailable in API | Not checked in the local endpoint validation |
| Other target-specific QSAR/docking | Unsupported | No validated artifacts or receptors for these targets |

The official precompiled Vina Windows executable replaced a failed Python source build that required missing Boost headers. Meeko and Gemmi are isolated in `.phase3_docking`. ADMET-AI and its PyTorch stack are isolated in `.phase3_admet`. Their published software requirements, model training provenance, and validation limits are detailed in `DOCKING_VALIDATION_REPORT.md` and `ADMET_VALIDATION_REPORT.md`. Vina scores are computed scoring-function values, not measured binding affinities. ADMET predictions are model outputs, not human safety findings.

## End-to-end Alzheimer demonstration

The cache-only LangGraph run returned **20** PubMed abstracts, **3** ChEMBL-verified target records, **3** computational hypotheses, and **107** screening entries: **50** measured ChEMBL compounds plus **57** exploratory structures. The critic made one real revision after **61/100** initial exploratory predictions fell outside the similarity domain. All 107 returned entries were in-domain by the existing rule, so the final result had **zero abstentions**. It retained 107 separate optimization metric records.

The bounded virtual lab evaluated ADMET-AI for three exploratory compounds, each with seven endpoint outputs, and docked the same three against 4EY7. Their Vina scores were **−10.92**, **−8.422**, and **−8.524 kcal/mol**. The other 104 entries explicitly show `skipped` for those optional computations. The first run completed in **123.57 seconds**, with **283.56 MB** peak process working set; its summary is preserved as `demo_summary_initial.json`. The final cached rerun after adding explicit module records completed in **25.62 seconds**, with **283.24 MB** peak working set. Real result, concise summary, candidate source data, structures, and plots are in `outputs/phase3/`.

A separate offline Parkinson's run returned **20** abstracts and `partially_completed` with **zero** candidates, marking target-specific QSAR, docking, and ADMET execution unsupported in that workflow path. The core workflow did not fabricate activity estimates.

## API, artifacts, and tests

All original `/api/v1` endpoints and required schema-1.0 fields remain. New capability and single-molecule virtual-lab routes add optional statuses, typed metrics, and nullable outputs. A real local HTTP test returned 200 for health, capability inspection, and virtual-lab evaluation; POST research returned 202, polling reached `completed`, and GET results returned 20 papers, 107 candidates, one revision, and completed optional-module statuses. The preserved v2 screening route returned one `invalid_smiles` item and one valid prediction. The compact result is `outputs/phase3/http_integration_summary.json`; the full result is saved by the job and the offline demo. `integration_contract.md` documents all additive fields.

The final regression suite passed **29 tests in 13.55 seconds**, recorded in `outputs/phase3/pytest_phase3.log`. Scientific source data and plots include 3,613 cluster-validation prediction rows, actual-versus-predicted, residual, similarity/error, and uncertainty/error plots, a nine-pose docking benchmark, an ADMET example plot, candidate structures, and calculated property comparisons. The study scripts and fixed inputs are in `scripts/`; model and data provenance is retained in output JSON and the Phase 2 baseline.

## Remaining limits and Phase 4 readiness

This is a **computational research prototype**. It has no experimental validation, measured ADMET, prospective docking rank validation, clinical outcome evidence, broad target-specific QSAR catalog, or clinical success probability. Abstract co-mentions do not establish therapeutic mechanisms. The model's performance on low-similarity chemistry is materially worse. Optional dependencies are local and must be installed and benchmarked on another deployment machine. Phase 4 can consume the structured metrics, status flags, plots, and API contract for dashboard and operations-research integration; independent experimental and external validation remain prerequisites for stronger scientific claims.
