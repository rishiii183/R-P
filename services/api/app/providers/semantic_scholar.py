"""Semantic Scholar Academic Graph API adapter."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any
from urllib.parse import quote

import httpx

from app.providers.base import ProviderError
from app.providers.http import SequentialRateLimiter, request_with_retry
from app.providers.models import ProviderName, RawPaperRecord, SearchQuery

S2_FIELDS = (
    "paperId,title,abstract,year,publicationDate,authors,externalIds,"
    "openAccessPdf,url,venue,publicationTypes"
)


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


class SemanticScholarAdapter:
    """Adapter for the Semantic Scholar Academic Graph API."""

    provider_name: ProviderName = "semantic_scholar"

    def __init__(
        self,
        *,
        api_key: str = "",
        client: httpx.AsyncClient | None = None,
        min_interval_seconds: float = 1.0,
        base_url: str = "https://api.semanticscholar.org/graph/v1",
    ) -> None:
        self._api_key = api_key
        self._client = client
        self._base_url = base_url.rstrip("/")
        self._limiter = SequentialRateLimiter(min_interval_seconds)

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self._api_key:
            headers["x-api-key"] = self._api_key
        return headers

    async def search(self, query: SearchQuery) -> list[RawPaperRecord]:
        params: list[str] = [
            f"query={quote(query.query_text)}",
            f"limit={min(query.max_results, 100)}",
            f"fields={S2_FIELDS}",
        ]
        if query.date_from or query.date_to:
            start = query.date_from.isoformat() if query.date_from else ""
            end = query.date_to.isoformat() if query.date_to else ""
            params.append(f"publicationDateOrYear={start}:{end}")

        url = f"{self._base_url}/paper/search?{'&'.join(params)}"
        payload = await self._fetch_json(url)
        items = payload.get("data")
        if not isinstance(items, list):
            return []
        return [self.parse_paper_object(item) for item in items if isinstance(item, dict)]

    async def get_by_identifier(self, identifier: str) -> RawPaperRecord | None:
        url = f"{self._base_url}/paper/{quote(identifier)}?fields={S2_FIELDS}"
        try:
            payload = await self._fetch_json(url)
        except ProviderError as exc:
            if exc.status_code == 404:
                return None
            raise
        if not payload.get("paperId"):
            return None
        return self.parse_paper_object(payload)

    async def _fetch_json(self, url: str) -> dict[str, Any]:
        headers = self._headers()
        if self._client is not None:
            response = await request_with_retry(
                provider=self.provider_name,
                limiter=self._limiter,
                send=lambda: self._client.get(url, headers=headers, timeout=15.0),  # type: ignore[union-attr]
            )
            data = response.json()
        else:
            async with httpx.AsyncClient() as client:
                response = await request_with_retry(
                    provider=self.provider_name,
                    limiter=self._limiter,
                    send=lambda: client.get(url, headers=headers, timeout=15.0),
                )
                data = response.json()

        if not isinstance(data, dict):
            raise ProviderError(
                provider=self.provider_name,
                message="Unexpected JSON payload from Semantic Scholar.",
                retryable=False,
            )
        return data

    def parse_paper_object(self, item: dict[str, Any]) -> RawPaperRecord:
        """Convert a Semantic Scholar paper object into RawPaperRecord."""
        now = datetime.now(UTC)
        paper_id = str(item.get("paperId") or "")
        title = str(item.get("title") or "").strip()
        ext_ids = item.get("externalIds") if isinstance(item.get("externalIds"), dict) else {}
        doi = ext_ids.get("DOI") if isinstance(ext_ids, dict) else None
        arxiv_id = ext_ids.get("ArXiv") if isinstance(ext_ids, dict) else None

        authors_raw = item.get("authors")
        authors = (
            [
                str(a.get("name")).strip()
                for a in authors_raw
                if isinstance(a, dict) and a.get("name")
            ]
            if isinstance(authors_raw, list)
            else []
        )

        oa_pdf = item.get("openAccessPdf")
        oa_pdf_url = oa_pdf.get("url") if isinstance(oa_pdf, dict) else None

        pub_date = _parse_date(item.get("publicationDate"))
        pub_year = item.get("year") if isinstance(item.get("year"), int) else None
        if pub_year is None and pub_date is not None:
            pub_year = pub_date.year

        pub_types = item.get("publicationTypes")
        pub_type = (
            str(pub_types[0]) if isinstance(pub_types, list) and pub_types else None
        )

        is_preprint: bool | None = None
        if pub_type and pub_type.lower() == "review":
            is_preprint = False

        return RawPaperRecord(
            provider=self.provider_name,
            provider_record_id=paper_id,
            title=title,
            abstract=item.get("abstract"),
            authors=authors,
            doi=str(doi) if doi else None,
            arxiv_id=str(arxiv_id) if arxiv_id else None,
            semantic_scholar_id=paper_id or None,
            publisher_publication_date=pub_date,
            publication_year=pub_year,
            venue=item.get("venue") or None,
            publication_type=pub_type,
            is_preprint=is_preprint,
            open_access_status="open_access" if oa_pdf_url else "unknown",
            landing_page_url=item.get("url"),
            oa_pdf_url=oa_pdf_url,
            source_url=item.get("url"),
            raw_payload=item,
            retrieved_at=now,
        )
