"""Rate limiting, bounded retries, and TTL caching for scholarly APIs."""

from __future__ import annotations

import asyncio
import random
import time
from collections.abc import Awaitable, Callable
from typing import TypeVar

import httpx

from app.providers.base import ProviderError
from app.providers.models import ProviderName

T = TypeVar("T")

_shared_client: httpx.AsyncClient | None = None


def get_shared_http_client() -> httpx.AsyncClient:
    """Return a shared keep-alive httpx.AsyncClient for scholarly API requests."""
    global _shared_client
    if _shared_client is None or _shared_client.is_closed:
        _shared_client = httpx.AsyncClient(
            timeout=15.0,
            limits=httpx.Limits(max_keepalive_connections=20, max_connections=40),
        )
    return _shared_client


async def close_shared_http_client() -> None:
    """Close the shared httpx.AsyncClient on shutdown."""
    global _shared_client
    if _shared_client is not None and not _shared_client.is_closed:
        await _shared_client.aclose()
    _shared_client = None


class SequentialRateLimiter:
    """Async rate limiter enforcing a minimum delay between requests."""

    def __init__(self, min_interval_seconds: float) -> None:
        self._min_interval = max(0.0, min_interval_seconds)
        self._lock = asyncio.Lock()
        self._last_call: float | None = None

    async def acquire(self) -> None:
        async with self._lock:
            now = time.monotonic()
            if self._last_call is not None:
                elapsed = now - self._last_call
                remaining = self._min_interval - elapsed
                if remaining > 0:
                    await asyncio.sleep(remaining)
            self._last_call = time.monotonic()


class TTLCache[V]:
    """Simple in-memory TTL cache keyed by string."""

    def __init__(self, ttl_seconds: float = 900.0, max_items: int = 512) -> None:
        self._ttl = ttl_seconds
        self._max_items = max_items
        self._store: dict[str, tuple[float, V]] = {}

    def get(self, key: str) -> V | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if time.monotonic() > expires_at:
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: str, value: V) -> None:
        if len(self._store) >= self._max_items:
            oldest_key = next(iter(self._store))
            self._store.pop(oldest_key, None)
        self._store[key] = (time.monotonic() + self._ttl, value)


def _parse_retry_after(header_value: str | None) -> float | None:
    if not header_value:
        return None
    try:
        seconds = float(header_value.strip())
        return max(0.0, min(seconds, 30.0))
    except ValueError:
        return None


async def request_with_retry(
    *,
    provider: ProviderName,
    limiter: SequentialRateLimiter,
    send: Callable[[], Awaitable[httpx.Response]],
    max_attempts: int = 3,
    base_delay: float = 0.75,
) -> httpx.Response:
    """Execute an HTTP request with rate limiting and bounded exponential backoff."""
    last_exc: Exception | None = None

    for attempt in range(1, max_attempts + 1):
        await limiter.acquire()
        try:
            response = await send()
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_exc = exc
            if attempt >= max_attempts:
                raise ProviderError(
                    provider=provider,
                    message=f"{provider} request failed after {attempt} attempts.",
                    retryable=True,
                ) from exc
            jitter = random.uniform(0.0, 0.25)
            await asyncio.sleep(base_delay * (2 ** (attempt - 1)) + jitter)
            continue

        if response.status_code == 200:
            return response

        # Non-retryable client/auth errors
        if response.status_code in (400, 401, 403, 404):
            raise ProviderError(
                provider=provider,
                message=f"{provider} returned status {response.status_code}.",
                retryable=False,
                status_code=response.status_code,
            )

        # Retryable 429 or 5xx
        if response.status_code == 429 or response.status_code >= 500:
            if attempt >= max_attempts:
                raise ProviderError(
                    provider=provider,
                    message=f"{provider} unavailable (HTTP {response.status_code}).",
                    retryable=True,
                    status_code=response.status_code,
                )
            retry_after = _parse_retry_after(response.headers.get("Retry-After"))
            delay = (
                retry_after
                if retry_after is not None
                else base_delay * (2 ** (attempt - 1)) + random.uniform(0.0, 0.25)
            )
            await asyncio.sleep(delay)
            continue

        raise ProviderError(
            provider=provider,
            message=f"{provider} returned unexpected status {response.status_code}.",
            retryable=False,
            status_code=response.status_code,
        )

    raise ProviderError(
        provider=provider,
        message=f"{provider} request failed.",
        retryable=True,
    ) from last_exc
