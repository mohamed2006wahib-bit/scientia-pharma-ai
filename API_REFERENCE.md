# HTTP API reference v1

Base URL is `http://127.0.0.1:8001` unless overridden. The generated `openapi.json` and `SCIENTIA.postman_collection.json` were exported from the actual FastAPI router (20 methods). `/docs` serves interactive OpenAPI. Content type is JSON.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Health and schema version |
| GET | `/api/v1/capabilities` | Core and optional capability summary |
| GET | `/api/v1/virtual-lab/capabilities` | Per-module availability and reasons |
| POST | `/api/v1/virtual-lab/evaluate` | One molecule; optional ADMET/docking flags default false |
| POST | `/api/v1/research` | Queue disease research; returns 202 and ID |
| POST | `/api/v1/research-plan` | Plan without queueing |
| GET | `/api/v1/research-history` | Recent session summaries |
| GET | `/api/v1/research/{research_id}` | Job status alias |
| GET | `/api/v1/research/{research_id}/status` | Job status |
| GET | `/api/v1/research/{research_id}/results` | Full completed/partial report |
| GET | `/api/v1/research/{research_id}/plan` | Saved plan |
| GET | `/api/v1/research/{research_id}/hypotheses` | Hypotheses |
| GET | `/api/v1/research/{research_id}/candidates` | Candidate array |
| GET | `/api/v1/research/{research_id}/execution-history` | Ordered agent events |
| GET | `/api/v1/research/{research_id}/memory` | Session metadata and version compatibility |
| GET | `/api/v1/research/{research_id}/review` | Review status |
| POST | `/api/v1/research/{research_id}/review` | Token-protected review decision |
| GET | `/api/v1/models` | Model IDs |
| GET | `/api/v1/models/{model_id}/metrics` | Saved model metadata and evaluation |
| POST | `/api/v1/screening` | Existing targeted screening; optional v2 |

`POST /api/v1/research` and `/research-plan`: `{"disease":"Alzheimer's disease"}`. `POST /api/v1/screening`: `{"target_id":"CHEMBL220","model_version":"v2","smiles":["CCO"]}`. `POST /api/v1/virtual-lab/evaluate`: `{"target_id":"CHEMBL220","smiles":"CCO","run_admet":false,"run_docking":false}`. `POST /review`: `{"decision":"needs_revision"}` with `X-Review-Token`. Research IDs are opaque UUIDs.

Terminal job statuses are `completed`, `partially_completed`, `failed`, and `interrupted`. Poll `/status` every 1–3 seconds, with an application-level timeout above the configured research budget; then fetch `/results` for complete or partial jobs. A result requested before completion returns 409. Unknown IDs return 404; invalid requests 422; missing review configuration 503; invalid review token 403. Errors contain FastAPI `detail`. Read endpoints are unauthenticated in this local service. The external backend should restrict network exposure and own user authorization.

The complete response shape is the generated OpenAPI schema. An actual reduced response is in `examples/api_response_excerpt.json`, with abstracts omitted for redistribution. `optimization_inputs` is versioned `1.0`; candidate metric types and limitations are documented in `integration_contract.md` and `BACKEND_HANDOFF.md`. Null means unavailable, skipped, or failed only after inspecting module status. No value represents clinical efficacy.
