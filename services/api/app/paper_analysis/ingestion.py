"""SSRF-safe scholarly PDF fetching, magic-byte validation, and page/section chunking."""

from __future__ import annotations

import hashlib
import io
import ipaddress
import re
import socket
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import urlparse

import httpx
from pypdf import PdfReader

from app.paper_analysis.schemas import EvidenceMode, PaperTextChunk
from app.providers.models import CanonicalPaper

MAX_PDF_BYTES = 15 * 1024 * 1024  # 15 MB
MAX_PDF_PAGES = 60

ALLOWED_SCHOLARLY_HOSTS = frozenset(
    {
        "arxiv.org",
        "export.arxiv.org",
        "aclanthology.org",
        "openreview.net",
        "proceedings.mlr.press",
        "pmc.ncbi.nlm.nih.gov",
        "europepmc.org",
        "dl.acm.org",
        "ieeexplore.ieee.org",
    }
)

SECTION_HEADING_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s+)?"
    r"(abstract|introduction|related work|background|method|methodology|"
    r"approach|architecture|experiments|evaluation|results|discussion|"
    r"limitations|conclusion|future work)\b",
    re.IGNORECASE,
)


class IngestionError(Exception):
    """Raised when URL validation or PDF parsing fails safely."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class IngestedPaperContent:
    """Result of paper text ingestion with provenance and content hash."""

    evidence_mode: EvidenceMode
    limitation_notice: str
    content_hash: str
    chunks: list[PaperTextChunk]


def _is_forbidden_ip(ip_str: str) -> bool:
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_safe_scholarly_url(url: str, *, resolve_dns: bool = True) -> str:
    """Validate that a URL is HTTPS, non-internal (SSRF-safe), and on an allow-listed host."""
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() != "https":
        raise IngestionError("SSRF_BLOCKED", "Only HTTPS URLs are permitted for full-text fetch.")

    host = (parsed.hostname or "").lower().rstrip(".")
    if not host or host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
        raise IngestionError("SSRF_BLOCKED", "Local or internal hosts are blocked.")

    # Reject raw IP literals
    try:
        ipaddress.ip_address(host)
        raise IngestionError("SSRF_BLOCKED", "Direct IP addresses are not permitted.")
    except ValueError:
        pass

    if host not in ALLOWED_SCHOLARLY_HOSTS:
        raise IngestionError(
            "HOST_NOT_ALLOWLISTED",
            f"Host '{host}' is not in the allow-listed scholarly repositories.",
        )

    if resolve_dns:
        try:
            addr_info = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise IngestionError("DNS_RESOLUTION_FAILED", "Could not resolve host.") from exc

        for entry in addr_info:
            sockaddr = entry[4]
            if sockaddr and _is_forbidden_ip(str(sockaddr[0])):
                raise IngestionError(
                    "SSRF_BLOCKED",
                    "Resolved IP address falls within a restricted range.",
                )

    return url


def extract_pdf_chunks(
    pdf_bytes: bytes,
    *,
    source_url: str | None = None,
    retrieved_at: datetime | None = None,
) -> list[PaperTextChunk]:
    """Validate magic bytes/limits and extract page- and section-aware chunks from a PDF."""
    if len(pdf_bytes) > MAX_PDF_BYTES:
        raise IngestionError("PDF_TOO_LARGE", "PDF exceeds the 15 MB processing limit.")

    if not pdf_bytes.startswith(b"%PDF-"):
        raise IngestionError("INVALID_FILE_TYPE", "File content is not a valid PDF document.")

    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
    except Exception as exc:
        raise IngestionError("PDF_PARSE_FAILED", "Could not parse PDF structure.") from exc

    if len(reader.pages) > MAX_PDF_PAGES:
        raise IngestionError("PDF_TOO_MANY_PAGES", "PDF exceeds the 60-page limit.")

    ts = retrieved_at or datetime.now(UTC)
    chunks: list[PaperTextChunk] = []
    current_section = "Body"

    for page_num, page in enumerate(reader.pages, start=1):
        try:
            raw_text = page.extract_text() or ""
        except Exception:
            continue

        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        if not lines:
            continue

        for line in lines[:8]:
            match = SECTION_HEADING_RE.match(line)
            if match:
                current_section = match.group(1).title()
                break

        cleaned = " ".join(lines)
        if cleaned:
            chunks.append(
                PaperTextChunk(
                    chunk_id=f"p{page_num}-c1",
                    section=current_section,
                    page=page_num,
                    text=cleaned[:6000],
                    source_url=source_url,
                    retrieved_at=ts,
                )
            )

    if not chunks:
        raise IngestionError("PDF_NO_TEXT", "No extractable text found in PDF.")

    return chunks


def _compute_hash(chunks: list[PaperTextChunk]) -> str:
    digest = hashlib.sha256()
    for ch in chunks:
        digest.update(ch.section.encode("utf-8"))
        digest.update(ch.text.encode("utf-8"))
    return digest.hexdigest()


async def ingest_paper_content(
    paper: CanonicalPaper,
    *,
    allow_full_text: bool = True,
    client: httpx.AsyncClient | None = None,
    resolve_dns: bool = True,
) -> IngestedPaperContent:
    """Ingest permitted OA PDF text when safe, falling back cleanly to abstract/metadata."""
    now = datetime.now(UTC)

    if allow_full_text and paper.open_access_status == "open_access" and paper.oa_pdf_url:
        try:
            safe_url = validate_safe_scholarly_url(paper.oa_pdf_url, resolve_dns=resolve_dns)
            if client is not None:
                resp = await client.get(safe_url, follow_redirects=False, timeout=15.0)
            else:
                async with httpx.AsyncClient() as owned:
                    resp = await owned.get(safe_url, follow_redirects=False, timeout=15.0)

            if resp.status_code == 200:
                chunks = extract_pdf_chunks(
                    resp.content,
                    source_url=safe_url,
                    retrieved_at=now,
                )
                return IngestedPaperContent(
                    evidence_mode="full_text",
                    limitation_notice=(
                        "Analysis derived from accessible open-access PDF text. "
                        "Verify equations and tables in the original source."
                    ),
                    content_hash=_compute_hash(chunks),
                    chunks=chunks,
                )
        except (IngestionError, httpx.HTTPError):
            pass

    # Abstract & metadata fallback
    abstract_text = (paper.abstract or "").strip()
    if abstract_text:
        chunks = [
            PaperTextChunk(
                chunk_id="abstract-1",
                section="Abstract",
                page=None,
                text=abstract_text,
                source_url=paper.landing_page_url,
                retrieved_at=now,
            )
        ]
        notice = (
            "Full text was not processed (unavailable, unpermitted, or outside allow-listed "
            "repositories). Analysis is limited to the provider-sourced abstract and metadata."
        )
    else:
        chunks = [
            PaperTextChunk(
                chunk_id="metadata-1",
                section="Metadata",
                page=None,
                text=paper.title,
                source_url=paper.landing_page_url,
                retrieved_at=now,
            )
        ]
        notice = (
            "Neither full text nor abstract was available. Only title and metadata were inspected."
        )

    return IngestedPaperContent(
        evidence_mode="abstract_only",
        limitation_notice=notice,
        content_hash=_compute_hash(chunks),
        chunks=chunks,
    )
