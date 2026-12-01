# Progress

- 2026-12-01: Inspected empty workspace. Python 3.12.10, 8 logical CPUs, 15.85 GiB RAM, NVIDIA Quadro M1200 (4 GB). Installed FastAPI, LangGraph, RDKit, HTTPX, and Pytest in `.deps` with network permission.
- Implemented live PubMed and ChEMBL retrieval, dated raw caches, molecule cleaning, scaffold-split QSAR, property heuristics, screening, LangGraph workflow, SQLite job tracking, and FastAPI endpoints.
- Live Alzheimer's retrieval: 20 PubMed abstracts and 1,000 ChEMBL220 IC50 rows. After binding-assay and human-organism filtering, 886 accepted measurements and 648 unique molecules remained. The final random forest held-out scaffold test was MAE 0.901 pIC50, RMSE 1.219, R² 0.309, Spearman 0.548. Screening generated 50 known measured and 100 exploratory library entries. Results and cleaned data were saved locally.
- Cache-only rerun with `SCIENTIA_OFFLINE=1`: completed successfully.
- Automated tests: 7 passed in 5.62 seconds on final code. Live HTTP integration check before the final assay filter: POST research returned 202; polling reached completed; GET results returned 20 papers and 150 candidates. Health and model-list endpoints returned HTTP 200.
- Added TF-IDF abstract retrieval and an optional local Ollama adapter. A qwen3:4b live attempt timed out with the larger prompt; the reduced prompt returned malformed JSON after 137 seconds. It remains disabled by default and reports failures as unavailable.
- Final cache-only run after assay filtering: `f177e1ee-c035-4926-aea8-ad84bb5f1769`, 20 papers, 150 candidates (50 previously measured, 100 exploratory).

## Phase 2 — 2026-12-01

- Audited all Phase 1 source and documentation, preserved Phase 1 artifacts in `baselines/phase1/`, reproduced 7 tests and the 648-molecule baseline metrics.
- Found and fixed a ChEMBL pagination bug that replayed pages. Corrected retrieval: 10,079 unique AChE activity IDs; 2,398 binding assay records.
- Built strict direct-target human binding IC50 dataset: 5,027 accepted measurements, 4,515 unique molecules, 2,000 scaffolds. Dataset version `CHEMBL220-IC50-direct-1affe215032b`.
- Froze a new scaffold holdout excluding Phase 1 scaffolds (3,613 train / 902 test), then compared 11 feature/model configurations with three-fold group validation. Selected Extra Trees plus Morgan fingerprints/descriptors. Test MAE 0.683 pIC50, RMSE 0.932, R² 0.510, Spearman 0.676; model comparison took 277.2 seconds.
- Evaluated the frozen Phase 1 model on the same new holdout: MAE 1.088, R² -0.031. Audited near-duplicate similarity and lower-similarity test performance without changing the split.
- Added versioned candidate reliability fields, measured/training/evaluation membership, structure deduplication, a finite configurable target catalog with ChEMBL verification, hybrid optional BGE retrieval, and repaired optional Ollama structured output.
- Observed a real LangGraph screening revision from 61/100 outside-domain exploratory predictions to 57 retained in-domain entries. Cross-disease discovery returned partial reports without fabricated models for Parkinson’s and type 2 diabetes.
- Cache-only workflow benchmark: 21.14 seconds, 247.23 MB peak working set. Live Phase 2 HTTP POST/poll/results and versioned screening passed. Final automated suite: 20 passed in 7.34 seconds.

## Phase 3 — 2026-12-01

