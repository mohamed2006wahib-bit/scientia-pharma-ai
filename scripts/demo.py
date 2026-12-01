import json
from scientia.workflow_v2 import run

if __name__ == "__main__":
    result = run("Alzheimer's disease")
    print(json.dumps({"research_id": result["research_id"], "status": result["status"], "dataset_statistics": result["dataset_statistics"], "model_metrics": result["model_metrics"], "candidate_count": len(result["compound_candidates"]), "limitations": result["limitations"]}, indent=2))
