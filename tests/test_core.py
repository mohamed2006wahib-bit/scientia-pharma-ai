import math
from pydantic import ValidationError
from scientia.api import app, health, capabilities, ResearchRequest
from scientia.chemistry import canonical, descriptors, fingerprint, clean_activities, screen_properties
from scientia.qsar import scaffold
from scientia.workflow import route


def test_molecules():
    assert canonical("not a smiles") is None
    assert descriptors("CCO")["molecular_weight"] > 40
    assert len(fingerprint("CCO")) == 1024
    assert screen_properties(descriptors("CCO"))["source_type"] == "rule_based_heuristic"


def test_cleaning():
    rows = [
        {"target_chembl_id": "CHEMBL220", "standard_type": "IC50", "standard_units": "nM", "standard_relation": "=", "standard_value": "100", "canonical_smiles": "CCO", "activity_id": "1"},
        {"target_chembl_id": "CHEMBL220", "standard_type": "IC50", "standard_units": "nM", "standard_relation": ">", "standard_value": "100", "canonical_smiles": "CCO"},
    ]
    records, quality = clean_activities(rows, "CHEMBL220")
    assert len(records) == 1
    assert math.isclose(records[0]["pic50"], 7)
    assert quality["excluded_value"] == 1


def test_scaffold_and_routing():
    assert scaffold("c1ccccc1O") == scaffold("c1ccccc1N")
    assert route({"papers": [], "targets": [], "iteration": 0}) == "iterate"
    assert route({"papers": [], "targets": [], "iteration": 1}) == "finish"


def test_api():
    assert health()["status"] == "ok"
    assert capabilities()["schema_version"] == "1.0"
    try:
        ResearchRequest(disease="x")
        assert False
    except ValidationError:
        pass
    assert "/api/v1/research" in app.openapi()["paths"]
