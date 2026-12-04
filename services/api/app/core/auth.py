"""Supabase JWT authentication dependency."""

from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Any
from uuid import UUID

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from app.core.config import Settings, get_settings
from app.core.errors import AppError

bearer_scheme = HTTPBearer(auto_error=False)
SettingsDep = Annotated[Settings, Depends(get_settings)]
CredentialsDep = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)]


@dataclass(frozen=True)
class AuthenticatedUser:
    """Verified user identity extracted from a Supabase JWT."""

    user_id: UUID
    email: str | None = None


@lru_cache(maxsize=4)
def _get_jwks_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url, cache_keys=True)


def decode_supabase_jwt(token: str, settings: Settings) -> dict[str, Any]:
    """Verify signature, issuer, audience, and expiry of a Supabase JWT."""
    if not token:
        raise AppError(
            code="UNAUTHORIZED",
            message="Authentication token is required.",
            status_code=401,
        )

    issuer = f"{settings.supabase_url.rstrip('/')}/auth/v1" if settings.supabase_url else None

    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg", "")

        if alg.startswith("HS") and settings.supabase_jwt_secret:
            payload = jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                audience=settings.supabase_jwt_audience,
                issuer=issuer,
                options={"require": ["sub", "exp"]},
            )
            return dict(payload)

        if settings.supabase_url:
            jwks_url = f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
            signing_key = _get_jwks_client(jwks_url).get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256", "ES256"],
                audience=settings.supabase_jwt_audience,
                issuer=issuer,
                options={"require": ["sub", "exp"]},
            )
            return dict(payload)

        raise AppError(
            code="AUTH_UNCONFIGURED",
            message="Authentication provider is not configured on the server.",
            status_code=503,
        )
    except AppError:
        raise
    except jwt.PyJWTError as exc:
        raise AppError(
            code="UNAUTHORIZED",
            message="Invalid or expired authentication token.",
            status_code=401,
        ) from exc


async def get_current_user(
    credentials: CredentialsDep,
    settings: SettingsDep,
) -> AuthenticatedUser:
    """FastAPI dependency returning the authenticated user."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(
            code="UNAUTHORIZED",
            message="Missing bearer authentication token.",
            status_code=401,
        )

    payload = decode_supabase_jwt(credentials.credentials, settings)
    try:
        user_id = UUID(str(payload["sub"]))
    except (KeyError, ValueError) as exc:
        raise AppError(
            code="UNAUTHORIZED",
            message="Token subject is not a valid user identifier.",
            status_code=401,
        ) from exc

    email = payload.get("email")
    return AuthenticatedUser(user_id=user_id, email=str(email) if email else None)
