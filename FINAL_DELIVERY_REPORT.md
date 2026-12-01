# SCIENTIA AI v1.0.0-rc1 — final delivery

## Release classification

**READY WITH DOCUMENTED LIMITATIONS** for integration with a trusted external backend. The model, data, core startup, API, three cached source-workspace workflows, partial-result handling, regression suite, and extracted-package replay have been verified. Fresh offline research in the redistributed ZIP is unavailable without an authorized PubMed/ChEMBL cache because raw abstract text is excluded for rights reasons. The release is not a clinically or experimentally validated drug-discovery system.

## Delivered functionality

The release contains PubMed/ChEMBL evidence retrieval, evidence validation and provenance, bounded Open Targets association lookup, research planning, hypothesis verification, a LangGraph controller and critic, local research memory and human review state, the preserved AChE QSAR model, RDKit properties, empirical uncertainty and domain flags, typed scientific evaluation, FastAPI v1 endpoints, and a versioned OR handoff. Optional isolated ADMET-AI, Vina docking, and local Ollama remain explicitly capability-gated. The external backend, frontend, and OR optimizer are outside this repository.

The v2 model SHA-256 is `DCF8282C80A7268419FFC3169FFA63D52F9DAB2E6C92F3D0969883E08B0A7500`. It matches the preserved Phase 2 copy. Saved holdout MAE is 0.683 pIC50 and R² 0.510; Phase 3 cluster MAE is 0.792 and R² 0.294. Reference docking and seven-endpoint ADMET results are previous functional computational tests, not prospective efficacy or safety validation.

## Actual final results

| Check | Observed result |
| --- | --- |
| Source-workspace regression suite | 48 passed in 13.11 s |
| Extracted package core suite | 42 passed, 6 intentional fixture/optional skips in 19.67 s |
| Clean Python 3.12 install | Pinned core dependencies installed; model hash and dataset/split verified |
| Clean-core API | 26 HTTP route/error checks passed; one Alzheimer’s research job completed |
| Concurrent requests | Two quick partial jobs accepted (0.01/0.03 s); concurrent health 2.23 ms |
| Extracted package startup/API | `start.ps1` launched; health, capabilities, OpenAPI, metrics, plan, screening returned 200 |
| Extracted offline demo | Saved-result replay succeeded; real offline research without raw cache failed explicitly |
| Extracted fresh online research | Parkinson’s partial: 20 papers, zero candidates, 9.56 s; Alzheimer’s completed: 20 papers, 107 candidates, one revision, 32.11 s |
| Scientific integrity script | Three scenarios passed identifier/type/status checks; semantic review remains human work |

The final source-workspace scenario runtimes were 24.66 s for Alzheimer’s (20 papers, 107 candidates, one revision), 0.27 s for Parkinson’s, and 0.22 s for diabetes, with 246.68 MB cumulative peak process working set. The latter two were warm-cache partial reports with zero unsupported predictions. Clean-core HTTP startup was 5.51 s; health 1.65 ms, plan 2.20 ms, and one v2 screening request 1,521.2 ms. Optional module result files were reused in Phase 5, so these are cached-workflow timings. Three historical live local LLM calls averaged 57.5 s and remain disabled by default. See `PERFORMANCE_REPORT.md`.

## Installation, startup, and demo

Tested: Windows 11, Python 3.12.10, eight logical CPUs, about 15.85 GiB RAM. Linux is untested. In PowerShell at the extracted ZIP root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
.\check_environment.ps1
.\run_tests.ps1
.\start.ps1
```

The default API is `http://127.0.0.1:8001`; docs are at `/docs`. For the documented offline presentation, run `./run_demo.ps1` to replay saved actual excerpts. In the original authorized workspace, `./run_demo.ps1 -Mode recompute` performs a new cached computation. The clean package requires online retrieval or an authorized complete cache for fresh research.

## Package and handoff

The curated package is `release/SCIENTIA-AI-v1.0.0-rc1.zip`; its final verified size is 7,263,115 bytes (about 6.93 MiB) and ZIP SHA-256 is `AB9A9F7111D4008F8F150A0EC47BBABC6829E1B8972EEE68B1DC7188124125B0` (also recorded in `release/package_info.json`). `RELEASE_MANIFEST.json` lists included files, sizes, and SHA-256 checksums. The package includes source, exact dependencies, setup/start/test/demo scripts, required model and processed data, generated OpenAPI, Postman collection, scientific reports, actual reduced response examples, and test logs. It excludes virtual environments, SQLite, bytecode, duplicate baselines, optional binaries/packages, and raw abstract caches. `THIRD_PARTY_DATA.md` documents ChEMBL data attribution and redistribution boundaries.

The receiving backend developer should follow `BACKEND_HANDOFF.md`, use HTTP only, poll status, display evidence and limitations, and pass `optimization_inputs.schema_version: "1.0"` with nullable values and provenance to a separate OR engine. The backend must own user authorization, token storage, retries, and access control. The local repository has no configured Git remote; a local release commit is prepared, but no push or publication is authorized. Exact sharing commands are in `RELEASE_NOTES.md`.

## Remaining limitations and blockers

The release ZIP cannot recompute fresh research offline without a separately authorized literature cache. Optional ADMET and Vina environments require new-machine installation and validation. Linux remains untested. PubMed evidence is abstract-level and interpretation requires expert review. Open Targets associations do not establish therapeutic validity. The local API has unauthenticated read routes and process-local background jobs, so it should remain bound to loopback behind a trusted backend. No human has approved the scientific conclusions. These conditions are in `KNOWN_LIMITATIONS.md` and do not convert computational signals into experimental or clinical results.
