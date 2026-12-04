"""Multi-provider scholarly retrieval orchestrator with caching and partial-failure handling."""

from __future__ import annotations

import asyncio
import logging

from app.providers.base import ProviderError, ResearchProvider
from app.providers.http import TTLCache
from app.providers.models import ProviderName, RawPaperRecord, RetrievalResult, SearchQuery
from app.providers.normalizer import deduplicate_records

logger = logging.getLogger(__name__)


class ResearchRetrievalService:
    """Queries configured scholarly providers, handles partial outages, and deduplicates."""

    def __init__(
        self,
        providers: list[ResearchProvider],
        *,
        cache: TTLCache[list[RawPaperRecord]] | None = None,
    ) -> None:
        self._providers = providers
        self._cache = cache or TTLCache[list[RawPaperRecord]](ttl_seconds=900.0)

    def _cache_key(self, provider: ProviderName, query: SearchQuery) -> str:
        return (
            f"{provider}:{query.query_text.strip().lower()}:"
            f"{query.date_from}:{query.date_to}:{query.max_results}"
        )

    async def _search_one(
        self, provider: ResearchProvider, query: SearchQuery
    ) -> tuple[ProviderName, list[RawPaperRecord] | None]:
        key = self._cache_key(provider.provider_name, query)
        cached = self._cache.get(key)
        if cached is not None:
            return provider.provider_name, cached

        try:
            records = await provider.search(query)
        except ProviderError as exc:
            logger.warning(
                "Provider %s failed during search: %s",
                provider.provider_name,
                exc.message,
            )
            return provider.provider_name, None
        except Exception as exc:
            logger.warning(
                "Unexpected error from provider %s: %s",
                provider.provider_name,
                type(exc).__name__,
            )
            return provider.provider_name, None

        self._cache.set(key, records)
        return provider.provider_name, records

    async def search(self, query: SearchQuery) -> RetrievalResult:
        """Run search across all configured providers and deduplicate results."""
        outcomes = await asyncio.gather(
            *(self._search_one(provider, query) for provider in self._providers)
        )

        sources_used: list[ProviderName] = []
        sources_unavailable: list[ProviderName] = []
        all_raw: list[RawPaperRecord] = []

        for provider_name, records in outcomes:
            if records is None:
                sources_unavailable.append(provider_name)
            else:
                sources_used.append(provider_name)
                all_raw.extend(records)

        papers = deduplicate_records(all_raw)
        return RetrievalResult(
            papers=papers,
            sources_used=sources_used,
            sources_unavailable=sources_unavailable,
            raw_count=len(all_raw),
        )
