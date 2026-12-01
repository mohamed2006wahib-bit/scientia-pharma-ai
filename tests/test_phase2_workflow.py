"""Workflow branch tests use small explicit state objects, not invented training labels."""
from pathlib import Path
import pytest
from scientia.workflow_v2 import evidence_gate, evidence_route, critique, critic_route, iterate, iterate_route, dataset
from scientia.config import ARTIFACTS
from scientia.reliability import load_v2, predict_v2


def test_evidence_gate_requests_refinement():
    state = {"papers": [], "targets": [], "iteration": 0, "limitations": []}
    state.update(evidence_gate(state))
    assert state["decision"] == "retrieve_more_evidence"
    assert evidence_route(state) == "revise"
    update = iterate({**state, "research_iterations": []})
    assert update["search_mode"] == "targeted"
    assert iterate_route({**state, **update}) == "evidence"


def test_critic_revises_outside_domain_library():
    candidates = [{"screening_status": "no_target_activity_in_retrieved_dataset", "applicability_domain": x} for x in ("outside_similarity_threshold", "outside_similarity_threshold", "within_similarity_threshold")]
    state = {"candidates": candidates, "llm_analysis": {"status": "disabled"}, "screening_mode": "initial", "limitations": [], "iteration": 0, "research_iterations": [], "hypotheses": [{"assumptions": []}]}
    state.update(critique(state))
    assert state["decision"] == "revise_screening"
    assert critic_route(state) == "revise"
    update = iterate(state)
    assert update["screening_mode"] == "restricted"
    assert update["research_iterations"][0]["trigger"] == "unreliable_predictions"
    assert iterate_route({**state, **update}) == "screening"


def test_iteration_bound():
    assert critic_route({"decision": "revise_screening", "iteration": 1}) == "finish"


def test_real_model_reliability_membership():
    if not (ARTIFACTS / "CHEMBL220_v2.joblib").exists():
        pytest.skip("Real model artifact unavailable")
    payload = load_v2()
    train = predict_v2(payload["train_smiles"][0])
    test = predict_v2(payload["test_smiles"][0])
    assert train["dataset_membership"] == "training"
    assert train["max_training_tanimoto"] == 1.0
    assert test["dataset_membership"] == "evaluation"
    assert test["prediction_uncertainty"]["half_width_pic50"] > 0
    assert test["prediction_uncertainty"]["calibrated_probability"] is None


def test_real_exploratory_library_has_no_measured_structures(monkeypatch):
    path = Path(__file__).resolve().parents[1] / "data/processed/CHEMBL220_ic50_v2.json"
    if not path.exists():
        pytest.skip("Real dataset unavailable")
    monkeypatch.setenv("SCIENTIA_OFFLINE", "1")
    try:
        result = dataset({"selected_target": {"chembl_target_id": "CHEMBL220"}})
    except RuntimeError as exc:
        if "No cached response" in str(exc):
            pytest.skip("Raw ChEMBL cache is not redistributed")
        raise
    known = {r["canonical_smiles"] for r in result["records"]}
    exploratory = [r["canonical_smiles"] for r in result["screening_library"]]
    assert not known.intersection(exploratory)
    assert len(exploratory) == len(set(exploratory))
