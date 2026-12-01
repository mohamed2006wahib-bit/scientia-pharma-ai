import json
from pathlib import Path
from scientia.analysis import retrieve_passages

if __name__ == "__main__":
    report = json.loads(Path("outputs/026993db-2fa5-41c3-8b6e-a42d8bb66678.json").read_text(encoding="utf-8"))
    passages = retrieve_passages(report["scientific_evidence"], "Alzheimer's disease acetylcholinesterase", 3)
    print(json.dumps([{"pmid": p["pmid"], "score": p["retrieval_score"], "method": p["retrieval_method"]} for p in passages], indent=2))
