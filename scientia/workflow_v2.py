"""Phase 2 evidence-led workflow with actual conditional screening revision."""
import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, END
from . import retrieval
from .targets import discover, CATALOG, open_targets_associations
from .analysis import analyze
from .planner import make_plan
from .evidence import validate_papers
from .verification import verify_hypotheses, critique_result
from . import memory
from .chemistry import canonical, descriptors, screen_properties
from .reliability import predict_v2
from .config import ROOT, DATA, OUTPUTS, PUBMED_LIMIT, MAX_ITERATIONS, ARTIFACTS
from .schemas import ResearchResult
from .virtual_lab import capabilities as lab_capabilities, evaluate as lab_evaluate, admet as lab_admet, docking as lab_docking, molecular_intelligence as lab_molecular_intelligence, chemical_similarity as lab_chemical_similarity, scientific_reliability as lab_scientific_reliability
from .admet_model import available as admet_available, predict_batch as admet_predict_batch


class State(TypedDict, total=False):
    research_id: str
    disease: str
    iteration: int
    search_mode: str
    screening_mode: str
    papers: list
    targets: list
    selected_target: dict
    hypotheses: list
    llm_analysis: dict
    records: list
    screening_library: list
    dataset_statistics: dict
    dataset_version: str
    model_metrics: dict
    model_version: str
    candidates: list
    limitations: list
    research_iterations: list
    decision: str
    decision_reason: str
    status: str
    started_monotonic: float
    research_plan: dict
    evidence_quality: dict
    target_discovery: dict
    hypothesis_verification: dict
    capability_assessment: dict
    controller_decision: dict


def planning(state):
    return {"research_plan": make_plan(state["disease"], int(os.getenv("SCIENTIA_MAX_RUNTIME_SECONDS", "600"))), "status": "planning"}


def evidence(state):
    disease = state["disease"]
    if state.get("search_mode") == "targeted":
        terms = [f'"{alias}"' for seed in CATALOG for alias in seed["aliases"] if len(alias) > 5]
        query = f'"{disease}" AND (' + " OR ".join(terms) + ")"
    else:
        query = f'"{disease}" AND (target OR receptor OR enzyme)'
    papers = retrieval.pubmed(query, PUBMED_LIMIT)
    merged = {p["pmid"]: p for p in state.get("papers", []) if p.get("pmid")}
    before = len(merged)
    merged.update({p["pmid"]: p for p in papers if p.get("pmid")})
    updates = {"papers": list(merged.values()), "status": "retrieving_evidence"}
    if state.get("search_mode") == "targeted" and state.get("research_iterations"):
        history = [dict(item) for item in state["research_iterations"]]
        if history[-1]["decision"] == "retrieve_more_evidence":
            history[-1]["additional_evidence_retrieved"] = len(merged) - before
            updates["research_iterations"] = history
    return updates


def evidence_validation(state):
    check = validate_papers(state.get("papers", []))
    contradiction_query = state.get("research_plan", {}).get("queries", [{}, {}])[1].get("query")
    try:
        additional = retrieval.pubmed(contradiction_query, 5) if contradiction_query else []
        search_status = "completed"
    except (RuntimeError, ValueError, KeyError) as exc:
        additional, search_status = [], f"unavailable: {type(exc).__name__}: {exc}"
    return {"papers": check["papers"], "evidence_quality": {"coverage": check["coverage"], "rejected": check["rejected"],
            "validation_status": "passed" if check["papers"] else "insufficient_evidence",
            "contradiction_query": {"query": contradiction_query, "status": search_status,
                                    "retrieved_pmids": [p.get("pmid") for p in additional]}}, "status": "validating_evidence"}


