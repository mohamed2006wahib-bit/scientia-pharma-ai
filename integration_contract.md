# Integration contract v1.0

Base URL: `http://127.0.0.1:8001`. Responses are JSON. OpenAPI: `/openapi.json`; interactive docs: `/docs`.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Process health |
| GET | `/api/v1/capabilities` | Available features |
| POST | `/api/v1/research` | Queue research; body `{"disease":"Alzheimer's disease"}`; returns 202 and `research_id` |
| GET | `/api/v1/research/{id}` or `/status` | Job status |
| GET | `/api/v1/research/{id}/results` | Full report after completion |
| GET | `/api/v1/research/{id}/hypotheses` | Hypotheses |
| GET | `/api/v1/research/{id}/candidates` | Candidate array |
| POST | `/api/v1/screening` | Body `{"target_id":"CHEMBL220","smiles":["CCO"]}` |
| GET | `/api/v1/models` | Available target IDs |
| GET | `/api/v1/models/{id}/metrics` | Saved evaluation report |
| GET | `/api/v1/virtual-lab/capabilities` | Module availability, methods, and blockers |
| POST | `/api/v1/virtual-lab/evaluate` | One bounded molecule evaluation; body `{"target_id":"CHEMBL220","smiles":"CCO","run_docking":false,"run_admet":false}` |

Phase 2 keeps these paths and all v1 required response fields. For the versioned AChE model, use `GET /api/v1/models/CHEMBL220_v2/metrics`. `POST /api/v1/screening` accepts optional `"model_version":"v2"`; omission retains Phase 1 inference behavior. Research jobs use the validated Phase 2 model when AChE is selected.

`results` contains `schema_version`, `research_id`, `disease`, `status`, `research_summary`, `scientific_evidence`, `biological_targets`, `hypotheses`, `dataset_statistics`, `model_metrics`, `compound_candidates`, `research_iterations`, `optimization_inputs`, `uncertainties`, `limitations`, `sources`, `generated_at`, and `llm_analysis`. A real example is written to `outputs/{id}.json` by the demo. Empty arrays or objects mean unavailable data; unavailable scalar values are JSON null.

Statuses: `queued`, `retrieving_evidence`, `identifying_targets`, `generating_hypotheses`, `retrieving_compounds`, `training_model`, `screening`, `evaluating`, `completed`, `partially_completed`, `failed`. Each workflow stage updates the SQLite job status.

Candidate `experimental_pic50` is a ChEMBL IC50-derived value when present; `predicted_pic50` is a model prediction. pIC50 = 9 − log10(IC50 in nM). `tree_spread_pic50` is uncalibrated standard deviation across trees. `max_training_tanimoto` ranges 0–1 and is based on 1024-bit radius-2 Morgan fingerprints. `applicability_domain` uses a 0.35 similarity threshold. `preliminary_screening` contains rule-based property filters, not measured ADMET. `preliminary_ranking_score` is `predicted_pic50 − 0.5 × Lipinski violations − 1 if outside the domain`; its components are exposed.
`screening_status` distinguishes `previously_measured` from `no_target_activity_in_retrieved_dataset`. The latter is a limited dataset statement, not a global proof of absent measurements. `llm_analysis` is optional; its claims are model-generated and PMID-linked but require human content review.

Phase 2 adds optional top-level `dataset_version` and `model_version`. Candidate additions are `dataset_membership` (`training`, `evaluation`, or `neither`), `prediction_uncertainty`, and `reliability_warnings`. `prediction_uncertainty.half_width_pic50` is the 90th percentile of absolute residuals from three-fold scaffold-group cross-validation. `lower_pic50` and `upper_pic50` are prediction ± that empirical half-width. `heldout_coverage` is observed coverage on a separate 902-molecule scaffold holdout; `calibrated_probability` is null. This envelope is not a probability of efficacy or a formally calibrated clinical interval. `max_training_tanimoto < 0.35` marks outside-domain predictions.

