"""Final offline scenarios without overwriting Phase 4 demonstration files."""
import json
import os
import time
from pathlib import Path

from scientia.workflow_v2 import run
from scientia import memory
from scientia.config import OUTPUTS
from scripts.benchmark_workflow import peak_working_set_mb


def main():
    os.environ["SCIENTIA_OFFLINE"] = "1"
    os.environ.pop("SCIENTIA_OLLAMA_MODEL", None)
    out = OUTPUTS / "phase5"
    out.mkdir(parents=True, exist_ok=True)
    summaries = []
    for slug, disease in (("alzheimers", "Alzheimer's disease"), ("parkinsons", "Parkinson's disease"),
                          ("type2_diabetes", "type 2 diabetes")):
        start = time.perf_counter()
        report = run(disease)
        elapsed = round(time.perf_counter() - start, 2)
        (out / f"{slug}_result.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        trace = memory.history(report["research_id"])
        (out / f"{slug}_trace.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
        item = {"scenario": slug, "research_id": report["research_id"], "status": report["status"],
                "papers": len(report["scientific_evidence"]), "targets": len(report["biological_targets"]),
                "open_targets": len(report["target_discovery"].get("targets", [])),
                "candidates": len(report["compound_candidates"]), "revisions": len(report["research_iterations"]),
                "events": len(trace), "review": report["human_review_status"],
                "module_execution": report["module_execution"], "runtime_seconds": elapsed,
                "peak_working_set_mb": peak_working_set_mb()}
        summaries.append(item)
        print(json.dumps(item), flush=True)
    (out / "scenario_summary.json").write_text(json.dumps(summaries, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