def identify_targets(state):
    targets = discover(state.get("papers", []))
    selected = targets[0] if targets else {}
    associations = open_targets_associations(state["disease"])
    by_symbol = {t["gene_symbol"]: t for t in associations.get("targets", [])}
    targets = [{**t, "open_targets_association": by_symbol.get(t.get("gene_symbol"))} for t in targets]
    return {"targets": targets, "selected_target": targets[0] if targets else {},
            "target_discovery": associations, "status": "identifying_targets"}


def evidence_gate(state):
    if time.monotonic() - state.get("started_monotonic", time.monotonic()) > int(os.getenv("SCIENTIA_MAX_RUNTIME_SECONDS", "600")):
        return {"decision": "finish", "decision_reason": "Runtime budget reached", "limitations": state.get("limitations", []) + ["Runtime budget reached before further evidence retrieval"], "status": "evaluating"}
    if len(state.get("papers", [])) < 5 or not state.get("targets"):
        return {"decision": "retrieve_more_evidence", "decision_reason": "Fewer than five abstracts or no verified target mentions", "limitations": state.get("limitations", []) + ["Insufficient retrieved evidence for a supported target"], "status": "evaluating"}
    return {"decision": "continue", "decision_reason": "Abstract evidence and a verified human target are available", "status": "evaluating"}


def evidence_route(state):
    if state["decision"] == "finish":
        return "finish"
    if state["decision"] == "retrieve_more_evidence" and state.get("iteration", 0) < MAX_ITERATIONS - 1:
        return "revise"
    if state["decision"] == "retrieve_more_evidence":
        return "finish"
    return "continue"


def hypotheses(state):
    items = []
    for target in state.get("targets", []):
        pmids = target["supporting_pmids"]
        if not pmids or not set(pmids).issubset({p["pmid"] for p in state["papers"]}):
            continue
        items.append({"hypothesis_id": str(uuid.uuid4()), "hypothesis": f"Computationally evaluate compounds active against {target['name']} in the context of {state['disease']}.", "scientific_question": f"Does activity against {target['name']} justify further computational prioritization for {state['disease']}?", "biological_mechanism": "Target involvement suggested by retrieved abstracts; mechanism requires expert verification", "target_id": target["chembl_target_id"], "supporting_pmids": pmids, "contradictory_evidence": [], "assumptions": ["Abstract co-mention is not proof of therapeutic relevance"], "uncertainty": "Disease association and therapeutic direction are not established by this workflow", "limitations": ["Abstract-level evidence", "No experimental validation"], "proposed_evaluation": "Target-specific IC50 data quality, QSAR reliability, and property screening", "research_priority": "exploratory", "evidence_level": "abstract", "status": "unverified_computational_hypothesis"})
    llm = analyze(state["papers"], state["disease"], state["selected_target"]) if state.get("selected_target") else {"status": "no_supported_target", "claims": []}
    return {"hypotheses": items, "llm_analysis": llm, "status": "generating_hypotheses"}


def hypothesis_verification(state):
    checked = verify_hypotheses(state.get("hypotheses", []), state.get("targets", []), state.get("papers", []),
                                lambda target: target == "CHEMBL220" and (ARTIFACTS / "CHEMBL220_v2.joblib").exists())
    counts = {status: sum(h["status"] == status for h in checked) for status in sorted({h["status"] for h in checked})}
    return {"hypotheses": checked, "hypothesis_verification": {"status_counts": counts,
            "requires_human_review": any(h["status"] == "requires_revision" for h in checked)},
            "status": "verifying_hypotheses"}


def capability_check(state):
    target_id = state.get("selected_target", {}).get("chembl_target_id")
    supported = target_id == "CHEMBL220" and (ARTIFACTS / "CHEMBL220_v2.joblib").exists()
    return {"capability_assessment": {"selected_target_id": target_id, "qsar_model_available": supported,
            "model_status": "available" if supported else "unsupported",
            "decision": "evaluate_AChE" if supported else "abstain_from_target_specific_screening"},
            "status": "checking_capabilities"}


