"""Real HTTP integration and conservative concurrent-request check."""
import json
import os
import secrets
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from scientia.config import OUTPUTS, ROOT


def poll(client, research_id, timeout=180):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        reply = client.get(f"/api/v1/research/{research_id}/status")
        reply.raise_for_status()
        if reply.json()["status"] in ("completed", "partially_completed", "failed", "interrupted"):
            return reply.json()["status"]
        time.sleep(0.2)
    raise TimeoutError(research_id)


def main():
    out = OUTPUTS / "phase5"
    out.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(24)
    env = dict(os.environ, SCIENTIA_OFFLINE="1", SCIENTIA_ENABLE_ADMET="0", SCIENTIA_ENABLE_DOCKING="0",
               SCIENTIA_REVIEW_TOKEN=token)
    env.pop("SCIENTIA_OLLAMA_MODEL", None)
    server_log = (out / "http_server.log").open("w", encoding="utf-8")
    started = time.perf_counter()
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8018"],
                              cwd=ROOT, env=env, stdout=server_log, stderr=subprocess.STDOUT)
    base = "http://127.0.0.1:8018"
    report = {"server_mode": "clean core virtual environment; offline; optional ADMET and docking disabled"}
    try:
        with httpx.Client(base_url=base, timeout=120) as client:
            for _ in range(100):
                try:
                    if client.get("/health", timeout=1).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                if server.poll() is not None:
                    raise RuntimeError("Server exited before health check")
                time.sleep(0.1)
            else:
                raise TimeoutError("Server startup")
            report["startup_seconds"] = round(time.perf_counter() - started, 2)
            def check(method, path, expected=200, **kwargs):
                t0 = time.perf_counter()
                response = client.request(method, path, **kwargs)
                assert response.status_code == expected, (method, path, response.status_code, response.text[:300])
                report.setdefault("checks", []).append({"method": method, "path": path, "status": response.status_code,
                                                         "latency_ms": round(1000 * (time.perf_counter() - t0), 2)})
                return response.json()
            check("GET", "/health")
            caps = check("GET", "/api/v1/capabilities")
            lab = check("GET", "/api/v1/virtual-lab/capabilities")
            assert not lab["docking"]["available"] and not lab["admet_pretrained"]["available"]
            check("GET", "/openapi.json")
            check("GET", "/api/v1/models")
            check("GET", "/api/v1/models/CHEMBL220_v2/metrics")
            check("POST", "/api/v1/research-plan", json={"disease": "Alzheimer's disease"})
            check("POST", "/api/v1/research-plan", expected=422, json={"disease": " "})
            check("GET", "/api/v1/research/unknown/status", expected=404)
            check("POST", "/api/v1/screening", json={"target_id": "CHEMBL220", "model_version": "v2", "smiles": ["CCO"]})
            check("POST", "/api/v1/virtual-lab/evaluate", json={"target_id": "CHEMBL220", "smiles": "CCO"})
            check("POST", "/api/v1/virtual-lab/evaluate", expected=422, json={"smiles": "not a smiles"})
            submitted = check("POST", "/api/v1/research", expected=202, json={"disease": "Alzheimer's disease"})
            rid = submitted["research_id"]
            report["research_id"] = rid
            report["research_status"] = poll(client, rid)
            assert report["research_status"] == "completed"
            check("GET", f"/api/v1/research/{rid}")
            check("GET", f"/api/v1/research/{rid}/status")
            result = check("GET", f"/api/v1/research/{rid}/results")
            assert result["optimization_inputs"]["schema_version"] == "1.0"
            report["research_counts"] = {"papers": len(result["scientific_evidence"]), "candidates": len(result["compound_candidates"])}
            for suffix in ("plan", "hypotheses", "candidates", "execution-history", "memory", "review"):
                check("GET", f"/api/v1/research/{rid}/{suffix}")
            check("GET", "/api/v1/research-history")
            check("POST", f"/api/v1/research/{rid}/review", expected=403, json={"decision": "needs_revision"}, headers={"X-Review-Token": "wrong"})
            check("POST", f"/api/v1/research/{rid}/review", json={"decision": "needs_revision"}, headers={"X-Review-Token": token})
            assert check("GET", f"/api/v1/research/{rid}/review")["status"] == "needs_revision"
            # Two quick unsupported-model jobs submitted concurrently; health must still respond.
            def submit(disease):
                with httpx.Client(base_url=base, timeout=30) as other:
                    start = time.perf_counter()
                    reply = other.post("/api/v1/research", json={"disease": disease})
                    return reply.status_code, reply.json()["research_id"], round(time.perf_counter() - start, 2)
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(submit, d) for d in ("Parkinson's disease", "type 2 diabetes")]
                health_start = time.perf_counter()
                health_status = client.get("/health").status_code
                health_latency = round(1000 * (time.perf_counter() - health_start), 2)
                submissions = [f.result() for f in futures]
            assert health_status == 200 and all(code == 202 for code, _, _ in submissions)
            statuses = [poll(client, other_id) for _, other_id, _ in submissions]
            assert statuses == ["partially_completed", "partially_completed"]
            report["concurrent_requests"] = {"submission_seconds": [x[2] for x in submissions],
                                             "health_latency_ms": health_latency, "terminal_statuses": statuses}
            report["nonblocking_submission"] = all(x[2] < 5 for x in submissions)
            report["optional_capabilities_disabled"] = True
            report["llm_capability"] = caps["llm"]
        (out / "http_integration.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps({k: v for k, v in report.items() if k != "checks"}, indent=2))
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
        server_log.close()


if __name__ == "__main__":
    main()
