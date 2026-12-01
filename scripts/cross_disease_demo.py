import json
from scientia.workflow_v2 import run

if __name__ == "__main__":
    for disease in ("Parkinson's disease", "type 2 diabetes"):
        result = run(disease)
        print(json.dumps({"research_id": result["research_id"], "disease": disease, "status": result["status"], "papers": len(result["scientific_evidence"]), "targets": [t["chembl_target_id"] for t in result["biological_targets"]], "dataset_statistics": result["dataset_statistics"], "candidate_count": len(result["compound_candidates"]), "iterations": result["research_iterations"]}, indent=2))
