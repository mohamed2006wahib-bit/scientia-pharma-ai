"""Offline presentation of verified saved output excerpts; does not recompute research."""
import json
from pathlib import Path
from scientia.config import ROOT


def main():
    summary = ROOT / "examples/phase5_scenario_summary.json"
    excerpt = ROOT / "examples/api_response_excerpt.json"
    if not summary.is_file() or not excerpt.is_file():
        raise SystemExit("Saved demo excerpts missing; release package is incomplete")
    scenarios = json.loads(summary.read_text(encoding="utf-8"))
    report = json.loads(excerpt.read_text(encoding="utf-8"))
    print("SAVED RESULT REPLAY - no workflow computation; source date and research IDs are in the JSON files")
    for scenario in scenarios:
        print(f"{scenario['scenario']}: {scenario['status']}; {scenario['papers']} records; {scenario['candidates']} candidates")
    print(f"Example result: {report['research_id']}; human review: {report['human_review_status']}")
    print("Full fresh research requires licensed literature retrieval or an authorized local cache.")


if __name__ == "__main__":
    main()
