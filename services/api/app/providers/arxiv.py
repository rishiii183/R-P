"""arXiv Atom/XML provider adapter."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from urllib.parse import quote

import httpx

from app.providers.base import ProviderError
from app.providers.http import SequentialRateLimiter, request_with_retry
from app.providers.models import ProviderName, RawPaperRecord, SearchQuery

ATOM_NS = "{http://www.w3.org/2005/Atom}"
ARXIV_NS = "{http://arxiv.org/schemas/atom}"
ARXIV_ID_RE = re.compile(r"(?:https?://arxiv\.org/abs/)?([^/?#]+?)(v\d+)?$", re.IGNORECASE)


def _clean_text(value: str | None) -> str | None:
    if not value:
        return None
    cleaned = " ".join(value.split())
    return cleaned or None


def _parse_iso_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None


def normalize_arxiv_identifier(raw_id: str) -> tuple[str, str | None]:
    """Return (base_arxiv_id, version_label) from an arXiv URL or ID."""
    match = ARXIV_ID_RE.search(raw_id.strip())
    if not match:
        return raw_id.strip(), None
    base_id = match.group(1)
    version = match.group(2)
    return base_id, version


class ArxivAdapter:
    """Adapter for the arXiv Atom/XML API."""

    provider_name: ProviderName = "arxiv"

    def __init__(
        self,
        *,
        client: httpx.AsyncClient | None = None,
        min_interval_seconds: float = 3.0,
        base_url: str = "https://export.arxiv.org/api/query",
    ) -> None:
        self._client = client
        self._base_url = base_url
        self._limiter = SequentialRateLimiter(min_interval_seconds)

    async def search(self, query: SearchQuery) -> list[RawPaperRecord]:
        encoded_q = quote(f'all:"{query.query_text}"')
        url = (
            f"{self._base_url}?search_query={encoded_q}"
            f"&sortBy=submittedDate&sortOrder=descending&max_results={query.max_results}"
        )
        xml_text = await self._fetch_xml(url)
        records = self.parse_atom_feed(xml_text)
        if query.date_from or query.date_to:
            filtered: list[RawPaperRecord] = []
            for rec in records:
                sub_date = rec.first_submitted_at.date() if rec.first_submitted_at else None
                if sub_date is None:
                    continue
                if query.date_from and sub_date < query.date_from:
                    continue
                if query.date_to and sub_date > query.date_to:
                    continue
                filtered.append(rec)
            return filtered
        return records

    async def get_by_identifier(self, identifier: str) -> RawPaperRecord | None:
        base_id, _ = normalize_arxiv_identifier(identifier)
        url = f"{self._base_url}?id_list={quote(base_id)}"
        xml_text = await self._fetch_xml(url)
        records = self.parse_atom_feed(xml_text)
        return records[0] if records else None

    async def _fetch_xml(self, url: str) -> str:
        if self._client is not None:
            response = await request_with_retry(
                provider=self.provider_name,
                limiter=self._limiter,
                send=lambda: self._client.get(url, timeout=15.0),  # type: ignore[union-attr]
            )
            return response.text

        async with httpx.AsyncClient() as client:
            response = await request_with_retry(
                provider=self.provider_name,
                limiter=self._limiter,
                send=lambda: client.get(url, timeout=15.0),
            )
            return response.text

    def parse_atom_feed(self, xml_text: str) -> list[RawPaperRecord]:
        """Parse arXiv Atom 1.0 XML into RawPaperRecord entries."""
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError as exc:
            raise ProviderError(
                provider=self.provider_name,
                message="Malformed XML returned by arXiv.",
                retryable=False,
            ) from exc

        now = datetime.now(UTC)
        results: list[RawPaperRecord] = []

        for entry in root.findall(f"{ATOM_NS}entry"):
            raw_id = _clean_text(entry.findtext(f"{ATOM_NS}id"))
            title = _clean_text(entry.findtext(f"{ATOM_NS}title"))
            if not raw_id or not title:
                continue

            base_id, version_label = normalize_arxiv_identifier(raw_id)
            abstract = _clean_text(entry.findtext(f"{ATOM_NS}summary"))
            published_dt = _parse_iso_datetime(entry.findtext(f"{ATOM_NS}published"))
            updated_dt = _parse_iso_datetime(entry.findtext(f"{ATOM_NS}updated"))
            doi = _clean_text(entry.findtext(f"{ARXIV_NS}doi"))

            authors: list[str] = []
            for author_el in entry.findall(f"{ATOM_NS}author"):
                name = _clean_text(author_el.findtext(f"{ATOM_NS}name"))
                if name:
                    authors.append(name)

            oa_pdf_url: str | None = None
            landing_url = f"https://arxiv.org/abs/{base_id}"
            for link_el in entry.findall(f"{ATOM_NS}link"):
                rel = link_el.attrib.get("rel")
                link_type = link_el.attrib.get("type")
                href = link_el.attrib.get("href")
                if rel == "alternate" and href:
                    landing_url = href
                elif link_type == "application/pdf" and href:
                    oa_pdf_url = href

            pub_year = published_dt.year if published_dt else None

            results.append(
                RawPaperRecord(
                    provider=self.provider_name,
                    provider_record_id=base_id,
                    title=title,
                    abstract=abstract,
                    authors=authors,
                    doi=doi,
                    arxiv_id=base_id,
                    publisher_publication_date=None,
                    publication_year=pub_year,
                    first_submitted_at=published_dt,
                    repository_updated_at=updated_dt,
                    version_label=version_label,
                    venue=None,
                    publication_type="preprint",
                    is_preprint=True,
                    open_access_status="open_access",
                    landing_page_url=landing_url,
                    oa_pdf_url=oa_pdf_url,
                    source_url=landing_url,
                    raw_payload={
                        "id": raw_id,
                        "published": entry.findtext(f"{ATOM_NS}published"),
                        "updated": entry.findtext(f"{ATOM_NS}updated"),
                    },
                    retrieved_at=now,
                )
            )

        return results
