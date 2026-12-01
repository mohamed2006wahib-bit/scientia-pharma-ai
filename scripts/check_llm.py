import json
import time
from pathlib import Path
from scientia.analysis import analyze

if __name__ == "__main__":
    reports = [json.loads(path.read_text(encoding="utf-8")) for path in Path("outputs").glob("*.json")]
    report = next(r for r in reversed(reports) if r.get("scientific_evidence") and r.get("biological_targets"))
    start = time.monotonic()
    result = analyze(report["scientific_evidence"], report["disease"], report["biological_targets"][0])
    elapsed = round(time.monotonic()-start, 2)
    Path("outputs/llm_validation.json").write_text(json.dumps({"elapsed_seconds": elapsed, "result": result}, indent=2), encoding="utf-8")
    print(json.dumps({"status": result["status"], "claim_count": len(result["claims"]), "reason": result.get("reason"), "elapsed_seconds": elapsed}, indent=2))
