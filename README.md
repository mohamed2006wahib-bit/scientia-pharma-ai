# SCIENTIA AI

**Release candidate:** `SCIENTIA-AI-v1.0.0-rc1`. For a new developer, start with [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md), [BACKEND_HANDOFF.md](BACKEND_HANDOFF.md), and [API_REFERENCE.md](API_REFERENCE.md). The tested Windows setup uses Python 3.12, `setup.ps1`, `check_environment.ps1`, `run_tests.ps1`, and `start.ps1`. The offline `run_demo.ps1` replays actual saved excerpts; `-Mode recompute` requires authorized complete caches. The Phase 5 status and measured results are in [FINAL_DELIVERY_REPORT.md](FINAL_DELIVERY_REPORT.md).

Independent computational research service. The Phase 2 LangGraph workflow retrieves PubMed abstracts, verifies evidence-matched targets against ChEMBL, uses a versioned AChE IC50 model when available, revises unreliable screening sets, and returns structured results. Predictions and property filters are research signals, not safety or efficacy claims.

## Setup (Python 3.12)

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
.\check_environment.ps1
.\run_tests.ps1
.\run_demo.ps1
.\start.ps1
```

The scripts create and use an isolated `.venv`; API documentation is at `http://127.0.0.1:8001/docs`. `run_demo.ps1` replays saved actual excerpts offline. A real cached recomputation requires `-Mode recompute` and a complete authorized cache. The historical `.deps` directory belongs to the original development workspace and is not required in the release package.

Research jobs use a SQLite status table and JSON outputs in `outputs/`. Raw HTTP API payloads are cached with retrieval timestamps in `data/cache/`. To repeat a demonstration offline, keep the cache, set `SCIENTIA_OFFLINE=1`, and use the same queries. The full ChEMBL data are in `data/raw/`, cleaned versioned data and the frozen scaffold split in `data/processed/`, and model artifacts in `models/artifacts/`.

Optional environment settings are listed in `.env.example`. No paid provider or credential is required. The workflow uses deterministic, source-linked hypothesis templates. Set `SCIENTIA_OLLAMA_MODEL=qwen3:4b` to enable local abstract synthesis with checked PMIDs; set `SCIENTIA_EMBED_MODEL=bge-m3:latest` to enable hybrid TF-IDF and embedding retrieval. Both models must already be installed in Ollama. LLM interpretations remain unverified and separate from numerical results.

## Rebuild the Phase 2 model

These historical rebuild commands require raw ChEMBL inputs that are not bundled in the release ZIP. `freeze_holdout` creates an immutable manifest and is intended only for a fresh dataset build; this workspace already contains the frozen split. Rebuilding is unnecessary for integration.

```powershell
python -m scripts.fetch_data
python -m scripts.build_dataset
python -m scripts.quality_analysis
python -m scripts.freeze_holdout
python -m scripts.phase2_models
python -m scripts.compare_baseline
python -m scripts.near_duplicate_audit
```

The model comparison took 277 seconds on this 8-thread machine. Run `python -m scripts.cross_disease_demo` to inspect Parkinson’s and type 2 diabetes target discovery; those targets currently return partial reports without QSAR predictions. The API keeps Phase 1 screening as its default; pass `"model_version":"v2"` to `/api/v1/screening` for the expanded AChE model. Research jobs use the expanded model automatically when AChE is selected.

## Phase 3 virtual laboratory

Phase 3 preserves the Phase 2 model and its split in `baselines/phase2/`. Training-only chemical-cluster validation, separately calibrated intervals, and similarity slices are in `QSAR_GENERALIZATION_REPORT.md` and `UNCERTAINTY_VALIDATION_REPORT.md`. The saved model remains v2; the harder cluster validation was not used to retune it.

Optional scientific modules live outside `.deps`. The official AutoDock Vina v1.2.7 Windows executable is at `tools/docking/vina_1.2.7_win.exe`; Meeko 0.8.0 and Gemmi 0.7.5 were installed into `.phase3_docking`. The reference AChE/donepezil structure is under `data/structures`, with a passed one-ligand redocking benchmark in `outputs/phase3/docking_benchmark.json`. To recreate the optional preparation environment, run `python -m pip install --target .phase3_docking meeko==0.8.0 gemmi==0.7.5 --no-deps` and set `PYTHONPATH` to the repository, `.deps`, and `.phase3_docking` when using the Meeko CLI. The workflow's docking subprocess sets this path itself. Download the matching official Vina binary on other platforms and rerun the reference benchmark before enabling docking.

ADMET-AI 2.0.1 and its dependency stack were installed into `.phase3_admet` with `python -m pip install --target .phase3_admet admet-ai==2.0.1`. A real CPU inference produced seven documented endpoints; see `ADMET_VALIDATION_REPORT.md`. The workflow's ADMET subprocess uses that isolated directory and runs a three-molecule batch. On machines without the optional directories and saved validation artifacts, capability checks mark the modules unavailable. Core research and Phase 1/2 APIs still run.

In the original development workspace, Phase 3 analysis was run with `python -m scripts.phase3_validation`, `python -m scripts.run_redocking` (requires public 4EY7 files and optional docking dependencies), `python -m scripts.validate_admet`, and `python -m scripts.phase3_demo`. Its cached outputs remain under `outputs/phase3/`. The release package carries historical reports and selected aggregate validation data, but the optional environments and raw publication caches must be obtained separately. Run `./run_tests.ps1` for core regressions. `/api/v1/virtual-lab/capabilities` lists module status; `POST /api/v1/virtual-lab/evaluate` accepts a SMILES and optional `run_docking` and `run_admet` booleans. Both default to false for bounded latency. Details are in `integration_contract.md`.

## Phase 4 research agents

Phase 4 extends the LangGraph workflow with a machine-readable plan, PubMed record and quote checks, bounded Open Targets association lookup, hypothesis verification, capability-aware abstention, a scientific critic, persistent SQLite execution events, and pending human review. Open Targets associations are separate from model-backed screening. Only AChE has a validated QSAR model here. The local `qwen3:4b` adapter is optional and off by default; accepted excerpts are verified against retrieved abstracts, while interpretations still need human review.

To inspect a plan without running a job, POST `{"disease":"Alzheimer's disease"}` to `/api/v1/research-plan`. Normal POST `/api/v1/research` preserves its 202 response and saves Phase 4 fields in the result. New read routes expose `/api/v1/research-history` and per-job `/plan`, `/execution-history`, `/memory`, and `/review`. A review write requires `SCIENTIA_REVIEW_TOKEN` on the server and an `X-Review-Token` header; no review is granted automatically. See `integration_contract.md`.

With existing dated caches, run `$env:SCIENTIA_OFFLINE='1'; python -m scripts.phase4_demo` for the three scenarios, and `python -m pytest tests -q` for regressions. `python -m scripts.phase4_llm_eval` runs deterministic guardrail fixtures; the live Ollama subset requires the installed local model and is optional. The executed results and traces are under `outputs/phase4/`; start with `PHASE_4_REPORT.md` for counts, verification, and limitations. The Phase 2 model and Phase 3 validation were preserved, with baseline audits in `PHASE_4_AUDIT.md`.
