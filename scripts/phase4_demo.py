"""Three real cached research scenarios and persistent execution traces."""
import json
import os
import time
import argparse
from pathlib import Path
from scientia.workflow_v2 import run
from scientia import memory
from scripts.benchmark_workflow import peak_working_set_mb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/phase4"


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--only", choices=["alzheimers", "parkinsons", "type2_diabetes"]); args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    os.environ["SCIENTIA_OFFLINE"] = "1"
    os.environ.pop("SCIENTIA_OLLAMA_MODEL", None)
    os.environ.pop("SCIENTIA_EMBED_MODEL", None)
    summaries = json.loads((OUT / "scenario_summary.json").read_text()) if (OUT / "scenario_summary.json").exists() else []
    for slug, disease in [("alzheimers", "Alzheimer's disease"), ("parkinsons", "Parkinson's disease"),
                          ("type2_diabetes", "type 2 diabetes")]:
        if args.only and slug != args.only:
            continue
        start = time.perf_counter()
        report = run(disease)
        elapsed = round(time.perf_counter()-start, 2)
        (OUT / f"{slug}_result.json").write_text(json.dumps(report, indent=2))
        (OUT / f"{slug}_trace.json").write_text(json.dumps(memory.history(report["research_id"]), indent=2))
        summary = {"scenario": slug, "research_id": report["research_id"], "status": report["status"],
                   "papers": len(report["scientific_evidence"]), "targets": len(report["biological_targets"]),
                   "open_targets_status": report["target_discovery"]["status"],
                   "open_targets_count": len(report["target_discovery"].get("targets", [])),
                   "hypothesis_status_counts": report["hypothesis_verification"]["status_counts"],
                   "candidate_count": len(report["compound_candidates"]),
                   "revisions": len(report["research_iterations"]), "agent_events": len(memory.history(report["research_id"])),
                   "human_review_status": report["human_review_status"],
                   "critic_status": report["scientific_critic"]["status"],
                   "module_execution": report["module_execution"],
                   "runtime_seconds": elapsed, "peak_working_set_mb": peak_working_set_mb()}
        summaries = [item for item in summaries if item["scenario"] != slug] + [summary]
        print(json.dumps(summary), flush=True)
    (OUT / "scenario_summary.json").write_text(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    main()