def dataset(state):
    selected = state.get("selected_target", {})
    target_id = selected.get("chembl_target_id")
    path = DATA / "processed/CHEMBL220_ic50_v2.json"
    if target_id == "CHEMBL220" and path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        known_structures = {r["canonical_smiles"] for r in data["records"]}
        known_ids = {m["molecule_chembl_id"] for r in data["records"] for m in r["measurements"]}
        library = []
        seen = set()
        for item in retrieval.chembl_molecules(200):
            smiles = canonical(item.get("canonical_smiles"))
            if not smiles or smiles in known_structures or smiles in seen or item["molecule_chembl_id"] in known_ids:
                continue
            seen.add(smiles)
            library.append({**item, "canonical_smiles": smiles})
        quality = dict(data["quality"])
        quality["exploratory_unique_structures"] = len(library)
        return {"records": data["records"], "screening_library": library, "dataset_statistics": quality, "dataset_version": data["dataset_version"], "status": "retrieving_compounds"}
    count = retrieval.chembl_activity_count(target_id) if target_id else 0
    return {"records": [], "screening_library": [], "dataset_statistics": {"raw_ic50_count_available": count, "usable_molecules": None}, "status": "retrieving_compounds", "limitations": state.get("limitations", []) + [f"No validated target-specific QSAR dataset is installed for {target_id}"]}


def model(state):
    if state.get("selected_target", {}).get("chembl_target_id") == "CHEMBL220" and (ARTIFACTS / "CHEMBL220_v2.json").exists():
        report = json.loads((ARTIFACTS / "CHEMBL220_v2.json").read_text(encoding="utf-8"))
        report["model"] = report["selected_model"]
        return {"model_metrics": report, "model_version": report["model_version"], "status": "training_model"}
    return {"model_metrics": {}, "status": "training_model"}


def screening(state):
    if not state.get("model_metrics"):
        return {"candidates": [], "status": "screening"}
    inputs = [{"smiles": r["canonical_smiles"], "id": r["molecule_chembl_id"], "experimental": r["pic50"], "activity_ids": [m["activity_id"] for m in r["measurements"]], "screening_status": "previously_measured"} for r in state["records"][:50]]
    inputs += [{"smiles": r["canonical_smiles"], "id": r["molecule_chembl_id"], "experimental": None, "activity_ids": [], "screening_status": "no_target_activity_in_retrieved_dataset"} for r in (state.get("screening_library", []) if state.get("screening_mode") == "restricted" else state.get("screening_library", [])[:100])]
    candidates = []
    for item in inputs:
        p = predict_v2(item["smiles"])
        if state.get("screening_mode") == "restricted" and item["screening_status"] != "previously_measured" and p["applicability_domain"] != "within_similarity_threshold":
            continue
        d = descriptors(item["smiles"])
        rules = screen_properties(d)
        penalty = -.5 * rules["lipinski_violations"]
        domain_penalty = -1 if p["applicability_domain"] != "within_similarity_threshold" else 0
        candidates.append({"candidate_id": item["id"] or str(uuid.uuid4()), "chembl_id": item["id"], "pubchem_cid": None, "canonical_smiles": item["smiles"], "target_id": "CHEMBL220", "experimental_pic50": item["experimental"], "screening_status": item["screening_status"], **p, "molecular_descriptors": d, "preliminary_screening": rules, "structural_alerts": None, "preliminary_ranking_score": round(p["predicted_pic50"] + penalty + domain_penalty, 3), "scoring_components": {"predicted_pic50": p["predicted_pic50"], "lipinski_penalty": penalty, "outside_domain_penalty": domain_penalty}, "data_provenance": {"source": "ChEMBL", "activity_ids": item["activity_ids"]}, "scientific_limitations": ["Prediction is not experimental validation", "Absence of a target measurement is established only within the retrieved dataset"]})
    candidates.sort(key=lambda c: c["preliminary_ranking_score"], reverse=True)
    return {"candidates": candidates, "status": "screening"}


