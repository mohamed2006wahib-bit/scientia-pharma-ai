"""Bounded, provenance-first research graph."""
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from langgraph.graph import StateGraph, END
from typing_extensions import TypedDict
from . import retrieval
from .analysis import analyze
from .chemistry import clean_activities, descriptors, screen_properties
from .qsar import train, predict
from .config import ACTIVITY_LIMIT, MAX_ITERATIONS, OUTPUTS, PUBMED_LIMIT, DATA
from .schemas import ResearchResult


class State(TypedDict, total=False):
    research_id: str
    disease: str
    status: str
    iteration: int
    papers: list
    targets: list
    selected_target: dict
    hypotheses: list
    llm_analysis: dict
    activities: list
    screening_library: list
    records: list
    dataset_statistics: dict
    model_metrics: dict
    candidates: list
    research_iterations: list
    limitations: list
    uncertainties: list
    error: str


TARGET_TERMS = [("acetylcholinesterase", "CHEMBL220", "ACHE"), ("butyrylcholinesterase", "CHEMBL1914", "BCHE"), ("BACE1", "CHEMBL4822", "BACE1")]


def evidence(state):
    query = state["disease"] + " AND (acetylcholinesterase OR butyrylcholinesterase OR BACE1)"
    if state.get("iteration", 0):
        query += " AND (therapeutic target OR inhibitor)"
    papers = retrieval.pubmed(query, PUBMED_LIMIT)
    existing = {p["pmid"]: p for p in state.get("papers", [])}
    existing.update({p["pmid"]: p for p in papers})
    return {"papers": list(existing.values()), "status": "retrieving_evidence"}


def targets(state):
    out = []
    for term, chembl_id, gene in TARGET_TERMS:
        supporting = [p["pmid"] for p in state["papers"] if term.lower() in (p["title"] + " " + p["abstract"]).lower() or gene.lower() in (p["title"] + " " + p["abstract"]).lower()]
        if supporting:
            out.append({"name": term, "gene_symbol": gene, "chembl_target_id": chembl_id, "supporting_pmids": supporting, "evidence_strength": "abstract_mentions_only", "therapeutic_validation": "not_established_by_this_workflow"})
    return {"targets": out, "status": "identifying_targets"}


def hypotheses(state):
    items = []
    llm_analysis = analyze(state["papers"], state["disease"], state["targets"][0]) if state["targets"] else {"status": "no_supported_target", "claims": [], "summary": None}
    for target in state["targets"]:
        items.append({"hypothesis_id": str(uuid.uuid4()), "hypothesis": f"Compounds active against {target['name']} may be worth computational evaluation for {state['disease']} research.", "target_id": target["chembl_target_id"], "supporting_pmids": target["supporting_pmids"], "evidence_level": "abstract", "status": "unverified_computational_hypothesis", "proposed_evaluation": "Target-specific IC50 QSAR and molecular property screening", "uncertainty": "Abstract mentions do not prove causal disease relevance or efficacy."})
    return {"hypotheses": items, "llm_analysis": llm_analysis, "status": "generating_hypotheses"}


def compounds(state):
    limitations = state.get("limitations", []).copy()
    for target in sorted(state["targets"], key=lambda t: len(t["supporting_pmids"]), reverse=True):
        rows = retrieval.chembl_activities(target["chembl_target_id"], ACTIVITY_LIMIT)
        records, quality = clean_activities(rows, target["chembl_target_id"])
        if len(records) >= 40:
            measured = {r["molecule_chembl_id"] for r in records}
            library = [m for m in retrieval.chembl_molecules(200) if m["molecule_chembl_id"] not in measured and m["canonical_smiles"]]
            quality["unmeasured_library_molecules"] = len(library)
            return {"selected_target": target, "activities": rows, "records": records, "screening_library": library, "dataset_statistics": quality, "status": "retrieving_compounds", "limitations": limitations}
        limitations.append(f"{target['chembl_target_id']}: only {len(records)} usable unique IC50 molecules in retrieval limit")
    return {"activities": [], "records": [], "dataset_statistics": {}, "status": "retrieving_compounds", "limitations": limitations}


def modeling(state):
    if not state.get("records"):
        return {"model_metrics": {}, "status": "training_model"}
    report = train(state["records"], state["selected_target"]["chembl_target_id"])
    return {"model_metrics": report, "status": "training_model"}


