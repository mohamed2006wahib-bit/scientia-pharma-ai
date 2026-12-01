"""Backward-compatible v1 result parsing against the preserved Phase 1 artifact."""
import json
from pathlib import Path
import pytest
from scientia.schemas import ResearchResult


def test_phase1_result_still_validates():
    root = Path(__file__).resolve().parents[1]
    path = root / "baselines/phase1/research_result.json"
    if not path.is_file():
        pytest.skip("Historical abstract-bearing Phase 1 fixture is not redistributed")
    report = json.loads(path.read_text(encoding="utf-8"))
    parsed = ResearchResult.model_validate(report)
    assert parsed.schema_version == "1.0"
    assert parsed.dataset_version is None
    assert parsed.model_version is None