def critique(state):
    limitations = list(state.get("limitations", []))
    limitations.extend(["Abstract-level evidence only", "No measured ADMET or clinical outcomes", "Predictions do not establish efficacy or safety"])
    llm = state.get("llm_analysis", {})
    if llm.get("status") == "unavailable":
        limitations.append("Local LLM output failed validation; deterministic hypotheses were used")
    if state.get("hypothesis_verification", {}).get("requires_human_review"):
        limitations.append("Potentially contradictory abstracts require human review; automated negation flags are not proof")
    exploratory = [c for c in state.get("candidates", []) if c["screening_status"] != "previously_measured"]
    outside = sum(c["applicability_domain"] != "within_similarity_threshold" for c in exploratory)
    fraction = outside / len(exploratory) if exploratory else 0
    if exploratory and fraction > .5 and state.get("screening_mode") != "restricted":
        decision, reason = "revise_screening", f"{outside}/{len(exploratory)} exploratory predictions outside similarity domain; restrict the candidate set"
    elif not state.get("model_metrics"):
        decision, reason = "finish", "No validated target-specific computational model; abstain from molecular screening"
    else:
        decision, reason = "finish", "Evidence and computational reliability checks completed within configured scope"
    return {"limitations": list(dict.fromkeys(limitations)), "decision": decision, "decision_reason": reason, "status": "evaluating"}


def controller_review(state):
    reason = state.get("decision_reason") or "Evidence and target-specific capability checks completed"
    return {"controller_decision": {"decision": state.get("decision", "finish"), "reason": reason,
            "supporting_pmids": [p["pmid"] for p in state.get("papers", [])[:5]],
            "model_status": state.get("capability_assessment", {}).get("model_status", "not_checked"),
            "hypothesis_review_required": state.get("hypothesis_verification", {}).get("requires_human_review", False),
            "human_review_required": True}, "status": "awaiting_human_review"}


def critic_route(state):
    if time.monotonic() - state.get("started_monotonic", time.monotonic()) > int(os.getenv("SCIENTIA_MAX_RUNTIME_SECONDS", "600")):
        return "finish"
    return "revise" if state.get("decision") == "revise_screening" and state.get("iteration", 0) < MAX_ITERATIONS - 1 else "finish"


def iterate(state):
    n = state.get("iteration", 0) + 1
    decision = state["decision"]
    if decision == "retrieve_more_evidence":
        return {"iteration": n, "search_mode": "targeted", "research_iterations": state.get("research_iterations", []) + [{"iteration": n, "trigger": "insufficient_evidence", "decision": "retrieve_more_evidence", "reason": state["decision_reason"], "additional_evidence_retrieved": None, "changes_to_hypothesis": None, "remaining_limitations": ["Target seed catalog has finite coverage"]}]}
    revised = [dict(h, assumptions=h["assumptions"] + ["Screening restricted to compounds within the model similarity domain"]) for h in state.get("hypotheses", [])]
    return {"iteration": n, "screening_mode": "restricted", "hypotheses": revised, "research_iterations": state.get("research_iterations", []) + [{"iteration": n, "trigger": "unreliable_predictions", "decision": "revise_screening", "reason": state["decision_reason"], "additional_evidence_retrieved": 0, "changes_to_hypothesis": "Restricted computational screening to the measured applicability domain", "remaining_limitations": ["Similarity is a heuristic domain indicator"]}]}


def iterate_route(state):
    return "evidence" if state["decision"] == "retrieve_more_evidence" else "screening"


graph = StateGraph(State)
for name, fn in [("planning", planning), ("evidence", evidence), ("evidence_validation", evidence_validation), ("targets", identify_targets), ("evidence_gate", evidence_gate), ("hypotheses", hypotheses), ("hypothesis_verification", hypothesis_verification), ("capability_check", capability_check), ("dataset", dataset), ("model", model), ("screening", screening), ("critique", critique), ("iterate", iterate), ("controller_review", controller_review)]:
    graph.add_node(name, fn)
