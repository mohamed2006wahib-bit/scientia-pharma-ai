# Final release audit — 2026-12-01

## Baseline verification

The deployed Phase 2 `CHEMBL220_v2.joblib` and preserved Phase 2 copy both hash to SHA-256 `DCF8282C80A7268419FFC3169FFA63D52F9DAB2E6C92F3D0969883E08B0A7500`. No retraining occurred. `CHEMBL220_v2.json` reports 3,613 training and 902 holdout molecules, holdout MAE 0.68279 pIC50 and R² 0.51042. `outputs/phase3/qsar_validation.json` reports training-only cluster MAE 0.79205, R² 0.29409, coverage 0.89123, and mean interval width 3.28887. `outputs/phase3/docking_benchmark.json` reports a passed 4EY7 redock and 0.38293 Å best pose RMSD; `outputs/phase3/admet_benchmark.json` records seven endpoint functional inference. These are historical computational validation outputs, not current-machine experimental measurements.

The 43 Phase 4 tests passed before release work. Phase 5's fresh Python 3.12 environment installed exact core requirements and passed 43 tests before final additions; the final expanded suite is recorded in `outputs/phase5/pytest_final.log`. Model, processed dataset, split, optional directories, local caches, source, API, SQLite memory, scripts, reports, and Git status were inspected.

## Findings and resolution

| Finding | Release action |
| --- | --- |
| Core requirements used version ranges | Exact tested versions in `requirements.txt`; optional packages separated. |
| Core data/model/cache/output paths fixed to checkout | Configurable `SCIENTIA_*_DIR` paths with repository-relative defaults. |
| Optional module code referenced `.deps` and fixed directories | Uses configurable Vina, Meeko, and ADMET paths; unavailable when absent or explicitly disabled. |
| No setup/start/check scripts | Added PowerShell scripts and Python prerequisite checker. |
| No exported OpenAPI/Postman | Generated from actual FastAPI router; 20 methods. |
| OR handoff lacked explicit version/measurement typing | Added `optimization_inputs.schema_version` and additive provenance/type fields. |
| Raw PubMed cache and full reports contain possible copyrighted abstracts | Excluded from distributable ZIP; actual excerpt without abstracts and local replay included. |
| Optional binary and validation artifact are machine-specific | Excluded from core ZIP; official retrieval and local validation documented. |
| Local API read routes unauthenticated; process-local jobs | Bound to loopback by default; external backend must provide authorization and durable orchestration. |
| Git branch had no commits and all files were untracked | A local release commit is prepared after package/test verification; no remote is configured. |

No evidence of hardcoded personal absolute paths was found in the active `scientia` package. Historical scripts and reports may contain machine-specific execution instructions; the new setup path is authoritative. The old optional benchmark results cannot establish accuracy on a new machine. Raw caches, SQLite databases, virtual environments, bytecode, optional third-party installations, and the Windows binary are excluded from the core release. See `THIRD_PARTY_DATA.md` and `KNOWN_LIMITATIONS.md`.