`biological_targets` now includes ChEMBL-verified human single-protein metadata and UniProt accession where available. Each hypothesis preserves prior fields and adds `scientific_question`, `biological_mechanism`, `contradictory_evidence`, `assumptions`, `uncertainty`, `limitations`, and `research_priority`. `research_iterations` records trigger, decision, reason, additional evidence count, hypothesis change, and remaining limits. The Phase 2 Alzheimer result has a genuine reliability-triggered screening revision. For targets without an installed validated model, status is `partially_completed`, candidates are empty, and `dataset_statistics.raw_ic50_count_available` is an availability count rather than a cleaned dataset size.

`optimization_inputs.candidate_metrics` exposes predictions, tree spread, Lipinski violations, and applicability domain for the external optimizer. The external backend should poll status until terminal, then fetch results. It should retain evidence links and source types and must not interpret candidate rank as validated efficacy.

Phase 2 optimization inputs additionally include empirical uncertainty half-width, maximum training similarity, and dataset membership. The external optimizer should treat out-of-domain and training-set entries as constrained or flagged inputs; the AI service does not perform final experiment selection.

Errors: 422 invalid request body; 404 unknown research or model; 409 result not ready; 500 only for unexpected server failures. A failed research job records its error string in the status endpoint.

## Phase 3 additive fields

`schema_version` remains `1.0`; existing required fields and paths remain. `/api/v1/capabilities` retains its original keys and adds `virtual_lab`. The original boolean `docking` reflects whether the local Vina executable, Meeko preparation package, and saved 4EY7 reference redocking benchmark are available. Clients should request `/api/v1/virtual-lab/capabilities` for per-module detail.

`/api/v1/virtual-lab/evaluate` returns `modules` with `molecular_intelligence`, `molecular_properties`, `qsar`, `chemical_similarity`, `scientific_reliability`, `admet_pretrained`, `docking`, and `multi_model_evaluation` objects. Each has a `status` of `completed`, `failed`, `skipped`, or `unsupported`; numeric unavailable values are JSON null. `run_docking` and `run_admet` default to false. A true `run_docking` runs bounded AChE docking only when the validated local engine is present; a true `run_admet` runs the isolated ADMET-AI model. Unsupported target IDs receive explicit `unsupported` QSAR and docking results. Invalid SMILES returns HTTP 422. Property values are calculated RDKit descriptors, not ADMET measurements.

Research results add optional `virtual_lab_capabilities` and `module_execution`. Candidates add optional `virtual_lab` and `scientific_evaluation`. `scientific_evaluation.components` keeps QSAR pIC50, maximum training Tanimoto, uncertainty half width, Vina score, and ADMET endpoints as separately typed metrics. `abstain_from_qsar_prioritization=true` means the QSAR estimate is unavailable or outside the heuristic similarity domain. `missing_data` and `limitations` explain absent evidence. The existing `preliminary_ranking_score` remains for backward compatibility; it must not be read as a probability or validated final ranking. Phase 3 extends `optimization_inputs.candidate_metrics` with abstention and nullable docking/ADMET values. Null means unavailable, skipped, or failed; inspect per-module status for the distinction. ADMET endpoint records have `endpoint_name`, `category`, `model_name`, `model_version`, `predicted_value`, `units`, `task_type`, `prediction_type`, `source`, `applicability_domain`, and `limitations`.

The deployed v2 `prediction_uncertainty` half width continues to describe its historical scaffold-group CV residual envelope. `outputs/phase3/qsar_validation.json` contains a separate training-only chemical-cluster/split-calibration study. Its fold-specific intervals are **not** the deployed model's calibrated intervals. The saved 902-molecule holdout was already inspected, and its Phase 3 similarity slices are diagnostic. Neither Vina score nor ADMET model output should be equated with measured binding or human clinical outcomes.

## Phase 4 additive contract

`schema_version` stays `1.0` and all earlier required fields and endpoints remain. Research request disease text is trimmed and checked for blank or excluded objectives (422). Existing screening defaults and versioned AChE behavior are unchanged.