def screening(state):
    if not state.get("model_metrics"):
        return {"candidates": [], "status": "screening"}
    target_id = state["selected_target"]["chembl_target_id"]
    # Separate known measured compounds from an exploratory ChEMBL molecule library.
    candidates = []
    inputs = [{"canonical_smiles": r["canonical_smiles"], "molecule_chembl_id": r["molecule_chembl_id"], "experimental_pic50": r["pic50"], "activity_ids": [m["activity_id"] for m in r["measurements"]], "screening_status": "previously_measured"} for r in state["records"][:50]]
    inputs += [{"canonical_smiles": m["canonical_smiles"], "molecule_chembl_id": m["molecule_chembl_id"], "experimental_pic50": None, "activity_ids": [], "screening_status": "no_target_activity_in_retrieved_dataset"} for m in state.get("screening_library", [])[:100]]
    for record in inputs:
        smiles = record["canonical_smiles"]
        d = descriptors(smiles)
        if d is None:
            continue
        p = predict(smiles, target_id)
        screen = screen_properties(d)
        score = p["predicted_pic50"] - .5 * screen["lipinski_violations"] - (1 if p["applicability_domain"] != "within_similarity_threshold" else 0)
        candidates.append({"candidate_id": record["molecule_chembl_id"] or str(uuid.uuid4()), "chembl_id": record["molecule_chembl_id"], "pubchem_cid": None, "canonical_smiles": smiles, "target_id": target_id, "experimental_pic50": record["experimental_pic50"], "screening_status": record["screening_status"], **p, "molecular_descriptors": d, "preliminary_screening": screen, "structural_alerts": None, "preliminary_ranking_score": round(score, 3), "scoring_components": {"predicted_pic50": p["predicted_pic50"], "lipinski_penalty": -.5 * screen["lipinski_violations"], "outside_domain_penalty": -(1 if p["applicability_domain"] != "within_similarity_threshold" else 0)}, "data_provenance": {"source": "ChEMBL", "activity_ids": record["activity_ids"]}, "scientific_limitations": ["No experimental validation of this prediction", "Absence of target activity in retrieved dataset does not prove unmeasured globally"]})
    candidates.sort(key=lambda c: c["preliminary_ranking_score"], reverse=True)
    return {"candidates": candidates, "status": "screening"}


def critique(state):
    limitations = state.get("limitations", []).copy()
    if not state.get("papers"):
        limitations.append("No PubMed abstract evidence retrieved")
    if not state.get("targets"):
        limitations.append("No supported target mentions identified")
    if not state.get("model_metrics"):
        limitations.append("No QSAR model trained")
    elif state["model_metrics"]["test"]["r2"] < 0:
        limitations.append("Held-out scaffold test R2 is negative; predictions are unreliable")
    limitations.extend(["Abstract-level evidence only", "No experimental validation of screened predictions", "No measured ADMET or clinical outcomes"])
    return {"limitations": list(dict.fromkeys(limitations)), "status": "evaluating"}


def route(state):
    if (not state.get("papers") or not state.get("targets")) and state.get("iteration", 0) < MAX_ITERATIONS - 1:
        return "iterate"
    return "finish"


def iterate(state):
    n = state.get("iteration", 0) + 1
    return {"iteration": n, "research_iterations": state.get("research_iterations", []) + [{"iteration": n, "reason": "Insufficient initial abstract evidence; refined PubMed query"}]}


graph = StateGraph(State)
for name, fn in [("evidence", evidence), ("targets", targets), ("hypotheses", hypotheses), ("compounds", compounds), ("modeling", modeling), ("screening", screening), ("critique", critique), ("iterate", iterate)]:
    graph.add_node(name, fn)
graph.set_entry_point("evidence")
for start, end in [("evidence", "targets"), ("targets", "hypotheses"), ("hypotheses", "compounds"), ("compounds", "modeling"), ("modeling", "screening"), ("screening", "critique"), ("iterate", "evidence")]:
    graph.add_edge(start, end)
graph.add_conditional_edges("critique", route, {"iterate": "iterate", "finish": END})
workflow = graph.compile()


def run(disease, research_id=None, on_status=None):
    state = {"research_id": research_id or str(uuid.uuid4()), "disease": disease, "iteration": 0, "papers": [], "targets": [], "hypotheses": [], "research_iterations": [], "limitations": []}
    for update in workflow.stream(state, config={"recursion_limit": 20}, stream_mode="updates"):
        for changes in update.values():
            state.update(changes)
            if on_status and changes.get("status"):
                on_status(changes["status"])
    result = {"schema_version": "1.0", "research_id": state["research_id"], "disease": disease, "status": "completed" if state.get("candidates") else "partially_completed", "research_summary": f"Retrieved {len(state.get('papers', []))} PubMed abstracts and screened {len(state.get('candidates', []))} previously measured ChEMBL compounds.", "scientific_evidence": state.get("papers", []), "biological_targets": state.get("targets", []), "hypotheses": state.get("hypotheses", []), "dataset_statistics": state.get("dataset_statistics", {}), "model_metrics": state.get("model_metrics", {}), "compound_candidates": state.get("candidates", []), "research_iterations": state.get("research_iterations", []), "optimization_inputs": {"candidate_metrics": [{"candidate_id": c["candidate_id"], "predicted_pic50": c["predicted_pic50"], "tree_spread_pic50": c["tree_spread_pic50"], "lipinski_violations": c["preliminary_screening"]["lipinski_violations"], "applicability_domain": c["applicability_domain"]} for c in state.get("candidates", [])]}, "uncertainties": ["Tree spread is a model disagreement indicator, not a calibrated interval"], "limitations": state.get("limitations", []), "sources": ["PubMed E-utilities", "ChEMBL REST API"], "generated_at": datetime.now(timezone.utc).isoformat()}
    result["research_summary"] = f"Retrieved {len(state.get('papers', []))} PubMed abstracts and screened {len(state.get('candidates', []))} ChEMBL molecules, with measured and exploratory library compounds labeled separately."
    result["llm_analysis"] = state.get("llm_analysis", {"status": "unavailable"})
    processed = DATA / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    (processed / f"{state.get('selected_target', {}).get('chembl_target_id', 'none')}_ic50.json").write_text(json.dumps({"source": "ChEMBL REST API", "generated_at": result["generated_at"], "records": state.get("records", []), "quality": state.get("dataset_statistics", {})}, indent=2), encoding="utf-8")
    result = ResearchResult.model_validate(result).model_dump(mode="json")
    (OUTPUTS / f"{result['research_id']}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
