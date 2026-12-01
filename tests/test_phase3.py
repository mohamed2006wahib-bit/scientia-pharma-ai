"""Phase 3 contracts and real local model checks."""
import json
from pathlib import Path
import pytest

from fastapi import HTTPException

from scientia.api import app, capabilities as api_capabilities, virtual_lab_capabilities, virtual_lab_evaluate, VirtualLabRequest
from scientia.schemas import ResearchResult
from scientia.virtual_lab import capabilities, molecular_properties, admet, docking, evaluate
from scripts.phase3_validation import overlap
from scientia.uncertainty import conformal_half_width, interval
from scripts.validate_docking import parse_vina_log
import scientia.virtual_lab as lab


ROOT = Path(__file__).resolve().parents[1]


def test_modules_are_explicit_and_invalid_structure_fails():
    assert isinstance(capabilities()["docking"]["available"], bool)
    assert isinstance(capabilities()["admet_pretrained"]["available"], bool)
    assert molecular_properties("not-a-smiles")["status"] == "failed"
    assert molecular_properties("CCO")["value"]["molecular_weight"] > 0
    assert admet("CCO")["endpoints"] == []
    assert docking("CCO")["score_kcal_mol"] is None


def test_evaluation_abstains_without_supported_domain():
    inside = evaluate({"predicted_pic50": 7.1, "max_training_tanimoto": .7,
                       "applicability_domain": "within_similarity_threshold",
                       "prediction_uncertainty": {"half_width_pic50": 1.5}})
    outside = evaluate({"predicted_pic50": 7.5, "max_training_tanimoto": .2,
                        "applicability_domain": "outside_similarity_threshold"})
    assert inside["abstain_from_qsar_prioritization"] is False
    assert outside["abstain_from_qsar_prioritization"] is True
    assert inside["components"]["docking_score_kcal_mol"]["value"] is None
    assert "clinical" not in inside["status"]


def test_conformal_calibration_and_real_saved_coverage():
    assert conformal_half_width([0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [0]*10) == 9
    assert interval(7, 1.5)["lower_pic50"] == 5.5
    path = ROOT / "outputs/phase3/qsar_validation.json"
    if not path.is_file():
        pytest.skip("Historical cluster validation artifact is not installed")
    report = json.loads(path.read_text())
    assert report["training_only_coverage"] > .8
    assert report["mean_interval_width_pic50"] > 0
    assert report["train_test_overlap"]["canonical_smiles"] == 0


def test_real_docking_benchmark_and_parser():
    path = ROOT / "outputs/phase3/docking_benchmark.json"
    if not path.is_file():
        pytest.skip("Optional docking benchmark is not redistributed")
    report = json.loads(path.read_text())
    assert report["status"] == "passed"
    assert report["modes"][0]["rmsd_to_crystal_angstrom"] < 2
    parsed = parse_vina_log((ROOT / "outputs/phase3/vina_redocking.log").read_text())
    assert parsed[0]["score_kcal_mol"] == report["modes"][0]["score_kcal_mol"]


def test_real_admet_inference_benchmark_metadata():
    path = ROOT / "outputs/phase3/admet_benchmark.json"
    if not path.is_file():
        pytest.skip("Optional ADMET benchmark is not redistributed")
    report = json.loads(path.read_text())
    raw = json.loads((ROOT / "outputs/phase3/admet_benchmark_raw.json").read_text())
    assert report["status"] == "passed" and raw["device"] == "cpu"
    assert len(raw["rows"][0]["endpoints"]) == 7
    assert all(e["prediction_type"] == "pretrained_model_prediction" for e in raw["rows"][0]["endpoints"])


def test_missing_optional_dependency_is_explicit(monkeypatch):
    # Deliberate failure injection; no invented scientific output.
    monkeypatch.setattr(lab, "docking_available", lambda: False)
    monkeypatch.setattr(lab, "admet_available", lambda: False)
    assert lab.docking("CCO", execute=True)["status"] == "unsupported"
    assert lab.admet("CCO", execute=True)["status"] == "unsupported"


def test_real_cached_partial_workflow_result():
    path = ROOT / "outputs/phase3/parkinsons_partial_result.json"
    if not path.is_file():
        pytest.skip("Historical abstract-bearing Phase 3 fixture is not redistributed")
    result = json.loads(path.read_text())
    assert result["status"] == "partially_completed"
    assert result["compound_candidates"] == []
    assert result["module_execution"]["qsar"] == "unsupported"
    assert ResearchResult.model_validate(result).schema_version == "1.0"


def test_real_training_and_holdout_have_no_structure_or_scaffold_overlap():
    split = json.loads((ROOT / "data/processed/CHEMBL220_split_v2.json").read_text())
    assert overlap(split["train_smiles"], split["test_smiles"]) == {"canonical_smiles": 0, "scaffolds": 0}


def test_api_phase3_and_v1_compatibility():
    paths = {route.path for route in app.routes}
    assert "/api/v1/research/{research_id}/results" in paths
    assert "/api/v1/virtual-lab/evaluate" in paths
    assert api_capabilities()["docking"] == capabilities()["docking"]["available"]
    assert virtual_lab_capabilities()["qsar"]["available"] is True
    result = virtual_lab_evaluate(VirtualLabRequest(smiles="CCO"))
    assert result["modules"]["qsar"]["status"] == "completed"
    assert result["modules"]["molecular_intelligence"]["status"] == "completed"
    assert result["modules"]["chemical_similarity"]["value"] is not None
    assert result["modules"]["scientific_reliability"]["status"] == "completed"
    assert result["modules"]["multi_model_evaluation"]["value"] == result["scientific_evaluation"]
    assert result["modules"]["docking"]["score_kcal_mol"] is None
    try:
        virtual_lab_evaluate(VirtualLabRequest(smiles="invalid"))
    except HTTPException as exc:
        assert exc.status_code == 422
    else:
        raise AssertionError("Invalid structure was accepted")
    old_path = ROOT / "baselines/phase1/research_result.json"
    if old_path.is_file():
        old = json.loads(old_path.read_text())
        assert ResearchResult.model_validate(old).schema_version == "1.0"
