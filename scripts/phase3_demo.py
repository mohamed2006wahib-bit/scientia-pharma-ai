"""Cache-only, real end-to-end Alzheimer workflow and dashboard-ready outputs."""
import json
import os
import time
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rdkit import Chem
from rdkit.Chem import Draw

from scientia.workflow_v2 import run
from scientia.api import VirtualLabRequest, virtual_lab_evaluate
from scripts.benchmark_workflow import peak_working_set_mb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/phase3"


def main():
    os.environ["SCIENTIA_OFFLINE"] = "1"
    start = time.perf_counter()
    result = run("Alzheimer's disease")
    elapsed = round(time.perf_counter()-start, 2)
    (OUT / "alzheimers_phase3_result.json").write_text(json.dumps(result, indent=2))
    candidates = result["compound_candidates"]
    docked = [c for c in candidates if c["virtual_lab"]["docking"]["status"] == "completed"]
    summary = {"research_id": result["research_id"], "status": result["status"],
               "workflow_seconds": elapsed, "peak_working_set_mb": peak_working_set_mb(),
               "papers": len(result["scientific_evidence"]), "verified_targets": len(result["biological_targets"]),
               "hypotheses": len(result["hypotheses"]), "candidates": len(candidates),
               "measured_candidates": sum(c["screening_status"] == "previously_measured" for c in candidates),
               "exploratory_candidates": sum(c["screening_status"] != "previously_measured" for c in candidates),
               "abstentions": sum(c["scientific_evaluation"]["abstain_from_qsar_prioritization"] for c in candidates),
               "docking_status_counts": dict(Counter(c["virtual_lab"]["docking"]["status"] for c in candidates)),
               "docked": [{"candidate_id": c["candidate_id"], "score_kcal_mol": c["virtual_lab"]["docking"]["score_kcal_mol"]} for c in docked],
               "admet_status_counts": dict(Counter(c["virtual_lab"]["admet_pretrained"]["status"] for c in candidates)),
               "iterations": result["research_iterations"], "module_execution": result["module_execution"]}
    (OUT / "demo_summary.json").write_text(json.dumps(summary, indent=2))
    example = virtual_lab_evaluate(VirtualLabRequest(smiles="CCO"))
    (OUT / "api_virtual_lab_example.json").write_text(json.dumps(example, indent=2))
    rows = [{"candidate_id": c["candidate_id"], "smiles": c["canonical_smiles"], "predicted_pic50": c["predicted_pic50"],
             "max_training_tanimoto": c["max_training_tanimoto"], "molecular_weight": c["molecular_descriptors"]["molecular_weight"],
             "logp": c["molecular_descriptors"]["logp"], "docking_score_kcal_mol": c["virtual_lab"]["docking"].get("score_kcal_mol"),
             "abstain": c["scientific_evaluation"]["abstain_from_qsar_prioritization"]} for c in candidates]
    (OUT / "candidate_visualization_data.json").write_text(json.dumps(rows, indent=2))
    top = candidates[:10]
    plt.figure(figsize=(6, 4)); plt.scatter([c["molecular_descriptors"]["molecular_weight"] for c in top], [c["molecular_descriptors"]["logp"] for c in top]); plt.xlabel("Molecular weight (Da)"); plt.ylabel("Calculated logP"); plt.tight_layout(); plt.savefig(OUT/"candidate_properties.png", dpi=150); plt.close()
    molecules = [Chem.MolFromSmiles(c["canonical_smiles"]) for c in candidates[:6]]
    image = Draw.MolsToGridImage(molecules, molsPerRow=3, subImgSize=(300, 220), legends=[c["candidate_id"] for c in candidates[:6]])
    image.save(str(OUT/"candidate_structures.png"))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
