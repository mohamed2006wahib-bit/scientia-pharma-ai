# SCIENTIA AI delivery report — 2026-12-01

## Delivered

- Independent FastAPI service with versioned endpoints, OpenAPI, input validation, background research jobs, SQLite status persistence, and a Pydantic results schema.
- Live PubMed abstract and ChEMBL IC50 retrieval with dated raw caches and offline reuse.
- Alzheimer-focused, evidence-linked target and hypothesis workflow in LangGraph with bounded retry routing and a critic that flags missing evidence and poor model fit.
- RDKit standardization, descriptors, Morgan fingerprints, molecular property heuristics, duplicate consolidation, pIC50 normalization, and a cleaned dataset file.
- Scaffold group split, internal group validation, dummy baseline, random forest and extra trees comparison, saved model and metrics, prediction spread, similarity domain, and transparent screening scores.
- An actual demonstration report, integration contract, setup instructions, and seven passing automated tests.

## Actual demonstration

Selected target: acetylcholinesterase (`CHEMBL220`). PubMed abstracts: 20. ChEMBL IC50 rows retrieved: 1,000. After filtering for human binding assays and exact nM values: 886 accepted measurements, 648 unique usable molecules, 267 distinct scaffolds. Test split: 472 train, 176 held-out molecules, disjoint by scaffold. Selected model: random forest. Held-out test MAE 0.901 pIC50, RMSE 1.219 pIC50, R² 0.309, Spearman 0.548. Screened entries: 50 previously measured ChEMBL compounds and 100 exploratory library compounds without target activity in the retrieved sample. None is presented as a proven drug.

The final result is `outputs/f177e1ee-c035-4926-aea8-ad84bb5f1769.json`, validated against the v1.0 Pydantic schema. Cleaned data: `data/processed/CHEMBL220_ic50.json`. Model files: `models/artifacts/CHEMBL220.joblib` and `CHEMBL220.json`. Raw API caches are in `data/cache/` with retrieval timestamps.

## Partially completed or missing

- Target identification uses a curated Alzheimer target dictionary and abstract term matching; broad disease independence, reliable target resolution, and contradiction analysis need further work.
- Optional local Ollama synthesis is implemented with PMID checks but did not complete reliably on qwen3:4b in this environment. It is disabled by default. The production workflow uses deterministic hypotheses.
- No calibrated uncertainty, verified structural alerts, PubChem enrichment, full-text evidence, persistent vector store, docking, measured ADMET, or resumable in-flight jobs.
- The exploratory molecule library is a reproducible slice of ChEMBL, not a target-directed virtual library. A compound with no activity in the retrieved 1,000 rows may have measurements elsewhere.

## Test results

`python -m pytest tests -q`: 7 passed in 5.62 seconds. Live POST/poll/GET integration completed via the FastAPI service before the final assay filter. A cache-only end-to-end demonstration completed after the filter. See `TEST_REPORT.md` for coverage and gaps.

## Run and integrate

```powershell
python -m pip install -r requirements.txt
python -m pytest tests -q
python -m scripts.demo
python -m uvicorn main:app --host 127.0.0.1 --port 8001
```

If using this workspace's `.deps` installation, set `$env:PYTHONPATH = (Get-Location).Path + ';' + (Resolve-Path .deps).Path` first. Set `SCIENTIA_OFFLINE=1` to repeat from cache. The external backend should POST `/api/v1/research`, poll `/api/v1/research/{id}/status`, then fetch `/results` and pass `optimization_inputs.candidate_metrics` to its own optimizer. API field definitions and error semantics are in `integration_contract.md`.

Next work should prioritize human review of evidence and assay comparability, target identifier verification, a better target-directed screening library, and model calibration before any experimental prioritization.