graph.set_entry_point("planning")
for a, b in [("planning", "evidence"), ("evidence", "evidence_validation"), ("evidence_validation", "targets"), ("targets", "evidence_gate"), ("hypotheses", "hypothesis_verification"), ("hypothesis_verification", "capability_check"), ("capability_check", "dataset"), ("dataset", "model"), ("model", "screening"), ("screening", "critique"), ("controller_review", END)]:
    graph.add_edge(a, b)
graph.add_conditional_edges("evidence_gate", evidence_route, {"revise": "iterate", "continue": "hypotheses", "finish": "controller_review"})
graph.add_conditional_edges("critique", critic_route, {"revise": "iterate", "finish": "controller_review"})
graph.add_conditional_edges("iterate", iterate_route, {"evidence": "evidence", "screening": "screening"})
workflow = graph.compile()


def run(disease, research_id=None, on_status=None):
    state = {"research_id": research_id or str(uuid.uuid4()), "disease": disease, "iteration": 0, "search_mode": "general", "screening_mode": "initial", "papers": [], "targets": [], "hypotheses": [], "research_iterations": [], "limitations": [], "started_monotonic": time.monotonic()}
    saved_report = json.loads((ARTIFACTS / "CHEMBL220_v2.json").read_text()) if (ARTIFACTS / "CHEMBL220_v2.json").exists() else {}
    memory.start(state["research_id"], disease, saved_report.get("model_version") if "alzheimer" in disease.lower() else None,
                 saved_report.get("dataset_version") if "alzheimer" in disease.lower() else None)
    stage_started = time.monotonic()
    stage_timestamp = datetime.now(timezone.utc).isoformat()
    try:
        for update in workflow.stream(state, config={"recursion_limit": 32}, stream_mode="updates"):
            for agent_name, changes in update.items():
                elapsed = time.monotonic() - stage_started
                state.update(changes)
                refs = [p.get("pmid") for p in state.get("papers", []) if p.get("pmid")]
                memory.event(state["research_id"], agent_name, "completed", stage_timestamp,
                             input_refs=refs[:20], output_refs=[t.get("chembl_target_id") for t in state.get("targets", []) if t.get("chembl_target_id")][:10],
                             decision_summary=changes.get("decision_reason") or changes.get("status"),
                             validation_status=(changes.get("evidence_quality") or {}).get("validation_status") or (changes.get("capability_assessment") or {}).get("model_status"),
                             runtime_seconds=elapsed, iteration=state.get("iteration", 0),
                             payload={"status": changes.get("status"), "decision": changes.get("decision"),
                                      "paper_count": len(state.get("papers", [])), "candidate_count": len(state.get("candidates", [])),
                                      "evidence_records": state.get("papers", []) if agent_name == "evidence_validation" else None,
                                      "hypotheses": state.get("hypotheses", []) if agent_name in ("hypotheses", "hypothesis_verification", "iterate") else None,
                                      "hypothesis_statuses": [h.get("status") for h in state.get("hypotheses", [])],
                                      "research_iterations": state.get("research_iterations", [])})
                if on_status and changes.get("status"):
                    on_status(changes["status"])
                stage_started = time.monotonic()
                stage_timestamp = datetime.now(timezone.utc).isoformat()
    except Exception as exc:
        memory.event(state["research_id"], "research_controller", "failed", stage_timestamp, decision_summary="Workflow stage failed",
                     error=f"{type(exc).__name__}: {exc}", runtime_seconds=time.monotonic()-stage_started, iteration=state.get("iteration", 0))
        memory.finish(state["research_id"], "failed", None, state.get("model_version"), state.get("dataset_version"), [str(exc)])
        raise
    candidates = state.get("candidates", [])
    if candidates:
        state["hypotheses"] = [{**h, "status": "computationally_evaluated"} if h.get("target_id") == "CHEMBL220" and h.get("status") == "evidence_supported" else h for h in state.get("hypotheses", [])]
        state["hypothesis_verification"]["status_counts"] = {status: sum(h["status"] == status for h in state["hypotheses"]) for status in sorted({h["status"] for h in state["hypotheses"]})}
    budget_remaining = state.get("research_plan", {}).get("runtime_budget_seconds", 600) - (time.monotonic()-state["started_monotonic"])
    dock_ids = {id(c) for c in [c for c in candidates if c["screening_status"] != "previously_measured" and c["applicability_domain"] == "within_similarity_threshold"][:3]}
    admet_ids = [c for c in candidates if c["screening_status"] != "previously_measured" and c["applicability_domain"] == "within_similarity_threshold"][:3]
    if budget_remaining < 120:
        dock_ids, admet_ids = set(), []
        state["limitations"] = list(dict.fromkeys(state.get("limitations", []) + ["Optional virtual-lab modules skipped because runtime budget was nearly exhausted"]))
    admet_results = {}
    if admet_ids and admet_available():
        try:
            for candidate, prediction in zip(admet_ids, admet_predict_batch([c["canonical_smiles"] for c in admet_ids])):
                admet_results[id(candidate)] = prediction
        except Exception as exc:
            for candidate in admet_ids:
                admet_results[id(candidate)] = {"module": "admet_pretrained", "status": "failed", "available": True,
                                                "endpoints": [], "reason": f"{type(exc).__name__}: {exc}"}
    for candidate in candidates:
        candidate["virtual_lab"] = {"qsar": {"status": "completed", "value": candidate["predicted_pic50"]},
                                    "molecular_intelligence": lab_molecular_intelligence(candidate["canonical_smiles"]),
                                    "molecular_properties": {"status": "completed", "value": candidate["molecular_descriptors"]},
                                    "chemical_similarity": lab_chemical_similarity(candidate),
                                    "scientific_reliability": lab_scientific_reliability(candidate),
                                    "admet_pretrained": admet_results.get(id(candidate), lab_admet(candidate["canonical_smiles"])),
                                    "docking": lab_docking(candidate["canonical_smiles"], execute=id(candidate) in dock_ids)}
        candidate["scientific_evaluation"] = lab_evaluate(candidate)
        candidate["virtual_lab"]["multi_model_evaluation"] = {"status": "completed", "value": candidate["scientific_evaluation"]}
    result = {"schema_version": "1.0", "research_id": state["research_id"], "disease": disease, "status": "completed" if candidates else "partially_completed", "research_summary": f"Retrieved {len(state.get('papers', []))} PubMed abstracts, identified {len(state.get('targets', []))} verified human target records, and returned {len(candidates)} computational screening entries.", "scientific_evidence": state.get("papers", []), "biological_targets": state.get("targets", []), "hypotheses": state.get("hypotheses", []), "dataset_statistics": state.get("dataset_statistics", {}), "model_metrics": state.get("model_metrics", {}), "compound_candidates": candidates, "research_iterations": state.get("research_iterations", []), "optimization_inputs": {"candidate_metrics": [{"candidate_id": c["candidate_id"], "predicted_pic50": c["predicted_pic50"], "uncertainty_half_width_pic50": c.get("prediction_uncertainty", {}).get("half_width_pic50"), "max_training_tanimoto": c["max_training_tanimoto"], "applicability_domain": c["applicability_domain"], "lipinski_violations": c["preliminary_screening"]["lipinski_violations"], "dataset_membership": c.get("dataset_membership"), "abstain_from_qsar_prioritization": c["scientific_evaluation"]["abstain_from_qsar_prioritization"], "docking_score_kcal_mol": c["virtual_lab"]["docking"].get("score_kcal_mol"), "admet_model_predictions": c["virtual_lab"]["admet_pretrained"].get("endpoints") if c["virtual_lab"]["admet_pretrained"]["status"] == "completed" else None} for c in candidates]}, "uncertainties": ["CV residual envelope is empirical and not a calibrated clinical confidence interval"], "limitations": state.get("limitations", []), "sources": ["PubMed E-utilities", "ChEMBL REST API"], "generated_at": datetime.now(timezone.utc).isoformat(), "llm_analysis": state.get("llm_analysis", {"status": "disabled", "claims": []}), "dataset_version": state.get("dataset_version"), "model_version": state.get("model_version"), "virtual_lab_capabilities": lab_capabilities(), "module_execution": {"qsar": "completed" if candidates else "unsupported", "molecular_properties": "completed" if candidates else "skipped", "scientific_reliability": "completed" if candidates else "skipped", "admet_pretrained": "completed" if any(c["virtual_lab"]["admet_pretrained"]["status"] == "completed" for c in candidates) else "failed" if any(c["virtual_lab"]["admet_pretrained"]["status"] == "failed" for c in candidates) else "skipped" if candidates else "unsupported", "docking": "completed" if any(c["virtual_lab"]["docking"]["status"] == "completed" for c in candidates) else "failed" if any(c["virtual_lab"]["docking"]["status"] == "failed" for c in candidates) else "skipped" if candidates else "unsupported"}}
    result["module_execution"].update({
        "molecular_intelligence": "completed" if candidates else "skipped",
        "chemical_similarity": "completed" if candidates else "skipped",
        "multi_model_evaluation": "completed" if candidates else "skipped",
    })
    result["optimization_inputs"].update({"schema_version": "1.0", "target_id": state.get("selected_target", {}).get("chembl_target_id"),
                                           "model_version": result.get("model_version"), "dataset_version": result.get("dataset_version"),
                                           "scientific_status": "computational_predictions" if candidates else "unavailable",
                                           "limitations": list(result["limitations"])})
    for item, candidate in zip(result["optimization_inputs"]["candidate_metrics"], candidates):
        item.update({"experimental_pic50": candidate.get("experimental_pic50"),
                     "experimental_value_source": "ChEMBL IC50" if candidate.get("experimental_pic50") is not None else None,
                     "prediction_source_type": candidate.get("prediction_source_type"),
                     "calculated_descriptors": candidate.get("molecular_descriptors"),
                     "heuristic_ranking_score": candidate.get("preliminary_ranking_score"),
                     "reliability_warnings": candidate.get("reliability_warnings", [])})
    result.update({"research_plan": state.get("research_plan"), "evidence_quality_assessment": state.get("evidence_quality"),
                   "target_discovery": state.get("target_discovery"), "hypothesis_verification": state.get("hypothesis_verification"),
                   "capability_assessment": state.get("capability_assessment"), "controller_decision": state.get("controller_decision"),
                   "human_review_status": "pending"})
    result["scientific_critic"] = critique_result(result)
    result["agent_execution_history"] = memory.history(state["research_id"])
    result = ResearchResult.model_validate(result).model_dump(mode="json")
    (OUTPUTS / f"{result['research_id']}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    memory.event(state["research_id"], "final_reporting", "completed", datetime.now(timezone.utc).isoformat(),
                 output_refs=[f"outputs/{result['research_id']}.json"], decision_summary=result["scientific_critic"]["decision"],
                 validation_status=result["scientific_critic"]["status"], runtime_seconds=0, iteration=state.get("iteration", 0),
                 payload={"status": result["status"], "limitations": result["limitations"]})
    result["agent_execution_history"] = memory.history(state["research_id"])
    (OUTPUTS / f"{result['research_id']}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    memory.finish(state["research_id"], result["status"], f"outputs/{result['research_id']}.json",
                  result.get("model_version"), result.get("dataset_version"), result["limitations"])
    return result
