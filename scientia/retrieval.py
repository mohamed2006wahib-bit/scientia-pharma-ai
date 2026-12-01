"""Live public database retrieval. Caches contain unmodified API payloads and dates."""
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from xml.etree import ElementTree as ET
import httpx
from .config import CACHE, CONTACT_EMAIL


def cache_info(url, params=None, ttl_days=30):
    key = hashlib.sha256(json.dumps([url, params], sort_keys=True).encode()).hexdigest()
    path = CACHE / f"{key}.json"
    if not path.exists():
        return {"retrieved_at": None, "cache_age_days": None, "cache_stale": None}
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(saved["retrieved_at"])).total_seconds()/86400
        return {"retrieved_at": saved["retrieved_at"], "cache_age_days": round(age, 2), "cache_stale": age >= ttl_days}
    except (ValueError, KeyError, TypeError):
        return {"retrieved_at": None, "cache_age_days": None, "cache_stale": True}


def get(url, params=None, ttl_days=30):
    key = hashlib.sha256(json.dumps([url, params], sort_keys=True).encode()).hexdigest()
    path = CACHE / f"{key}.json"
    if path.exists():
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            age = datetime.now(timezone.utc) - datetime.fromisoformat(saved["retrieved_at"])
            if age.days < ttl_days or os.getenv("SCIENTIA_OFFLINE") == "1":
                return saved["payload"]
        except (ValueError, KeyError, TypeError) as exc:
            if os.getenv("SCIENTIA_OFFLINE") == "1":
                raise RuntimeError(f"Corrupted offline cache record for {url}: {exc}") from exc
    if os.getenv("SCIENTIA_OFFLINE") == "1":
        raise RuntimeError(f"No cached response for {url}")
    headers = {"User-Agent": f"SCIENTIA-MVP/0.1 ({CONTACT_EMAIL or 'research prototype'})"}
    last = None
    for attempt in range(4):
        try:
            with httpx.Client(timeout=30, follow_redirects=True, headers=headers) as client:
                response = client.get(url, params=params)
                response.raise_for_status()
            payload = response.text if "xml" in response.headers.get("content-type", "") else response.json()
            path.write_text(json.dumps({"url": str(response.url), "retrieved_at": datetime.now(timezone.utc).isoformat(), "payload": payload}), encoding="utf-8")
            return payload
        except (httpx.HTTPError, ValueError) as exc:
            last = exc
            time.sleep(min(2 ** attempt, 8))
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))["payload"]
        except (ValueError, KeyError, TypeError):
            pass
    raise RuntimeError(f"Retrieval failed for {url}: {last}")


def pubmed(query, limit=20):
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    search = get(base + "esearch.fcgi", {"db": "pubmed", "term": query, "retmode": "json", "retmax": limit})
    ids = search["esearchresult"]["idlist"]
    if not ids:
        return []
    fetch_params = {"db": "pubmed", "id": ",".join(ids), "rettype": "abstract", "retmode": "xml"}
    xml = get(base + "efetch.fcgi", fetch_params)
    provenance = cache_info(base + "efetch.fcgi", fetch_params)
    root = ET.fromstring(xml)
    papers = []
    for article in root.findall(".//PubmedArticle"):
        pmid = article.findtext(".//MedlineCitation/PMID")
        title_node = article.find(".//ArticleTitle")
        title = "".join(title_node.itertext()) if title_node is not None else ""
        abstract = " ".join("".join(n.itertext()) for n in article.findall(".//Abstract/AbstractText"))
        doi = next((n.text for n in article.findall(".//ArticleId") if n.get("IdType") == "doi"), None)
        authors = [" ".join(filter(None, [n.findtext("ForeName"), n.findtext("LastName")])) for n in article.findall(".//AuthorList/Author")]
        date = article.findtext(".//PubDate/Year") or article.findtext(".//PubDate/MedlineDate")
        pmcid = next((n.text for n in article.findall(".//ArticleId") if n.get("IdType") == "pmc"), None)
        publication_types = [n.text for n in article.findall(".//PublicationType") if n.text]
        papers.append({"pmid": pmid, "doi": doi, "pmcid": pmcid, "publication_types": publication_types,
                       "title": title, "abstract": abstract, "authors": authors, "date": date,
                       "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/", "evidence_level": "abstract",
                       "retrieval_provenance": {**provenance, "offline_mode": os.getenv("SCIENTIA_OFFLINE") == "1"}})
    return list({p["pmid"]: p for p in papers if p["pmid"]}.values())


def chembl_targets(query):
    data = get("https://www.ebi.ac.uk/chembl/api/data/target/search.json", {"q": query, "limit": 20})
    return data.get("targets", [])


def chembl_target(target_id):
    return get(f"https://www.ebi.ac.uk/chembl/api/data/target/{target_id}.json")


def chembl_activity_count(target_id):
    page = get("https://www.ebi.ac.uk/chembl/api/data/activity.json", {"target_chembl_id": target_id, "standard_type": "IC50", "limit": 1})
    return page.get("page_meta", {}).get("total_count", 0)


def chembl_activities(target_id, limit=None):
    rows = []
    seen_ids = set()
    seen_urls = set()
    url = "https://www.ebi.ac.uk/chembl/api/data/activity.json"
    params = {"target_chembl_id": target_id, "standard_type": "IC50", "limit": min(limit, 1000) if limit is not None else 1000}
    while url and (limit is None or len(rows) < limit):
        if url in seen_urls:
            raise RuntimeError(f"Repeated ChEMBL page URL: {url}")
        seen_urls.add(url)
        page = get(url, params)
        batch = page.get("activities", [])
        new = [r for r in batch if r.get("activity_id") not in seen_ids]
        if batch and not new:
            raise RuntimeError("Repeated ChEMBL page: no new activity IDs")
        rows.extend(new)
        seen_ids.update(r.get("activity_id") for r in new)
        next_url = page.get("page_meta", {}).get("next")
        url = "https://www.ebi.ac.uk" + next_url if next_url and next_url.startswith("/") else next_url
        params = None
    return rows[:limit] if limit is not None else rows


def chembl_molecules(limit=200):
    """A reproducible, source-identified exploratory library, independent of target assays."""
    page = get("https://www.ebi.ac.uk/chembl/api/data/molecule.json", {"limit": limit, "offset": 0})
    return [{"molecule_chembl_id": m.get("molecule_chembl_id"), "canonical_smiles": (m.get("molecule_structures") or {}).get("canonical_smiles"), "pref_name": m.get("pref_name")} for m in page.get("molecules", [])]


def chembl_assays(target_id, limit=None):
    rows = []
    url = "https://www.ebi.ac.uk/chembl/api/data/assay.json"
    params = {"target_chembl_id": target_id, "assay_type": "B", "limit": 1000}
    seen = set()
    while url and (limit is None or len(rows) < limit):
        if url in seen:
            raise RuntimeError(f"Repeated ChEMBL assay page URL: {url}")
        seen.add(url)
        page = get(url, params)
        rows.extend(page.get("assays", []))
        next_url = page.get("page_meta", {}).get("next")
        url = "https://www.ebi.ac.uk" + next_url if next_url and next_url.startswith("/") else next_url
        params = None
    ids = [r.get("assay_chembl_id") for r in rows]
    if len(ids) != len(set(ids)):
        raise RuntimeError("Duplicate ChEMBL assay IDs across pages")
    return rows[:limit] if limit is not None else rows
