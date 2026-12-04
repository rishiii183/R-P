"""Protocol and shared error types for scholarly metadata providers."""

from __future__ import annotations

from typing import Protocol

from app.providers.models import ProviderName, RawPaperRecord, SearchQuery


class ProviderError(Exception):
    """Error raised by a scholarly provider adapter."""

    def __init__(
        self,
        *,
        provider: ProviderName,
        message: str,
        retryable: bool = False,
        status_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.provider = provider
        self.message = message
        self.retryable = retryable
        self.status_code = status_code


class ResearchProvider(Protocol):
    """Common contract implemented by every scholarly source adapter."""

    provider_name: ProviderName

    async def search(self, query: SearchQuery) -> list[RawPaperRecord]: ...

    async def get_by_identifier(self, identifier: str) -> RawPaperRecord | None: ...
