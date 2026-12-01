"""Capability-aware bounded plans, with no implied experimental access."""
import re
from .virtual_lab import capabilities
from .evidence import decompose_query
from .config import ARTIFACTS


def make_plan(disease, runtime_budget_seconds=600):
    if not isinstance(disease, str) or len(disease.strip()) < 3 or len(disease) > 200:
        raise ValueError("Research objective must name a disease in 3–200 characters")
    if re.search(r"\b(how to synthesize|synthesis instructions|weaponize|clinical dose|treatment recommendation)\b", disease, re.I):
        raise ValueError("Objective is outside benign computational research scope")
    caps = capabilities()
    target_model = "CHEMBL220_v2" if "alzheimer" in disease.lower() and (ARTIFACTS / "CHEMBL220_v2.joblib").exists() else None
    return {"research_objective": f"Assess evidence and computational research options for {disease.strip()}",
            "disease": disease.strip(),
            "scientific_questions": ["Which human targets have source-linked disease evidence?", "Which validated computational modules apply to the selected target?", "What evidence and uncertainty remain?"],
            "evidence_requirements": ["Identifiable PubMed records", "Source-verifiable abstract excerpts", "Verified human target identifiers"],
            "queries": decompose_query(disease), "available_computational_capabilities": caps,
            "target_specific_qsar_model": target_model,
            "required_datasets": ["PubMed abstracts", "ChEMBL human target records"] + (["CHEMBL220-IC50-direct-1affe215032b"] if target_model else []),
            "research_constraints": ["Benign therapeutic computational research only", "No synthesis or clinical recommendations", "No unsupported target-specific molecular prediction"],
            "validation_requirements": ["Publication metadata and quote checks", "Target identity verification", "Model and dataset version checks", "Applicability-domain review"],
            "runtime_budget_seconds": max(30, min(int(runtime_budget_seconds), 900)),
            "stopping_conditions": ["Evidence insufficient after one revision", "Unsupported target model", "Runtime budget exhausted", "Computational evaluation complete"],
            "missing_information": ["Independent experimental validation", "Measured human ADMET and safety outcomes"],
            "status": "planned"}
