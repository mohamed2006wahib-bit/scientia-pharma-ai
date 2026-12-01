# Phase 2 test execution — 2026-12-01

Final automated command: `python -m pytest tests -q` with workspace and `.deps` on `PYTHONPATH`. Result: **20 passed in 7.34 seconds**. These include mocked-only API retrieval and pagination unit cases, a regression test for preserving next-page URL queries, duplicate-page rejection, strict assay filtering, structure deduplication, conflicting replicate removal, molecular features, scaffold routing, iteration limits, LLM schema and PMID rejection, backward parsing of the preserved Phase 1 result, and real-artifact reliability/membership checks.

Real-data checks executed separately:

- Corrected ChEMBL fetch: 10,079 rows and 10,079 unique activity IDs; 2,398 binding assays.
- Strict dataset build: 4,515 unique molecules, 2,000 scaffolds, dataset version `CHEMBL220-IC50-direct-1affe215032b`.
- Frozen new-scaffold holdout: 3,613 train and 902 test molecules; SHA-256 `c5aceed5a52ba6b1ffd35b97e59dede890d9583ee426c423f50a7f7b8d91d4af`.
- Three-fold group model comparison: 11 configurations, 277.2 seconds. Selected Extra Trees with Morgan plus descriptors. New holdout MAE 0.683, RMSE 0.932, R² 0.510, Spearman 0.676.
- Phase 1 frozen model on the identical new holdout: MAE 1.088, RMSE 1.352, R² -0.031, Spearman 0.233.
- Real Alzheimer workflow: 20 abstracts, 107 final candidates, one recorded reliability-triggered revision. Cache-only benchmark: 21.14 seconds, 247.23 MB peak working set.
- Real Parkinson’s and type 2 diabetes discovery: 20 abstracts each, verified selected targets, partial status and zero QSAR candidates because no validated target-specific model exists.
- Local Ollama functional checks: three successes with the repaired adapter; one integrated Alzheimer run used hybrid BGE-M3 retrieval and produced a citation-validated item. Earlier failures are documented in `LLM_VALIDATION_REPORT.md`.
- Local HTTP check: health, models, v2 metrics, versioned screening, and research results returned HTTP 200; research POST returned 202 and reached completed. The output contained 20 papers, 107 candidates, and one iteration. An invalid SMILES was returned as an error item.

Not tested: broad disease coverage, measured ADMET, docking, model robustness on a second untouched external source, or automatic resumption after process interruption.
