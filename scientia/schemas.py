"""Versioned public integration schema."""
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    candidate_id: str
    chembl_id: str | None
    pubchem_cid: int | None
    canonical_smiles: str
    target_id: str
    experimental_pic50: float | None
    screening_status: Literal["previously_measured", "no_target_activity_in_retrieved_dataset"]
    predicted_pic50: float
    prediction_units: Literal["pIC50"]
    tree_spread_pic50: float | None
    max_training_tanimoto: float
    applicability_domain: str
    prediction_source_type: Literal["ml_prediction"]
    molecular_descriptors: dict[str, Any]
    preliminary_screening: dict[str, Any]
    structural_alerts: list[str] | None
    preliminary_ranking_score: float
    scoring_components: dict[str, float]
    data_provenance: dict[str, Any]
    scientific_limitations: list[str]
    dataset_membership: str | None = None
    model_version: str | None = None
    dataset_version: str | None = None
    prediction_uncertainty: dict[str, Any] | None = None
    reliability_warnings: list[str] = Field(default_factory=list)
    virtual_lab: dict[str, Any] | None = None
    scientific_evaluation: dict[str, Any] | None = None


class ResearchResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["1.0"]
    research_id: str
    disease: str
    status: Literal["completed", "partially_completed"]
    research_summary: str
    scientific_evidence: list[dict[str, Any]]
    biological_targets: list[dict[str, Any]]
    hypotheses: list[dict[str, Any]]
    dataset_statistics: dict[str, Any]
    model_metrics: dict[str, Any]
    compound_candidates: list[Candidate]
    research_iterations: list[dict[str, Any]]
    optimization_inputs: dict[str, Any]
    uncertainties: list[str]
    limitations: list[str]
    sources: list[str]
    generated_at: str
    llm_analysis: dict[str, Any] = Field(default_factory=lambda: {"status": "unavailable"})
    dataset_version: str | None = None
    model_version: str | None = None
    virtual_lab_capabilities: dict[str, Any] | None = None
    module_execution: dict[str, Any] | None = None
    research_plan: dict[str, Any] | None = None
    evidence_quality_assessment: dict[str, Any] | None = None
    target_discovery: dict[str, Any] | None = None
    hypothesis_verification: dict[str, Any] | None = None
    capability_assessment: dict[str, Any] | None = None
    controller_decision: dict[str, Any] | None = None
    scientific_critic: dict[str, Any] | None = None
    agent_execution_history: list[dict[str, Any]] | None = None
    human_review_status: str | None = None
