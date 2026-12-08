"""Provider-agnostic LLM client with Google Gemini structured-output implementation."""

from __future__ import annotations

import json
import logging
from typing import Protocol, TypeVar

import httpx
from pydantic import BaseModel

from app.core.config import Settings

logger = logging.getLogger(__name__)
SchemaT = TypeVar("SchemaT", bound=BaseModel)


class LLMError(Exception):
    """Raised when an LLM provider call fails or produces invalid output."""


class LLMClient(Protocol):
    """Provider-agnostic structured LLM interface."""

    provider_name: str
    model_name: str

    async def generate_structured(
        self,
        *,
        system: str,
        user: str,
        schema: type[SchemaT],
    ) -> SchemaT: ...


class GeminiLLMClient:
    """Google Gemini REST API client returning Pydantic-validated JSON."""

    provider_name = "gemini"

    def __init__(
        self,
        *,
        api_key: str,
        model_name: str = "gemini-2.5-flash",
        client: httpx.AsyncClient | None = None,
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
    ) -> None:
        self._api_key = api_key
        self.model_name = model_name or "gemini-2.5-flash"
        self._client = client
        self._base_url = base_url.rstrip("/")

    async def generate_structured(
        self,
        *,
        system: str,
        user: str,
        schema: type[SchemaT],
    ) -> SchemaT:
        if not self._api_key:
            raise LLMError("LLM_API_KEY is not configured.")

        url = f"{self._base_url}/models/{self.model_name}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.2,
                "maxOutputTokens": 4096,
            },
        }
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._api_key,
        }

        try:
            if self._client is not None:
                resp = await self._client.post(url, json=payload, headers=headers, timeout=30.0)
            else:
                async with httpx.AsyncClient() as owned:
                    resp = await owned.post(url, json=payload, headers=headers, timeout=30.0)
        except httpx.HTTPError as exc:
            logger.warning("Gemini request transport error: %s", type(exc).__name__)
            raise LLMError("LLM request failed.") from exc

        if resp.status_code != 200:
            logger.warning("Gemini returned HTTP %s", resp.status_code)
            raise LLMError(f"LLM provider returned status {resp.status_code}.")

        try:
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed_json = json.loads(text)
            return schema.model_validate(parsed_json)
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMError("LLM output failed schema validation.") from exc


def get_llm_client(settings: Settings) -> LLMClient | None:
    """Return configured LLMClient or None when running in deterministic mode."""
    if settings.llm_api_key and settings.llm_provider.lower() in ("", "gemini", "google"):
        return GeminiLLMClient(
            api_key=settings.llm_api_key,
            model_name=settings.llm_model or "gemini-2.5-flash",
        )
    return None
