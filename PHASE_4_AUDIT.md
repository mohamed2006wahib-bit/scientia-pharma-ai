# Phase 4 baseline audit — 2026-12-01

Before Phase 4 edits, the Phase 3 regression suite passed **29 tests in 12.72 seconds**. The deployed `models/artifacts/CHEMBL220_v2.joblib` and the preserved Phase 2 copy had the same SHA-256: `DCF8282C80A7268419FFC3169FFA63D52F9DAB2E6C92F3D0969883E08B0A7500`. The Phase 3 report and machine-readable outputs confirmed 4,515 AChE molecules, 3,613 training-only cluster-validation rows, MAE 0.792, R² 0.294, empirical interval coverage 0.891, donepezil redocking RMSD 0.383 Å, and seven executed ADMET-AI endpoints. An archive of Phase 3 source, tests, reports, and benchmark summaries was copied to `baselines/phase3/` before substantial changes. No model retraining was performed.

## Implementation reviewed

- `scientia/workflow_v2.py`: bounded LangGraph evidence, catalog target matching, hypotheses, screening, one real critic revision, optional Phase 3 virtual laboratory.
- `scientia/retrieval.py`: cached PubMed and ChEMBL calls, but no cache-staleness indicator in evidence records and a corrupt offline cache could throw an unclassified JSON error.
- `scientia/analysis.py`: optional qwen3:4b structured output; PMID existence was checked, but interpretation support was not and source excerpts could be paired with unsupported generated interpretations.
- `scientia/targets.py`: verified ChEMBL human target identity but only for seven configured target seeds.
- `scientia/api.py` and `scientia/schemas.py`: compatible v1.0 routes and optional Phase 3 fields; no plan, trace, memory, or review endpoint.
- `scientia/reliability.py`, `scientia/docking.py`, `scientia/admet_model.py`: measured Phase 3 computational validation artifacts; preserved in Phase 4.

The installed local Ollama models are `qwen3:4b` and `bge-m3:latest`; both remain optional. Windows 11, Python 3.12.10, eight logical CPUs, approximately 15.85 GiB RAM, and Quadro M1200 4 GiB were previously recorded. Phase 4 prioritizes evidence grounding, explicit decisions, and reproducible state over new model training.
