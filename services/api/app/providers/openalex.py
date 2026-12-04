"""OpenAlex Works API adapter."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any
from urllib.parse import quote

import httpx

from app.providers.base import ProviderError
from app.providers.http import SequentialRateLimiter, request_with_retry
from app.providers.models import OpenAccessStatus, ProviderName, RawPaperRecord, SearchQuery

OPENALEX_SELECT = (
    "id,doi,title,publication_date,publication_year,authorships,"
    "primary_location,open_access,ids,type,abstract_inverted_index,language"
)


def _reconstruct_abstract(inverted_index: Any) -> str | None:
    if not isinstance(inverted_index, dict) or not inverted_index:
        return None
    positions: dict[int, str] = {}
    for word, idxs in inverted_index.items():
        if not isinstance(idxs, list):
            continue
        for pos in idxs:
            if isinstance(pos, int):
                positions[pos] = str(word)
    if not positions:
        return None
    return " ".join(positions[i] for i in sorted(positions))


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


def _map_oa_status(oa_dict: Any) -> OpenAccessStatus:
    if not isinstance(oa_dict, dict):
        return "unknown"
    status = str(oa_dict.get("oa_status") or "").lower()
    if status in ("gold", "green", "diamond"):
        return "open_access"
    if status in ("hybrid", "bronze", "closed"):
        return status  # type: ignore[return-value]
    if oa_dict.get("is_oa") is True:
        return "open_access"
    if oa_dict.get("is_oa") is False:
        return "closed"
    return "unknown"


class OpenAlexAdapter:
    """Adapter for the OpenAlex Works API."""

    provider_name: ProviderName = "openalex"

    def __init__(
        self,
        *,
        api_key: str = "",
        client: httpx.AsyncClient | None = None,
        min_interval_seconds: float = 0.2,
        base_url: str = "https://api.openalex.org",
    ) -> None:
        self._api_key = api_key
        self._client = client
        self._base_url = base_url.rstrip("/")
        self._limiter = SequentialRateLimiter(min_interval_seconds)

    async def search(self, query: SearchQuery) -> list[RawPaperRecord]:
        filters: list[str] = []
        if query.date_from:
            filters.append(f"from_publication_date:{query.date_from.isoformat()}")
        if query.date_to:
            filters.append(f"to_publication_date:{query.date_to.isoformat()}")

        params: list[str] = [
            f"search={quote(query.query_text)}",
            f"per-page={min(query.max_results, 100)}",
            f"select={OPENALEX_SELECT}",
        ]
        if filters:
            params.append(f"filter={','.join(filters)}")
        if self._api_key:
            params.append(f"api_key={quote(self._api_key)}")

        url = f"{self._base_url}/works?{'&'.join(params)}"
        payload = await self._fetch_json(url)
        results = payload.get("results")
        if not isinstance(results, list):
            return []
        return [self.parse_work_object(item) for item in results if isinstance(item, dict)]

    async def get_by_identifier(self, identifier: str) -> RawPaperRecord | None:
        url = f"{self._base_url}/works/{quote(identifier)}?select={OPENALEX_SELECT}"
        if self._api_key:
            url += f"&api_key={quote(self._api_key)}"
        try:
            payload = await self._fetch_json(url)
        except ProviderError as exc:
            if exc.status_code == 404:
                return None
            raise
        if not payload.get("id"):
            return None
        return self.parse_work_object(payload)

    async def _fetch_json(self, url: str) -> dict[str, Any]:
        if self._client is not None:
            response = await request_with_retry(
                provider=self.provider_name,
                limiter=self._limiter,
                send=lambda: self._client.get(url, timeout=15.0),  # type: ignore[union-attr]
            )
            data = response.json()
        else:
            async with httpx.AsyncClient() as client:
                response = await request_with_retry(
                    provider=self.provider_name,
                    limiter=self._limiter,
                    send=lambda: client.get(url, timeout=15.0),
                )
                data = response.json()

        if not isinstance(data, dict):
            raise ProviderError(
                provider=self.provider_name,
                message="Unexpected JSON payload from OpenAlex.",
                retryable=False,
            )
        return data

    def parse_work_object(self, item: dict[str, Any]) -> RawPaperRecord:
        """Convert an OpenAlex work object into RawPaperRecord."""
        now = datetime.now(UTC)
        openalex_id = str(item.get("id") or "")
        short_id = openalex_id.rsplit("/", 1)[-1] if openalex_id else ""

        authors: list[str] = []
        authorships = item.get("authorships")
        if isinstance(authorships, list):
            for entry in authorships:
                if not isinstance(entry, dict):
                    continue
                author = entry.get("author")
                if isinstance(author, dict) and author.get("display_name"):
                    authors.append(str(author["display_name"]).strip())

        primary_loc = item.get("primary_location")
        landing_url: str | None = None
        venue: str | None = None
        if isinstance(primary_loc, dict):
            landing_url = primary_loc.get("landing_page_url")
            source = primary_loc.get("source")
            if isinstance(source, dict) and source.get("display_name"):
                venue = str(source["display_name"])

        oa_dict = item.get("open_access")
        oa_status = _map_oa_status(oa_dict)
        oa_pdf_url = oa_dict.get("oa_url") if isinstance(oa_dict, dict) else None

        pub_date = _parse_date(item.get("publication_date"))
        pub_year = (
            item.get("publication_year")
            if isinstance(item.get("publication_year"), int)
            else None
        )
        work_type = item.get("type")
        is_preprint: bool | None = True if work_type == "preprint" else None

        return RawPaperRecord(
            provider=self.provider_name,
            provider_record_id=short_id or openalex_id,
            title=str(item.get("title") or "").strip(),
            abstract=_reconstruct_abstract(item.get("abstract_inverted_index")),
            authors=authors,
            doi=item.get("doi"),
            openalex_id=short_id or None,
            publisher_publication_date=pub_date,
            publication_year=pub_year,
            venue=venue,
            publication_type=str(work_type) if work_type else None,
            is_preprint=is_preprint,
            language_code=item.get("language"),
            open_access_status=oa_status,
            landing_page_url=landing_url or openalex_id or None,
            oa_pdf_url=oa_pdf_url,
            source_url=openalex_id or landing_url,
            raw_payload=item,
            retrieved_at=now,
        )
