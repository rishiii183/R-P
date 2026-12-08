"""Unit tests for scholarly provider adapters, normalization, deduplication, and retrieval."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import httpx
import jwt
import pytest
from fastapi.testclient import TestClient

from app.api.v1.papers import _paper_repo_dep
from app.core.config import Settings, get_settings
from app.db.paper_repo import InMemoryPaperRepository
from app.main import create_app
from app.providers.arxiv import ArxivAdapter, normalize_arxiv_identifier
from app.providers.base import ProviderError
from app.providers.models import RawPaperRecord, SearchQuery
from app.providers.normalizer import deduplicate_records, normalize_doi
from app.providers.openalex import OpenAlexAdapter
from app.providers.retrieval import ResearchRetrievalService
from app.providers.semantic_scholar import SemanticScholarAdapter

ARXIV_ATOM_FIXTURE = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/2501.01234v2</id>
    <updated>2025-03-10T12:00:00Z</updated>
    <published>2025-01-05T09:30:00Z</published>
    <title>Prompt Injection Defenses for Student Agents</title>
    <summary>We study input filtering for tool-using language models.</summary>
    <author><name>Alice Researcher</name></author>
    <author><name>Bob Builder</name></author>
    <arxiv:doi>10.1234/pi.2025.001</arxiv:doi>
    <link href="https://arxiv.org/abs/2501.01234v2" rel="alternate" type="text/html"/>
    <link href="https://arxiv.org/pdf/2501.01234v2" rel="related" type="application/pdf"/>
  </entry>
</feed>
"""

S2_SEARCH_FIXTURE = {
    "data": [
        {
            "paperId": "s2-paper-1",
            "title": "Prompt Injection Defenses for Student Agents",
            "abstract": "Extended abstract from Semantic Scholar.",
            "year": 2025,
            "publicationDate": "2025-04-01",
            "authors": [{"name": "Alice Researcher"}, {"name": "Bob Builder"}],
            "externalIds": {"DOI": "https://doi.org/10.1234/pi.2025.001.", "ArXiv": "2501.01234"},
            "openAccessPdf": {"url": "https://example.org/pi.pdf"},
            "url": "https://www.semanticscholar.org/paper/s2-paper-1",
            "venue": "Workshop on LLM Security",
            "publicationTypes": ["Conference"],
        },
        {
            "paperId": "s2-minimal-2",
            "title": "Minimal Record Without Optional Fields",
        },
    ]
}

OPENALEX_WORKS_FIXTURE = {
    "results": [
        {
            "id": "https://openalex.org/W999999",
            "doi": "https://doi.org/10.1234/pi.2025.001",
            "title": "Prompt Injection Defenses for Student Agents",
            "publication_date": "2025-04-01",
            "publication_year": 2025,
            "authorships": [{"author": {"display_name": "Alice Researcher"}}],
            "primary_location": {
                "landing_page_url": "https://example.org/landing",
                "source": {"display_name": "Workshop on LLM Security"},
            },
            "open_access": {
                "is_oa": True,
                "oa_status": "gold",
                "oa_url": "https://example.org/oa.pdf",
            },
            "type": "article",
            "language": "en",
            "abstract_inverted_index": {
                "Input": [0],
                "filtering": [1],
                "reduces": [2],
                "injection.": [3],
            },
        }
    ]
}


def test_doi_and_arxiv_normalization() -> None:
    assert normalize_doi("https://doi.org/10.1234/PI.2025.001.") == "10.1234/pi.2025.001"
    assert normalize_doi("doi:10.5555/ABC;") == "10.5555/abc"
    assert normalize_arxiv_identifier("http://arxiv.org/abs/2501.01234v2") == ("2501.01234", "v2")


def test_arxiv_parser_preserves_repository_dates() -> None:
    adapter = ArxivAdapter(min_interval_seconds=0.0)
    records = adapter.parse_atom_feed(ARXIV_ATOM_FIXTURE)
    assert len(records) == 1
    rec = records[0]
    assert rec.arxiv_id == "2501.01234"
    assert rec.version_label == "v2"
    assert rec.is_preprint is True
    assert rec.publisher_publication_date is None
    assert rec.first_submitted_at == datetime(2025, 1, 5, 9, 30, tzinfo=UTC)
    assert rec.repository_updated_at == datetime(2025, 3, 10, 12, 0, tzinfo=UTC)


def test_arxiv_malformed_xml_raises_provider_error() -> None:
    adapter = ArxivAdapter(min_interval_seconds=0.0)
    with pytest.raises(ProviderError) as exc_info:
        adapter.parse_atom_feed("<feed><broken>")
    assert exc_info.value.retryable is False


def test_semantic_scholar_and_openalex_parsers() -> None:
    s2 = SemanticScholarAdapter(min_interval_seconds=0.0)
    s2_records = [s2.parse_paper_object(item) for item in S2_SEARCH_FIXTURE["data"]]  # type: ignore[index]
    assert len(s2_records) == 2
    assert s2_records[1].abstract is None
    assert s2_records[1].open_access_status == "unknown"

    oa = OpenAlexAdapter(min_interval_seconds=0.0)
    oa_records = [oa.parse_work_object(item) for item in OPENALEX_WORKS_FIXTURE["results"]]
    assert oa_records[0].abstract == "Input filtering reduces injection."
    assert oa_records[0].open_access_status == "open_access"


