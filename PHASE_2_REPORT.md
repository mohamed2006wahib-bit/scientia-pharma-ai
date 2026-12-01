# SCIENTIA Phase 2 delivery report — 2026-12-01

## What changed

- Corrected ChEMBL pagination after a duplicate-page audit found that an attempted 12,000-row expansion held only 1,020 unique activity IDs. The corrected retrieval contains **10,079 unique** AChE IC50 activity IDs and 2,398 binding assay records, with dated caches and a repeatable fetch script.
- Built a strict human direct-target binding-assay dataset: 5,027 accepted measurements and **4,515 unique molecules**, up from 648 usable molecules in the Phase 1 first-page sample. Exclusion reasons, conflict counts, activity distribution, scaffold diversity, and assay provenance are in `DATASET_QUALITY_REPORT.md`.
- Froze a new 902-molecule holdout of scaffolds absent from the Phase 1 dataset. Compared 11 representation/model configurations using three-fold scaffold-group validation on 3,613 training molecules only. Selected Morgan fingerprints plus descriptors with Extra Trees by CV MAE. Saved the model, comparison table, four evaluation plots, and reliability metadata.
- Added empirical 90th-percentile CV residual width, held-out coverage, training similarity, train/evaluation membership, and candidate warnings. Structure-standardized deduplication now separates exploratory library molecules from all measured dataset structures.
- Added hybrid TF-IDF/BGE-M3 abstract-chunk retrieval and a repaired optional qwen3:4b JSON-Schema adapter. Accepted LLM items have retrieved PMID references; displayed evidence statements come from source abstracts. Interpretations remain model-generated and unverified.
- Replaced the API research path with a bounded LangGraph workflow that verifies human target records, branches on insufficient evidence, and revises a screening set when outside-domain predictions dominate. The original Phase 1 workflow and model remain preserved.
- Tested target discovery on Parkinson’s disease and type 2 diabetes without fabricating QSAR predictions for their selected targets.

## Actual comparison

| Measure | Phase 1 historical run | Phase 2 run |
| --- | ---: | ---: |
| PubMed abstracts | 20 | 20 |
| Raw AChE IC50 activity IDs | 1,000 | 10,079 unique |
| Usable unique molecules | 648 | 4,515 |
| Distinct scaffolds | 267 | 2,000 |
| Model | Random forest, Morgan 1024 | Extra Trees, Morgan 1024 + descriptors |
| Historical held-out MAE / R² | 0.901 / 0.309 | Different split; see below |

The Phase 1 historical holdout has been viewed and is not a fresh Phase 2 test. On the **same new 902-molecule scaffold holdout**, the frozen Phase 1 model achieved MAE **1.088**, RMSE **1.352**, R² **-0.031**, Spearman **0.233**. The Phase 2 model achieved MAE **0.683**, RMSE **0.932**, R² **0.510**, Spearman **0.676**, Pearson **0.715**. This is a meaningful improvement on that evaluation distribution. More data, stricter filtering, features, and model choice changed together; the gain cannot be assigned to one factor.

The Phase 2 CV 90th-percentile absolute residual was **1.511 pIC50**. The resulting empirical envelope covered **90.5%** of the new holdout. Test MAE was 1.137 for the 70 compounds below Tanimoto 0.35, versus 0.550 for the 633 at or above 0.6. A near-duplicate audit found 176/902 holdout molecules at Tanimoto ≥0.9 to training, including 71 fingerprint-identical comparisons. Among the 726 below 0.9, MAE was **0.735** and R² **0.411**. The holdout was not changed after this audit.

Model comparison and fitting took **277.2 seconds** on this machine. A cache-only Alzheimer workflow benchmark took **21.14 seconds** and reached a **247.23 MB peak process working set**. These are measurements from this environment, not deployment guarantees; the benchmark result is saved in `outputs/phase2_benchmark.json`.

## Evidence, LLM, and autonomous iteration

The primary Alzheimer’s result `outputs/026993db-2fa5-41c3-8b6e-a42d8bb66678.json` identified AChE through two retrieved abstract mentions and verified its human single-protein record in ChEMBL. An initial set had **61/100 exploratory predictions outside** the similarity domain. The critic recorded a real `unreliable_predictions` trigger, amended the screening assumption, and returned **57 in-domain exploratory** candidates plus 50 labeled measured compounds. The integrated local-model result `outputs/ad83090f-43bf-42e8-bfbe-ffd44cec5083.json` also completed with hybrid BGE retrieval, one citation-validated LLM item, and the same bounded revision.

The revised qwen3:4b adapter succeeded in three of three isolated live functional checks (77.84, 20.94, and 76.75 seconds), after earlier timeout/format and quote-validation failures. The third check followed an instruction to treat abstracts as untrusted data. This small sample does not establish production reliability. The local LLM remains opt-in. BGE-M3 hybrid retrieval completed a live test on cached PubMed abstract chunks. See `LLM_VALIDATION_REPORT.md`.

Parkinson’s disease returned 20 abstracts and ChEMBL-verified LRRK2 as its leading target, with 6,781 raw IC50 records reported as an availability count. Type 2 diabetes returned 20 abstracts and GLP-1 receptor as its leading target, with 350 raw IC50 records available. Both returned `partially_completed` with zero candidates because no validated model for those targets is installed.

## Integration and tests

The existing `/api/v1` endpoints and required v1 result fields remain. Optional version, uncertainty, membership, and iteration fields were added. A local HTTP check returned 200 for health, model list, v2 metrics, versioned screening, and research results; POST research returned 202, polling reached `completed`, and the result had 20 papers, 107 candidates, and one iteration. The invalid SMILES screening entry returned an `invalid_smiles` error item. Current automated tests: **20 passed**. Exact setup and reproduction commands are in `README.md`; field semantics are in `integration_contract.md`.

## Remaining limitations

Target discovery uses a finite seed catalog and abstract co-mentions; it does not establish causal therapeutic validation. The exploratory library is a reproducible ChEMBL slice, not target-directed. The empirical uncertainty envelope is not a clinical confidence probability. High-similarity pairs remain across the scaffold holdout. ADMET-AI was reviewed but not installed or executed (see `ADMET_EVALUATION.md`). No measured ADMET, docking, full-text evidence, broad cross-disease QSAR, semantic verification of LLM interpretations, or in-flight job resumption is provided. The source code produces no synthesis instructions or treatment recommendations.
