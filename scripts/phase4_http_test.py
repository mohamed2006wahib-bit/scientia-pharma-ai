"""Exercise the running Phase 4 API over loopback HTTP with cached data."""
import json
import time
from pathlib import Path

import httpx


def main():
    base = "http://127.0.0.1:8017"
    checks = {}
    with httpx.Client(base_url=base, timeout=120) as client:
        health = client.get("/health")
        health.raise_for_status()
        checks["health"] = health.status_code
        capabilities = client.get("/api/v1/capabilities")
        capabilities.raise_for_status()
        checks["capabilities"] = capabilities.status_code
        plan = client.post("/api/v1/research-plan", json={"disease": "Alzheimer's disease"})
        plan.raise_for_status()
        checks["plan"] = {"http": plan.status_code, "questions": len(plan.json()["scientific_questions"])}
        invalid = client.post("/api/v1/research-plan", json={"disease": "   "})
        checks["invalid_objective"] = invalid.status_code
        created = client.post("/api/v1/research", json={"disease": "Alzheimer's disease"})
        assert created.status_code == 202, created.text
        research_id = created.json()["research_id"]
        deadline = time.monotonic() + 180
        while True:
            status = client.get(f"/api/v1/research/{research_id}/status")
            status.raise_for_status()
            phase = status.json()["status"]
            if phase in {"completed", "partially_completed", "failed", "interrupted"}:
                break
            assert time.monotonic() < deadline, phase
            time.sleep(0.5)
        assert phase == "completed", status.text
        checks["research"] = {"http": created.status_code, "research_id": research_id, "status": phase}
        result = client.get(f"/api/v1/research/{research_id}/results")
        result.raise_for_status()
        data = result.json()
        checks["result"] = {"http": result.status_code, "papers": len(data["scientific_evidence"]), "candidates": len(data["compound_candidates"])}
        for label, suffix in (("saved_plan", "plan"), ("history", "execution-history"), ("memory", "memory"), ("review", "review"), ("hypotheses", "hypotheses"), ("candidates", "candidates")):
            response = client.get(f"/api/v1/research/{research_id}/{suffix}")
            response.raise_for_status()
            checks[label] = response.status_code
            if label == "history":
                checks["event_count"] = len(response.json())
            if label == "review":
                checks["review_status"] = response.json()["status"]
        disabled = client.post(f"/api/v1/research/{research_id}/review", json={"decision": "approved"})
        checks["review_without_configured_token"] = disabled.status_code
        screening = client.post("/api/v1/screening", json={"target_id": "CHEMBL220", "smiles": ["CCO"], "model_version": "v2"})
        screening.raise_for_status()
        checks["preserved_screening"] = screening.status_code
        history = client.get("/api/v1/research-history")
        history.raise_for_status()
        checks["research_history"] = history.status_code
    assert checks["invalid_objective"] == 422
    assert checks["review_without_configured_token"] == 503
    assert checks["review_status"] == "pending"
    assert checks["event_count"] >= 15
    output = Path("outputs/phase4/http_integration.json")
    output.write_text(json.dumps(checks, indent=2), encoding="utf-8")
    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
