"""Release contracts that do not require network access."""
import hashlib
import json
from pathlib import Path

from scientia.api import app
from scientia.config import ARTIFACTS, DATA, ROOT, configured_path
from scientia import admet_model, docking


def test_model_and_dataset_release_artifacts():
    model = ARTIFACTS / "CHEMBL220_v2.joblib"
    assert hashlib.sha256(model.read_bytes()).hexdigest().upper() == "DCF8282C80A7268419FFC3169FFA63D52F9DAB2E6C92F3D0969883E08B0A7500"
    assert (DATA / "processed/CHEMBL220_ic50_v2.json").is_file()
    assert (DATA / "processed/CHEMBL220_split_v2.json").is_file()


def test_configured_paths_are_portable(monkeypatch, tmp_path):
    monkeypatch.setenv("SCIENTIA_RELEASE_TEST_PATH", "data/processed")
    assert configured_path("SCIENTIA_RELEASE_TEST_PATH", "unused") == (ROOT / "data/processed").resolve()
    monkeypatch.setenv("SCIENTIA_RELEASE_TEST_PATH", str(tmp_path))
    assert configured_path("SCIENTIA_RELEASE_TEST_PATH", "unused") == tmp_path.resolve()


def test_optional_capability_disable_switches(monkeypatch):
    monkeypatch.setenv("SCIENTIA_ENABLE_DOCKING", "0")
    monkeypatch.setenv("SCIENTIA_ENABLE_ADMET", "0")
    assert docking.available() is False
    assert admet_model.available() is False


def test_exported_openapi_and_postman_match_router():
    spec = json.loads((ROOT / "openapi.json").read_text(encoding="utf-8"))
    collection = json.loads((ROOT / "SCIENTIA.postman_collection.json").read_text(encoding="utf-8"))
    actual = {(route.path, method.lower()) for route in app.routes if getattr(route, "include_in_schema", False)
              for method in route.methods - {"HEAD", "OPTIONS"}}
    exported = {(path, method) for path, methods in spec["paths"].items() for method in methods}
    assert actual == exported
    assert len(collection["item"]) == len(actual)


def test_phase5_optimization_input_types():
    result = json.loads((ROOT / "examples/api_response_excerpt.json").read_text(encoding="utf-8"))
    handoff = result["optimization_inputs_example"]
    assert handoff["schema_version"] == "1.0"
    assert handoff["model_version"] == result["model_version"]
    assert len(handoff["candidate_metrics"]) == 1
    first = handoff["candidate_metrics"][0]
    assert first["prediction_source_type"] == "ml_prediction"
    assert "experimental_pic50" in first and "calculated_descriptors" in first
