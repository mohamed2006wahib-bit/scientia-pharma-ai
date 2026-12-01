# Phase 2 implementation plan

1. Freeze the Phase 1 artifacts and reproduce baseline tests and metrics. Complete the audit.
2. Retrieve the remaining real ChEMBL AChE IC50 pages; apply assay-confidence and human binding filters; retain provenance and analyze replicate conflict and activity/scaffold distributions.
3. Define a new immutable scaffold holdout for expanded data. Compare molecular representations and CPU-appropriate regressors with group-aware validation. Save models, diagnostics, plots, and reliability metadata. Promote a model only if validation and held-out evidence support it.
4. Repair local LLM output with a compact strict schema, bounded retries, and citation checks. Keep deterministic fallback if live validation fails.
5. Add hybrid evidence retrieval and disease-specific target discovery. Use an explicit decision node for evidence, dataset, and model reliability, with bounded iteration records.
6. Deduplicate the exploratory screening library by standardized structure and report training/test membership and applicability warnings. Keep API v1 fields stable while adding optional metadata.
7. Expand tests, rerun real Alzheimer and cross-disease demonstrations, and update all Phase 2 reports and integration documentation with actual results.

Optional pretrained ADMET and docking remain gated on reliable execution and documentation.
