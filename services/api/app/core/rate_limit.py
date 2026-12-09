"""Per-user sliding-window rate limiter for AI and scholarly endpoints."""

from __future__ import annotations

import time
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends

from app.core.auth import AuthenticatedUser, get_current_user
from app.core.errors import AppError


class SlidingWindowRateLimiter:
    """In-memory per-user sliding-window rate limiter."""

    def __init__(self) -> None:
        self._hits: dict[tuple[str, UUID], deque[float]] = defaultdict(deque)

    def check(self, scope: str, user_id: UUID, *, max_requests: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        bucket = self._hits[(scope, user_id)]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= max_requests:
            raise AppError(
                code="RESOURCE_LIMIT_REACHED",
                message=(
                    f"Rate limit reached for {scope}. "
                    "Please wait a few minutes before trying again."
                ),
                status_code=429,
                retryable=True,
            )
        bucket.append(now)

    def reset(self) -> None:
        self._hits.clear()


_limiter = SlidingWindowRateLimiter()


def get_rate_limiter() -> SlidingWindowRateLimiter:
    """Return shared rate limiter instance."""
    return _limiter


def require_rate_limit(
    scope: str,
    *,
    max_requests: int,
    window_seconds: int,
) -> Callable[..., Awaitable[None]]:
    """FastAPI dependency enforcing a per-user sliding-window quota."""

    async def _dependency(
        user: Annotated[AuthenticatedUser, Depends(get_current_user)],
        limiter: Annotated[SlidingWindowRateLimiter, Depends(get_rate_limiter)],
    ) -> None:
        limiter.check(
            scope,
            user.user_id,
            max_requests=max_requests,
            window_seconds=window_seconds,
        )

    return _dependency
