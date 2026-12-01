import math
from rdkit import Chem, DataStructs
from rdkit.Chem import Descriptors, rdMolDescriptors, Crippen, Lipinski, AllChem, MACCSkeys
from rdkit.Chem.MolStandardize import rdMolStandardize
import numpy as np


def molecule(smiles):
    if not smiles or not isinstance(smiles, str):
        return None
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    try:
        mol = rdMolStandardize.FragmentParent(mol)
        mol = rdMolStandardize.Uncharger().uncharge(mol)
        return mol
    except Exception:
        return None


def canonical(smiles):
    mol = molecule(smiles)
    return Chem.MolToSmiles(mol, canonical=True) if mol is not None else None


def descriptors(smiles):
    mol = molecule(smiles)
    if mol is None:
        return None
    return {
        "molecular_weight": round(Descriptors.MolWt(mol), 3),
        "logp": round(Crippen.MolLogP(mol), 3),
        "tpsa": round(rdMolDescriptors.CalcTPSA(mol), 3),
        "hbd": Lipinski.NumHDonors(mol),
        "hba": Lipinski.NumHAcceptors(mol),
        "rotatable_bonds": Lipinski.NumRotatableBonds(mol),
        "ring_count": Lipinski.RingCount(mol),
        "aromatic_rings": Lipinski.NumAromaticRings(mol),
        "formal_charge": Chem.GetFormalCharge(mol),
    }


def fingerprint(smiles, bits=1024, radius=2):
    mol = molecule(smiles)
    if mol is None:
        return None
    fp = AllChem.GetMorganGenerator(radius=radius, fpSize=bits).GetFingerprint(mol)
    arr = np.zeros((bits,), dtype=np.uint8)
    DataStructs.ConvertToNumpyArray(fp, arr)
    return arr


def maccs(smiles):
    mol = molecule(smiles)
    if mol is None:
        return None
    fp = MACCSkeys.GenMACCSKeys(mol)
    arr = np.zeros((167,), dtype=np.uint8)
    DataStructs.ConvertToNumpyArray(fp, arr)
    return arr


def screen_properties(desc):
    if desc is None:
        return None
    lipinski_violations = sum([desc["molecular_weight"] > 500, desc["logp"] > 5, desc["hbd"] > 5, desc["hba"] > 10])
    veber_pass = desc["rotatable_bonds"] <= 10 and desc["tpsa"] <= 140
    cns_heuristic = desc["molecular_weight"] <= 450 and desc["tpsa"] <= 90 and 0 <= desc["logp"] <= 5 and desc["hbd"] <= 3
    return {"lipinski_violations": lipinski_violations, "veber_pass": veber_pass, "cns_property_heuristic_pass": cns_heuristic, "source_type": "rule_based_heuristic", "disclaimer": "Property filters do not establish exposure, safety, or efficacy."}


def clean_activities(rows, target_id, assay_metadata=None, strict=False):
    """Clean IC50 records; strict mode requires direct single-protein assay metadata."""
    by_smiles = {}
    assay_metadata = assay_metadata or {}
    quality = {"raw": len(rows), "invalid_smiles": 0, "excluded_endpoint_or_target": 0, "excluded_assay_or_organism": 0, "excluded_assay_confidence": 0, "excluded_data_quality_flag": 0, "excluded_value": 0, "accepted_measurements": 0}
    for r in rows:
        if r.get("target_chembl_id") != target_id or r.get("standard_type") != "IC50":
            quality["excluded_endpoint_or_target"] += 1
            continue
        if r.get("assay_type") not in (None, "B") or r.get("target_organism") not in (None, "Homo sapiens"):
            quality["excluded_assay_or_organism"] += 1
            continue
        assay = assay_metadata.get(r.get("assay_chembl_id"))
        if strict and (not assay or assay.get("confidence_score") != 9 or assay.get("relationship_type") != "D"):
            quality["excluded_assay_confidence"] += 1
            continue
        if strict and (r.get("data_validity_comment") or str(r.get("potential_duplicate")) == "1" or str(r.get("standard_flag")) == "0"):
            quality["excluded_data_quality_flag"] += 1
            continue
        try:
            value = float(r.get("standard_value"))
        except (ValueError, TypeError):
            value = -1
        if r.get("standard_units") != "nM" or r.get("standard_relation") != "=" or not math.isfinite(value) or value <= 0:
            quality["excluded_value"] += 1
            continue
        smiles = canonical(r.get("canonical_smiles") or r.get("smiles"))
        if smiles is None:
            quality["invalid_smiles"] += 1
            continue
        by_smiles.setdefault(smiles, []).append({"pic50": 9 - math.log10(value), "activity_id": r.get("activity_id"), "assay_id": r.get("assay_chembl_id"), "molecule_chembl_id": r.get("molecule_chembl_id"), "document_chembl_id": r.get("document_chembl_id"), "document_year": r.get("document_year"), "standard_value_nm": value, "assay_confidence_score": assay.get("confidence_score") if assay else None, "relationship_type": assay.get("relationship_type") if assay else None, "bao_format": r.get("bao_format")})
        quality["accepted_measurements"] += 1
    records = []
    for smiles, measures in by_smiles.items():
        values = [m["pic50"] for m in measures]
        records.append({"canonical_smiles": smiles, "pic50": float(np.median(values)), "replicate_range_pic50": float(max(values)-min(values)), "measurements": measures, "molecule_chembl_id": measures[0]["molecule_chembl_id"]})
    quality["unique_molecules"] = len(records)
    quality["duplicate_measurements_consolidated"] = quality["accepted_measurements"] - len(records)
    quality["conflicting_replicates_over_1_log_unit"] = sum(r["replicate_range_pic50"] > 1 for r in records)
    if strict:
        records = [r for r in records if r["replicate_range_pic50"] <= 1]
        quality["excluded_conflicting_molecules"] = quality["conflicting_replicates_over_1_log_unit"]
        quality["unique_molecules"] = len(records)
    return records, quality
