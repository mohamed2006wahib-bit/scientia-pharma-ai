# External backend handoff

## Ownership and contract

SCIENTIA is the scientific HTTP service. The receiving backend owns authentication, users, rate limits, durable orchestration, UI state, and the interface to the separate Operations Research (OR) engine. It must not import `scientia.*` modules or read the service SQLite database directly. The API is `schema_version: 1.0`; use `openapi.json` and `integration_contract.md` for exact schemas. The local service assumes a trusted network boundary. Do not expose its unauthenticated read routes directly to the public Internet.

## Install and start

Use the ZIP named in `RELEASE_NOTES.md`, Python 3.12, and PowerShell. In the extracted root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
.\check_environment.ps1
.\run_tests.ps1
.\start.ps1
```

Required artifacts are the v2 model/metadata and processed dataset/split under the paths in `.env.example`. `check_environment.ps1` verifies them. Optional ADMET, Vina, and Ollama remain unavailable until separately installed and validated. The core service starts without them. The replay demo is `./run_demo.ps1`; it presents saved, labeled output excerpts without recomputing or inventing results. Fresh research needs internet or a complete authorized cache.

## Research lifecycle

1. Optionally POST `/api/v1/research-plan` to preview the plan and detect supported capabilities.
2. POST `/api/v1/research` with a disease string. Store the returned `research_id`.
3. Poll `/api/v1/research/{id}/status` every 1–3 seconds. Keep an external timeout above the configured SCIENTIA runtime budget and handle interrupted/failed states.
4. GET `/api/v1/research/{id}/execution-history` to display trace/progress. GET `/results` after completed or partially completed.
5. Display PubMed PMIDs and links, target identity, hypothesis state, computed predictions, domain warnings, and limitations separately. Do not present `target_discovery` association scores as predicted drug activity.
6. A qualified human may set `/review` with a server-configured token. Keep it in backend secrets, never in frontend code. A pending review is not approval.
7. Pass `optimization_inputs` only to the external OR system with its version, model/dataset provenance, nullable values, uncertainty, and applicability flags. The OR system is outside this repository and should apply its own scientific and operational constraints.

## Minimal HTTP client

```python
import time
import httpx

base = "http://127.0.0.1:8001"
with httpx.Client(base_url=base, timeout=30.0) as client:
    print(client.get("/api/v1/capabilities").json())
    response = client.post("/api/v1/research", json={"disease": "Alzheimer's disease"})
    response.raise_for_status()
    research_id = response.json()["research_id"]
    deadline = time.monotonic() + 900
    while True:
        status = client.get(f"/api/v1/research/{research_id}/status")
        status.raise_for_status()
        state = status.json()["status"]
        if state in {"completed", "partially_completed", "failed", "interrupted"}:
            break
        if time.monotonic() >= deadline:
            raise TimeoutError(research_id)
        time.sleep(2)
    history = client.get(f"/api/v1/research/{research_id}/execution-history").json()
    if state in {"failed", "interrupted"}:
        raise RuntimeError({"status": state, "history": history})
    result = client.get(f"/api/v1/research/{research_id}/results")
    result.raise_for_status()
    report = result.json()
    print(report["research_summary"], report["human_review_status"])
    or_input = report["optimization_inputs"]
    assert or_input["schema_version"] == "1.0"
```

HTTP failures: 422 invalid input, 404 unknown ID/model, 409 result not ready, 403 invalid review token, 503 review not configured. A job can still fail after a successful 202; inspect its status and trace. Process-local background jobs are not automatically retried after restart. Test the client against the 20-method Postman collection or `openapi.json`.

## Scientific and OR data types

`experimental_pic50` is a ChEMBL-derived IC50 measurement when non-null. `predicted_pic50`, Vina scores, and ADMET endpoints are computational predictions. `calculated_descriptors` come from RDKit; `heuristic_ranking_score` is rule-based. `prediction_uncertainty` is an empirical scaffold-group CV envelope, not a clinical confidence guarantee. `max_training_tanimoto` and `applicability_domain` flag similarity to training chemistry. Entries can be measured, in the model train/evaluation data, or neither; do not mix them in prospective evaluation. A null value remains null in OR input. Parkinson’s and diabetes return no candidate metrics because no validated target-specific QSAR is installed.

The Phase 5 Alzheimer’s clean-environment run yielded 20 papers, 107 candidates, one revision, and pending review; two other scenarios returned partial reports and zero candidates. See `examples/phase5_scenario_summary.json`. Full output with abstracts is retained only in the source workspace. Review scientific limitations in `KNOWN_LIMITATIONS.md` and operational troubleshooting in `TROUBLESHOOTING.md`.