def test_deduplication_merges_by_doi_and_keeps_provenance() -> None:
    arxiv_recs = ArxivAdapter(min_interval_seconds=0.0).parse_atom_feed(ARXIV_ATOM_FIXTURE)
    s2 = SemanticScholarAdapter(min_interval_seconds=0.0)
    s2_recs = [s2.parse_paper_object(S2_SEARCH_FIXTURE["data"][0])]  # type: ignore[index]
    oa = OpenAlexAdapter(min_interval_seconds=0.0)
    oa_recs = [oa.parse_work_object(OPENALEX_WORKS_FIXTURE["results"][0])]

    canonical = deduplicate_records([*arxiv_recs, *s2_recs, *oa_recs])
    assert len(canonical) == 1
    paper = canonical[0]
    assert paper.doi == "10.1234/pi.2025.001"
    assert paper.arxiv_id == "2501.01234"
    assert paper.semantic_scholar_id == "s2-paper-1"
    assert paper.openalex_id == "W999999"
    assert paper.publisher_publication_date == date(2025, 4, 1)
    assert paper.first_submitted_at == datetime(2025, 1, 5, 9, 30, tzinfo=UTC)
    assert len(paper.metadata_sources) == 3
    assert paper.metadata_confidence == "high"


def test_deduplication_does_not_merge_on_title_alone() -> None:
    now = datetime.now(UTC)
    rec1 = RawPaperRecord(
        provider="semantic_scholar",
        provider_record_id="p1",
        title="Graph Security",
        authors=["Alice Smith"],
        publication_year=2024,
        retrieved_at=now,
    )
    rec2 = RawPaperRecord(
        provider="openalex",
        provider_record_id="W2",
        title="Graph Security",
        authors=["Bob Jones"],
        publication_year=2025,
        retrieved_at=now,
    )
    canonical = deduplicate_records([rec1, rec2])
    assert len(canonical) == 2


async def test_retrieval_handles_partial_provider_outage_and_caches() -> None:
    call_count = 0

    def arxiv_handler(_request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(200, text=ARXIV_ATOM_FIXTURE)

    def failing_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"error": "forbidden"})

    arxiv_client = httpx.AsyncClient(transport=httpx.MockTransport(arxiv_handler))
    s2_client = httpx.AsyncClient(transport=httpx.MockTransport(failing_handler))

    service = ResearchRetrievalService(
        providers=[
            ArxivAdapter(client=arxiv_client, min_interval_seconds=0.0),
            SemanticScholarAdapter(client=s2_client, min_interval_seconds=0.0),
        ]
    )

    query = SearchQuery(query_text="prompt injection", max_results=5)
    result1 = await service.search(query)
    assert result1.sources_used == ["arxiv"]
    assert result1.sources_unavailable == ["semantic_scholar"]
    assert len(result1.papers) == 1

    # Second call hits cache for arXiv
    await service.search(query)
    assert call_count == 1

    await arxiv_client.aclose()
    await s2_client.aclose()


async def test_retry_on_429_succeeds() -> None:
    attempts = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        return httpx.Response(200, json=OPENALEX_WORKS_FIXTURE)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    adapter = OpenAlexAdapter(client=client, min_interval_seconds=0.0)
    results = await adapter.search(SearchQuery(query_text="prompt injection"))
    assert attempts == 2
    assert len(results) == 1
    await client.aclose()


def test_papers_endpoints_return_canonical_and_access() -> None:
    app = create_app()
    repo = InMemoryPaperRepository()
    secret = "test-jwt-secret-at-least-32-bytes-long"
    supa_url = "https://example.supabase.co"
    app.dependency_overrides[get_settings] = lambda: Settings(
        supabase_url=supa_url,
        supabase_jwt_secret=secret,
        supabase_jwt_audience="authenticated",
    )
    app.dependency_overrides[_paper_repo_dep] = lambda: repo

    canonical = deduplicate_records(
        ArxivAdapter(min_interval_seconds=0.0).parse_atom_feed(ARXIV_ATOM_FIXTURE)
    )[0]
    repo._papers[canonical.canonical_id] = canonical

    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "aud": "authenticated",
            "iss": f"{supa_url}/auth/v1",
            "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
        },
        secret,
        algorithm="HS256",
    )
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {token}"}

    res = client.get(f"/v1/papers/{canonical.canonical_id}", headers=headers)
    assert res.status_code == 200
    assert res.json()["arxiv_id"] == "2501.01234"

    access_res = client.get(f"/v1/papers/{canonical.canonical_id}/access", headers=headers)
    assert access_res.status_code == 200
    assert access_res.json()["open_access_status"] == "open_access"
    assert access_res.json()["oa_pdf_url"] == "https://arxiv.org/pdf/2501.01234v2"
