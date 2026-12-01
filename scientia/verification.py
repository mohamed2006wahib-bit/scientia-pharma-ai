"""Hypothesis and final-report checks; unresolved assertions remain provisional."""
from .evidence import assess_target_evidence


def verify_hypotheses(hypotheses, targets, papers, model_available):
    known = {t.get("chembl_target_id"): t for t in targets}
    checked = []
    for h in hypotheses:
        target = known.get(h.get("target_id"))
        support = set(h.get("supporting_pmids") or [])
        valid = {p.get("pmid") for p in papers}
        if not target or not support or not support.issubset(valid):
            status, reason = "insufficient_evidence", "Missing identified target or cited PMID"
            assessment = None
        else:
            assessment = assess_target_evidence(target, papers)
            if assessment["potentially_contradictory_pmids"]:
                status, reason = "requires_revision", "Potentially contradictory abstracts require manual review"
            elif not model_available(h.get("target_id")):
                status, reason = "evidence_supported", "Abstract mentions verified; computational model unavailable"
            else:
                status, reason = "evidence_supported", "Abstract mentions verified; computational evaluation feasible"
        checked.append({**h, "status": status, "verification": {"reason": reason, "evidence_assessment": assessment,
                         "computational_feasibility": bool(model_available(h.get("target_id"))),
                         "missing_evidence": ["Full-text review", "Independent disease-target validation"],
                         "scientific_consistency": "requires_human_review"}})
    return checked


def critique_result(result):
    issues = []
    evidence_ids = {str(p.get("pmid")) for p in result.get("scientific_evidence", [])}
    for h in result.get("hypotheses", []):
        if not set(map(str, h.get("supporting_pmids", []))).issubset(evidence_ids):
            issues.append({"type": "invalid_citation", "hypothesis_id": h.get("hypothesis_id")})
        if h.get("status") in ("insufficient_evidence", "contradicted", "requires_revision"):
            issues.append({"type": "unresolved_hypothesis", "hypothesis_id": h.get("hypothesis_id")})
    for c in result.get("compound_candidates", []):
        if c.get("experimental_pic50") is None and c.get("prediction_source_type") != "ml_prediction":
            issues.append({"type": "prediction_measurement_confusion", "candidate_id": c.get("candidate_id")})
        if c.get("applicability_domain") != "within_similarity_threshold":
            issues.append({"type": "unreliable_prediction", "candidate_id": c.get("candidate_id")})
    if not result.get("limitations"):
        issues.append({"type": "missing_limitations"})
    return {"status": "requires_human_review" if issues else "passed_with_limitations", "issues": issues,
            "decision": "abstain_from_scientific_conclusion" if issues else "report_computational_findings_only",
            "checks": ["citation_identifiers", "hypothesis_status", "prediction_measurement_type", "applicability_domain", "limitations"]}
