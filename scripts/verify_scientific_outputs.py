"""Machine-checkable integrity checks for executed Phase 5 reports."""
import json
from pathlib import Path

from scientia.config import OUTPUTS


def main():
    out = OUTPUTS / "phase5"
    cases = []
    for slug in ("alzheimers", "parkinsons", "type2_diabetes"):
        report = json.loads((out / f"{slug}_result.json").read_text(encoding="utf-8"))
        evidence = report["scientific_evidence"]
        pmids = {str(p.get("pmid")) for p in evidence}
        assert len(pmids) == len(evidence) and all(pmid.isdigit() for pmid in pmids)
        assert all(set(map(str, h.get("supporting_pmids", []))).issubset(pmids) for h in report["hypotheses"])
        assert report["limitations"] and report["human_review_status"] == "pending"
        assert report["scientific_critic"]["status"] == "passed_with_limitations"
        assert len(report["agent_execution_history"]) >= 14
        for candidate in report["compound_candidates"]:
            assert candidate["prediction_source_type"] == "ml_prediction"
            assert candidate["prediction_uncertainty"]["calibrated_probability"] is None
            assert candidate["experimental_pic50"] is None or candidate["screening_status"] == "previously_measured"
            for endpoint in candidate["virtual_lab"]["admet_pretrained"].get("endpoints", []):
                assert endpoint["prediction_type"] == "pretrained_model_prediction"
            dock = candidate["virtual_lab"]["docking"]
            assert dock.get("score_kcal_mol") is None or dock["status"] == "completed"
        if slug != "alzheimers":
            assert report["status"] == "partially_completed" and report["compound_candidates"] == []
            assert report["module_execution"]["qsar"] == "unsupported"
        cases.append({"scenario": slug, "pmid_count": len(pmids), "candidate_count": len(report["compound_candidates"]),
                      "review": report["human_review_status"], "status": "passed"})
    result = {"status": "passed", "scope": "identifier/type/status checks; no independent semantic review of full papers",
              "cases": cases}
    (out / "scientific_integrity.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
