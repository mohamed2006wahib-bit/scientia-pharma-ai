"""Small synthetic rows in this unit test exercise filtering; no labels enter training."""
from scientia.chemistry import clean_activities, canonical


def row(smiles, value, assay="A", activity=1, **extra):
    return {"target_chembl_id": "CHEMBL220", "standard_type": "IC50", "standard_units": "nM", "standard_relation": "=", "standard_value": value, "canonical_smiles": smiles, "activity_id": activity, "assay_chembl_id": assay, "assay_type": "B", "target_organism": "Homo sapiens", "standard_flag": 1, "potential_duplicate": 0, **extra}


def test_strict_confidence_and_structure_deduplication():
    assays = {"A": {"confidence_score": 9, "relationship_type": "D"}, "H": {"confidence_score": 8, "relationship_type": "H"}}
    records, quality = clean_activities([row("CCO", 100, activity=1), row("CCO.[Na+]", 110, activity=2), row("CCC", 100, assay="H", activity=3)], "CHEMBL220", assays, strict=True)
    assert len(records) == 1
    assert len(records[0]["measurements"]) == 2
    assert quality["excluded_assay_confidence"] == 1
    assert canonical("CCO.[Na+]") == canonical("CCO")


def test_strict_rejects_conflicting_replicates():
    assays = {"A": {"confidence_score": 9, "relationship_type": "D"}}
    records, quality = clean_activities([row("CCO", 1, activity=1), row("CCO", 1000, activity=2)], "CHEMBL220", assays, strict=True)
    assert records == []
    assert quality["conflicting_replicates_over_1_log_unit"] == 1


def test_strict_rejects_quality_flags():
    assays = {"A": {"confidence_score": 9, "relationship_type": "D"}}
    records, quality = clean_activities([row("CCO", 100, activity=1, data_validity_comment="Outside typical range")], "CHEMBL220", assays, strict=True)
    assert not records
    assert quality["excluded_data_quality_flag"] == 1
