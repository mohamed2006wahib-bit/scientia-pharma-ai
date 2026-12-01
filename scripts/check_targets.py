import json
from scientia.retrieval import pubmed
from scientia.targets import CATALOG, _mentions, discover

if __name__ == "__main__":
    out = {}
    for disease in ("Alzheimer's disease", "Parkinson's disease", "type 2 diabetes"):
        papers = pubmed(f'"{disease}" AND (target OR receptor OR enzyme)', 20)
        matches = {seed["chembl_target_id"]: sum(bool(_mentions((p.get("title") or "") + " " + (p.get("abstract") or ""), seed["aliases"])) for p in papers) for seed in CATALOG}
        out[disease] = {"papers": len(papers), "target_mentions": matches, "verified_targets": [{"id": t["chembl_target_id"], "name": t["name"], "pmid_count": len(t["supporting_pmids"])} for t in discover(papers)]}
    print(json.dumps(out, indent=2))
