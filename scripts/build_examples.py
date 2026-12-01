"""Create release-safe excerpts from executed Phase 5 results."""
import json
from pathlib import Path
from scientia.config import OUTPUTS, ROOT


def main():
    out = ROOT / "examples"
    out.mkdir(parents=True, exist_ok=True)
    summary = json.loads((OUTPUTS / "phase5/scenario_summary.json").read_text(encoding="utf-8"))
    (out / "phase5_scenario_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    full = json.loads((OUTPUTS / "phase5/alzheimers_result.json").read_text(encoding="utf-8"))
    first = full["compound_candidates"][0]
    excerpt = {"excerpt_notice": "Actual result excerpt; abstracts omitted because PubMed record text may be copyrighted; this is not the complete response schema",
               "schema_version": full["schema_version"], "research_id": full["research_id"],
               "disease": full["disease"], "status": full["status"], "research_summary": full["research_summary"],
               "evidence_identifiers": [{"pmid": p["pmid"], "url": p["url"]} for p in full["scientific_evidence"][:5]],
               "target_ids": [t["chembl_target_id"] for t in full["biological_targets"]],
               "hypothesis_statuses": [{"target_id": h["target_id"], "status": h["status"],
                                         "supporting_pmids": h["supporting_pmids"]} for h in full["hypotheses"]],
               "candidate_example": {k: first.get(k) for k in ("candidate_id", "target_id", "experimental_pic50", "predicted_pic50", "prediction_units", "applicability_domain", "prediction_source_type", "dataset_membership", "model_version", "dataset_version", "prediction_uncertainty", "reliability_warnings")},
               "optimization_inputs_example": {**{k: v for k, v in full["optimization_inputs"].items() if k != "candidate_metrics"},
                                               "candidate_metrics": full["optimization_inputs"]["candidate_metrics"][:1]},
               "model_version": full["model_version"], "dataset_version": full["dataset_version"],
               "human_review_status": full["human_review_status"], "limitations": full["limitations"],
               "generated_at": full["generated_at"]}
    (out / "api_response_excerpt.json").write_text(json.dumps(excerpt, indent=2), encoding="utf-8")
    print("Created release-safe excerpts from executed Phase 5 research IDs")


if __name__ == "__main__":
    main()
