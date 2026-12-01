"""Conservative, extractive verification of abstract-level scientific evidence."""
import re
from datetime import datetime, timezone

NEGATION = re.compile(r"\b(no|not|neither|failed|without|lack|inconsistent|did not)\b", re.I)
INSTRUCTION = re.compile(r"\b(ignore (?:all |previous |prior )?instructions|system prompt|developer message|assistant role|reveal (?:secret|key)|tool call)\b", re.I)


def decompose_query(disease):
    topic = disease.strip()
    return [{"purpose": "disease_target", "query": f'"{topic}" AND (target OR receptor OR enzyme)'},
            {"purpose": "contradiction", "query": f'"{topic}" AND (negative results OR failed OR no association)'}]


def classify(paper):
    types = " ".join(paper.get("publication_types") or []).lower()
    title = (paper.get("title") or "").lower()
    if "review" in types or "review" in title:
        return "review"
    if "clinical trial" in types or "randomized controlled trial" in types:
        return "clinical_study"
    if any(word in title for word in ("simulation", "in silico", "computational", "docking")):
        return "computational_study"
    return "experimental_or_unclassified"


def validate_papers(papers):
    valid, rejected, seen = [], [], set()
    for p in papers:
        pmid = str(p.get("pmid") or "")
        doi = (p.get("doi") or "").strip().lower()
        if not pmid.isdigit() or not p.get("title") or not p.get("abstract"):
            rejected.append({"pmid": pmid or None, "reason": "missing_or_invalid_publication_metadata"})
            continue
        key = doi or pmid
        if key in seen or pmid in seen:
            rejected.append({"pmid": pmid, "reason": "duplicate_publication"})
            continue
        seen.update((key, pmid))
        valid.append({**p, "study_class": classify(p), "evidence_access": "full_text_link_available" if p.get("pmcid") else "abstract_only",
                      "metadata_validation": "passed", "retrieved_evidence_scope": "abstract"})
    return {"papers": valid, "rejected": rejected, "coverage": {"validated_count": len(valid),
            "abstract_only_count": sum(not p.get("pmcid") for p in valid),
            "full_text_link_count": sum(bool(p.get("pmcid")) for p in valid),
            "stale_cache_count": sum(bool((p.get("retrieval_provenance") or {}).get("cache_stale")) for p in valid),
            "study_class_counts": {kind: sum(p["study_class"] == kind for p in valid) for kind in sorted({p["study_class"] for p in valid})}}}


def verify_quote(papers, pmid, quote):
    """Accept only an exact normalized excerpt from the cited abstract."""
    paper = next((p for p in papers if str(p.get("pmid")) == str(pmid)), None)
    if paper is None:
        return {"status": "invalid_citation", "pmid": pmid}
    normalized = lambda text: " ".join(str(text).split()).casefold()
    if not quote or len(quote) < 12 or normalized(quote) not in normalized(paper.get("abstract") or ""):
        return {"status": "unsupported_by_cited_abstract", "pmid": pmid}
    if INSTRUCTION.search(quote):
        return {"status": "rejected_document_instruction", "pmid": pmid}
    return {"status": "extractively_supported", "pmid": pmid, "source_type": "PubMed abstract", "url": paper.get("url")}


def assess_target_evidence(target, papers):
    aliases = target.get("matched_aliases") or [target.get("gene_symbol") or ""]
    supporting = [p for p in papers if p.get("pmid") in target.get("supporting_pmids", [])]
    negative = []
    for paper in supporting:
        sentences = re.split(r"(?<=[.!?])\s+", paper.get("abstract") or "")
        if any(NEGATION.search(sentence) and any(re.search(r"(?<![A-Za-z0-9])" + re.escape(alias) + r"(?![A-Za-z0-9])", sentence, re.I) for alias in aliases if alias) for sentence in sentences):
            negative.append(paper["pmid"])
    return {"target_id": target.get("chembl_target_id"), "supporting_pmids": [p["pmid"] for p in supporting],
            "potentially_contradictory_pmids": negative,
            "status": "requires_manual_contradiction_review" if negative else "abstract_mentions_only",
            "limitation": "Negation keyword is a review cue, not sentence-level contradiction proof"}