- Verified 20 Phase 2 tests and preserved the v2 model, dataset, split, and similarity audit in `baselines/phase2/` with hashes.
- Ran training-only chemical-cluster validation of the existing selected model configuration: 3,613 out-of-fold rows, MAE 0.792, R² 0.294; low-similarity MAE 0.981. Separate calibration produced 0.891 empirical coverage and mean full interval width 3.289 pIC50. Kept the deployed v2 model unchanged.
- Resolved the Windows Vina source-build Boost blocker with the official precompiled v1.2.7 executable. Prepared public 4EY7 human AChE/donepezil and passed reference redocking at 0.383 Å top-pose RMSD; integrated bounded candidate docking.
- Installed ADMET-AI 2.0.1 in an isolated environment and ran real CPU inference for seven documented endpoints. Integrated a bounded three-molecule batch with model provenance and no human-outcome claim.
- Added independent virtual lab capabilities, explicit module statuses, transparent scientific evaluation, abstention, optional API routes, and backward-compatible report fields.
- Completed an offline Alzheimer run with 20 papers, 107 candidates, one revision, three docked candidates, and three seven-endpoint ADMET results; first run 123.57 seconds, 283.56 MB peak process working set. A cached rerun with complete module records took 25.62 seconds, 283.24 MB peak. A Parkinson's partial run returned no fabricated candidates.
- Real HTTP verification passed health, capabilities, virtual lab, POST/poll/results, and preserved versioned screening. Final regression suite: 29 passed in 13.55 seconds; log in `outputs/phase3/pytest_phase3.log`.

## Phase 4 — 2026-12-01

- Audited Phase 3: 29 tests passed before edits. Verified and preserved the Phase 2 v2 model hash, and archived Phase 3 source and benchmark summaries.
- Added bounded research planning, validated PubMed metadata/excerpts and cache provenance, supplementary negative-result retrieval, Open Targets top-five associations, hypothesis verification, capability-aware abstention, scientific critic, and persistent session/agent memory with pending review.
- Ran 36 synthetic validator guardrail cases (36 expected outcomes) and three actual local `qwen3:4b` calls. Excerpts passed PMID and exact-text validation; interpretations remain unverified. LLM remains off by default.
- Completed three offline cached scenarios. Alzheimer’s: 20 papers, 107 candidates, one revision, 17 events, all existing bounded Phase 3 modules executed. Parkinson’s and diabetes: 20 papers each, 14 events each, zero candidates because target-specific models are unavailable. Open Targets returned five associations per disease.
- Final automated suite: **43 passed in 11.78 seconds**. Real loopback HTTP POST/poll/results, plan, history, memory, review state, legacy v2 screening, and validation/error responses passed; logs and JSON artifacts are in `outputs/phase4/`.

## Phase 5 — 2026-12-01

- Inspected source, model/data artifacts, optional scientific environments, caches, reports, API, tests, configuration, and empty Git history. Verified the v2 model hash remains `DCF8282C80A7268419FFC3169FFA63D52F9DAB2E6C92F3D0969883E08B0A7500`.
- Pinned tested Python 3.12 core versions, split optional requirements, added configurable repository-relative data/model/cache/output and optional-module paths, and created PowerShell setup, check, start, test, and demo scripts.
- Installed exact core requirements in a new isolated environment. The final source suite passed **48 tests in 13.11 seconds**. Three fresh cached Phase 5 scenarios completed: Alzheimer’s 107 candidates/one revision/24.66 seconds; Parkinson’s and diabetes partial with zero candidates.
- Exported OpenAPI and a 20-method Postman collection from the actual router. The clean-core loopback HTTP run passed 26 route checks, one completed Alzheimer’s request, explicit optional-module absence, and two concurrent partial submissions; startup 5.51 seconds.
- Created actual reduced response excerpts, an explicitly labeled saved-result offline replay, architecture/integration/install/API/troubleshooting documentation, and a curated preliminary ZIP. The preliminary archive passed 129 per-file SHA-256 checks. Extracted-package setup and final packaging verification are in progress.
- The exact final ZIP passed 132 per-file SHA-256 checks and measured 7,259,461 bytes before the documentation refresh. A separate extraction installed and started successfully, replayed the saved demo, and returned 42 passed/6 expected skips in 19.67 seconds. Core HTTP health, model metrics, planning, and screening returned 200; optional modules were unavailable as expected.
- From that extraction with fresh public retrieval, Parkinson’s returned a partial 20-paper/zero-candidate report in 9.56 seconds and Alzheimer’s completed with 20 papers, 107 candidates, and one revision in 32.11 seconds. The final release manifest includes these actual summaries; offline replay remains the copyright-aware packaged demo.
