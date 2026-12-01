"""Export OpenAPI and a Postman collection from the actual FastAPI router."""
import json
from pathlib import Path

from scientia.api import app
from scientia.config import ROOT


POST_BODIES = {
    "/api/v1/research": {"disease": "Alzheimer's disease"},
    "/api/v1/research-plan": {"disease": "Alzheimer's disease"},
    "/api/v1/screening": {"target_id": "CHEMBL220", "model_version": "v2", "smiles": ["CCO"]},
    "/api/v1/virtual-lab/evaluate": {"target_id": "CHEMBL220", "smiles": "CCO", "run_admet": False, "run_docking": False},
    "/api/v1/research/{research_id}/review": {"decision": "needs_revision"},
}


def main():
    spec = app.openapi()
    (ROOT / "openapi.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")
    items = []
    for route in app.routes:
        if not getattr(route, "include_in_schema", False):
            continue
        for method in sorted(route.methods - {"HEAD", "OPTIONS"}):
            path = route.path.replace("{research_id}", "{{research_id}}").replace("{model_id}", "CHEMBL220_v2")
            url = "{{base_url}}" + path
            headers = []
            request = {"method": method, "header": headers, "url": url}
            if method == "POST":
                headers.append({"key": "Content-Type", "value": "application/json"})
                if route.path.endswith("/review"):
                    headers.append({"key": "X-Review-Token", "value": "{{review_token}}"})
                request["body"] = {"mode": "raw", "raw": json.dumps(POST_BODIES[route.path], indent=2),
                                   "options": {"raw": {"language": "json"}}}
            items.append({"name": f"{method} {route.path}", "request": request})
    collection = {"info": {"name": "SCIENTIA AI v1.0.0-rc1", "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
                  "variable": [{"key": "base_url", "value": "http://127.0.0.1:8001"},
                               {"key": "research_id", "value": "set-from-POST-research"},
                               {"key": "review_token", "value": "configure-locally"}], "item": items}
    (ROOT / "SCIENTIA.postman_collection.json").write_text(json.dumps(collection, indent=2), encoding="utf-8")
    print(f"Exported {len(items)} actual API methods")


if __name__ == "__main__":
    main()
