"""Evidence-led matching against a configurable ChEMBL target seed catalog."""
import json
import re
import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path
import httpx
from . import retrieval
from .config import CACHE

CATALOG = json.loads((Path(__file__).resolve().parents[1] / "configs/target_seeds.json").read_text(encoding="utf-8"))


def _mentions(text, aliases):
    found = []
    for alias in aliases:
        # Short acronyms require exact case to avoid ordinary-word false positives.
        flags = 0 if len(alias) <= 5 else re.IGNORECASE
        if re.search(r"(?<![A-Za-z0-9])" + re.escape(alias) + r"(?![A-Za-z0-9])", text, flags):
            found.append(alias)
    return found


def discover(papers):
    targets = []
    for seed in CATALOG:
        support = []
        aliases_found = set()
        for p in papers:
            aliases = _mentions((p.get("title") or "") + " " + (p.get("abstract") or ""), seed["aliases"])
            if aliases and p.get("pmid"):
                support.append(p["pmid"])
                aliases_found.update(aliases)
        if not support:
            continue
        t = retrieval.chembl_target(seed["chembl_target_id"])
        if t.get("organism") != "Homo sapiens" or t.get("target_type") != "SINGLE PROTEIN":
            continue
        components = t.get("target_components") or []
        symbols = [s.get("component_synonym") for c in components for s in c.get("target_component_synonyms", []) if s.get("syn_type") == "GENE_SYMBOL"]
        targets.append({"name": t.get("pref_name"), "gene_symbol": symbols[0] if symbols else None, "chembl_target_id": t["target_chembl_id"], "uniprot_id": components[0].get("accession") if components else None, "supporting_pmids": list(dict.fromkeys(support)), "matched_aliases": sorted(aliases_found), "evidence_strength": "abstract_mentions_only", "therapeutic_validation": "not_established_by_this_workflow", "target_metadata_source": "ChEMBL target record"})
    targets.sort(key=lambda t: len(t["supporting_pmids"]), reverse=True)
    return targets


def open_targets_associations(disease, limit=5):
    """One bounded disease query; scores are associations, not therapeutic proof."""
    key = hashlib.sha256(disease.strip().lower().encode()).hexdigest()[:16]
    path = CACHE / f"opentargets_{key}.json"
    if path.exists():
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            age = datetime.now(timezone.utc) - datetime.fromisoformat(saved["retrieved_at"])
            if os.getenv("SCIENTIA_OFFLINE") == "1" or age.days < 30:
                return {**saved["result"], "cache_status": "cached"}
        except (ValueError, KeyError, TypeError):
            if os.getenv("SCIENTIA_OFFLINE") == "1":
                return {"status": "unavailable", "reason": "corrupted_offline_open_targets_cache", "targets": []}
    if os.getenv("SCIENTIA_OFFLINE") == "1":
        return {"status": "unavailable", "reason": "no_offline_open_targets_cache", "targets": []}
    endpoint = "https://api.platform.opentargets.org/api/v4/graphql"
    search = 'query($term:String!){search(queryString:$term,entityNames:["disease"],page:{index:0,size:3}){hits{id name entity}}}'
    association = 'query($id:String!){disease(efoId:$id){id name associatedTargets(page:{index:0,size:5}){rows{score target{id approvedSymbol approvedName}}}}}'
    try:
        with httpx.Client(timeout=20) as client:
            response = client.post(endpoint, json={"query": search, "variables": {"term": disease}})
            response.raise_for_status()
            hits = response.json().get("data", {}).get("search", {}).get("hits", [])
            exact = [h for h in hits if h.get("name", "").casefold().replace("'s", "").replace(" disease", "").strip() == disease.casefold().replace("'s", "").replace(" disease", "").strip()]
            selected = (exact or hits)[:1]
            if not selected:
                return {"status": "unavailable", "reason": "disease_not_resolved", "targets": []}
            response = client.post(endpoint, json={"query": association, "variables": {"id": selected[0]["id"]}})
            response.raise_for_status()
            detail = response.json().get("data", {}).get("disease") or {}
        result = {"status": "completed", "disease_id": detail.get("id"), "disease_name": detail.get("name"),
                  "source": endpoint, "targets": [{"ensembl_id": row["target"]["id"], "gene_symbol": row["target"]["approvedSymbol"],
                  "name": row["target"]["approvedName"], "association_score": row["score"],
                  "association_type": "Open Targets aggregated disease association; therapeutic role not established",
                  "computational_model": "unavailable"} for row in (detail.get("associatedTargets") or {}).get("rows", [])[:limit] if row.get("target")]}
        path.write_text(json.dumps({"retrieved_at": datetime.now(timezone.utc).isoformat(), "result": result}, indent=2))
        return result
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        return {"status": "unavailable", "reason": f"{type(exc).__name__}: {exc}", "targets": []}