| Method | Path | Response |
| --- | --- | --- |
| POST | `/api/v1/research-plan` | Capability-aware plan without starting a job |
| GET | `/api/v1/research-history` | Recent local session summaries, newest first |
| GET | `/api/v1/research/{id}/plan` | Saved plan after result is ready; 409 beforehand |
| GET | `/api/v1/research/{id}/execution-history` | Ordered persistent agent events |
| GET | `/api/v1/research/{id}/memory` | Session, version compatibility, result path, and review state |
| GET | `/api/v1/research/{id}/review` | Current review state |
| POST | `/api/v1/research/{id}/review` | Body `{"decision":"approved"}`; requires `X-Review-Token` and configured `SCIENTIA_REVIEW_TOKEN` |

Review decisions are `approved`, `rejected`, or `needs_revision`. A missing server token returns 503; a wrong or missing request token returns 403; invalid decision returns 422. Review is `pending` on creation. Result GET overlays the current review state, while the saved JSON retains the state at run completion. Read routes are not authenticated in this local service.

Research results add optional `research_plan`, `evidence_quality_assessment`, `target_discovery`, `hypothesis_verification`, `capability_assessment`, `controller_decision`, `scientific_critic`, `agent_execution_history`, and `human_review_status`. Evidence records can include `retrieval_provenance` with UTC retrieval time, age, staleness, and offline-mode flag. `target_discovery` reports Open Targets disease associations separately from `biological_targets`; its scores are not measured drug effects and its entries do not gain a QSAR model. Agent events include node, timestamps, input/output references, validation and decision, errors, runtime, iteration, and relevant snapshots. New terminal job status `interrupted` means the process restarted before completion; the service does not auto-resume it.

All computational findings remain research signals. Exact abstract quote checks establish excerpt provenance, not correctness of a generated interpretation. Human review and independent experimental validation are required before scientific action.

## Release candidate integration handoff

Base URL defaults to `http://127.0.0.1:8001`; version is `/api/v1`, report `schema_version` remains `1.0`. The actual route and schema export is `openapi.json`; the 20-method Postman collection and `API_REFERENCE.md` give request examples. POST `/api/v1/research` with `{"disease":"Alzheimer's disease"}`, save the 202 `research_id`, poll `/status` every 1–3 seconds until `completed`, `partially_completed`, `failed`, or `interrupted`, then fetch `/execution-history` and `/results`. Use a client HTTP timeout of about 30 seconds for ordinary requests and a separate overall job deadline above the configured research runtime (default 600 seconds). Research submission is asynchronous; an HTTP 202 is not a completed research result. A 409 result response means the job is still running.

Display `scientific_evidence` by PMID/URL, show hypothesis verification status, label `experimental_pic50` as ChEMBL-derived measurement, `predicted_pic50`/ADMET/Vina as computational predictions, RDKit descriptors as calculated, and screening/ranking filters as heuristics. Preserve `limitations`, `uncertainties`, and `human_review_status`. `partially_completed` is a valid report with empty candidates when target models are unsupported. Detect optional ADMET/docking status using `/api/v1/virtual-lab/capabilities`, not merely null result values. Review writes require a configured server token and `X-Review-Token` from the trusted backend; never send that credential to a browser client.

`optimization_inputs` now includes additive `schema_version: "1.0"`, selected target ID, model/dataset versions, scientific status, and limitations. Each `candidate_metrics` item retains prior keys and adds nullable `experimental_pic50`, `experimental_value_source`, `prediction_source_type`, `calculated_descriptors`, `heuristic_ranking_score`, and `reliability_warnings`. The external OR engine should reject unknown versions, keep nulls unavailable, constrain outside-domain predictions, and independently define objectives and decision rules. SCIENTIA does not implement or run the OR engine. An actual reduced result excerpt is in `examples/api_response_excerpt.json`; full output with licensed abstract text stays local. Error responses and optional fields are in `API_REFERENCE.md` and generated OpenAPI.
