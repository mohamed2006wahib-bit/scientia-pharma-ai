"""Mocked network replies are used only in these retrieval unit tests."""
from scientia import retrieval
from scientia import analysis
import httpx


def test_pubmed_parsing_and_dedup(monkeypatch):
    xml = """<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>123</PMID><Article><ArticleTitle>A target study</ArticleTitle><Abstract><AbstractText>Target activity described.</AbstractText></Abstract><AuthorList><Author><ForeName>A</ForeName><LastName>Smith</LastName></Author></AuthorList><Journal><JournalIssue><PubDate><Year>2024</Year></PubDate></JournalIssue></Journal></Article></MedlineCitation><PubmedData><ArticleIdList><ArticleId IdType="doi">10.1/example</ArticleId></ArticleIdList></PubmedData></PubmedArticle></PubmedArticleSet>"""
    def fake_get(url, params=None, ttl_days=30):
        return {"esearchresult": {"idlist": ["123"]}} if "esearch" in url else xml
    monkeypatch.setattr(retrieval, "get", fake_get)
    papers = retrieval.pubmed("test")
    assert papers[0]["pmid"] == "123"
    assert papers[0]["doi"] == "10.1/example"
    assert papers[0]["evidence_level"] == "abstract"


def test_activity_pagination(monkeypatch):
    calls = []
    def fake_get(url, params=None, ttl_days=30):
        calls.append(url)
        return {"activities": [{"activity_id": len(calls)}], "page_meta": {"next": "/chembl/api/data/activity.json?offset=1" if len(calls) == 1 else None}}
    monkeypatch.setattr(retrieval, "get", fake_get)
    assert len(retrieval.chembl_activities("CHEMBL220", 2)) == 2


def test_activity_pagination_rejects_replayed_page(monkeypatch):
    def fake_get(url, params=None, ttl_days=30):
        return {"activities": [{"activity_id": 1}], "page_meta": {"next": "/chembl/api/data/activity.json?offset=1"}}
    monkeypatch.setattr(retrieval, "get", fake_get)
    try:
        retrieval.chembl_activities("CHEMBL220", 2)
        assert False
    except RuntimeError as exc:
        assert "Repeated ChEMBL page" in str(exc)


def test_get_preserves_next_page_query(monkeypatch, tmp_path):
    seen = []
    original_client = httpx.Client
    def handler(request):
        seen.append(str(request.url))
        return httpx.Response(200, json={"activities": []})
    monkeypatch.setattr(retrieval, "CACHE", tmp_path)
    monkeypatch.setattr(retrieval.httpx, "Client", lambda **kwargs: original_client(transport=httpx.MockTransport(handler)))
    url = "https://www.ebi.ac.uk/chembl/api/data/activity.json?limit=1000&offset=1000"
    retrieval.get(url)
    assert "offset=1000" in seen[0]


def test_llm_rejects_unknown_citation(monkeypatch):
    monkeypatch.setenv("SCIENTIA_OLLAMA_MODEL", "test-model")
    monkeypatch.setattr(analysis.OllamaProvider, "complete_json", lambda self, system, user: {"claims": [{"pmid": "999", "quote": "The target was studied.", "interpretation": "Unsupported"}, {"pmid": "123", "quote": "The target was studied.", "interpretation": "Linked claim"}]})
    papers = [{"pmid": "123", "title": "A target study", "abstract": "The target was studied."}]
    result = analysis.analyze(papers, "disease", {"name": "target"})
    assert result["status"] == "generated_quote_verified"
    assert [c["pmid"] for c in result["claims"]] == ["123"]


def test_llm_schema_failure_has_bounded_fallback(monkeypatch):
    monkeypatch.setenv("SCIENTIA_OLLAMA_MODEL", "test-model")
    calls = []
    def invalid(self, system, user):
        calls.append(1)
        return {"claims": [{"pmid": "123"}]}
    monkeypatch.setattr(analysis.OllamaProvider, "complete_json", invalid)
    result = analysis.analyze([{"pmid": "123", "title": "Target study", "abstract": "The target was studied."}], "disease", {"name": "target"})
    assert result["status"] == "unavailable"
    assert len(calls) == 2


def test_abstract_chunk_metadata():
    chunks = analysis.chunk_papers([{"pmid": "123", "title": "Study", "abstract": "First sentence. Second sentence.", "doi": "10.1/test", "url": "https://pubmed.ncbi.nlm.nih.gov/123/"}], max_chars=20)
    assert len(chunks) == 2
    assert all(c["pmid"] == "123" and c["evidence_level"] == "abstract" for c in chunks)
