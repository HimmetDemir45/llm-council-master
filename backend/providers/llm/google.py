"""Google Gemini generateContent provider."""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

import httpx

from ...config import GOOGLE_API_KEY
from ...router.task_types import TaskType
from ..base import ProviderAdapter, ProviderResult

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 120.0


class GoogleLLM(ProviderAdapter):
    """Gemini chat model via the public generativelanguage REST API."""

    supported_tasks = {
        TaskType.GENERAL_CHAT,
        TaskType.CODE_GENERATION,
        TaskType.REASONING,
        TaskType.CREATIVE_WRITING,
    }

    def __init__(self, model: str, name: Optional[str] = None) -> None:
        self.model = model
        self.name = name or f"google/{model}"

    async def invoke(self, payload: Dict[str, Any]) -> Optional[ProviderResult]:
        if not GOOGLE_API_KEY:
            logger.warning("GOOGLE_API_KEY not set; skipping %s", self.name)
            return None

        messages = _as_messages(payload)
        prompt = messages[-1]["content"] if messages else ""
        timeout = float(payload.get("timeout", DEFAULT_TIMEOUT))

        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={GOOGLE_API_KEY}"
        )
        body = {"contents": [{"parts": [{"text": prompt}]}]}

        start = time.time()
        async with httpx.AsyncClient(timeout=timeout) as client:
            try:
                response = await client.post(url, json=body)
            except httpx.HTTPError as exc:
                logger.error("Google connection error for %s: %s", self.name, exc)
                return None

        try:
            data = response.json()
        except ValueError as exc:
            logger.error("Google parse error for %s: %s", self.name, exc)
            return None

        if response.status_code != 200:
            logger.error(
                "Google API error (%s, status %s): %s",
                self.name,
                response.status_code,
                str(data)[:300],
            )
            return None

        candidates = data.get("candidates")
        if not candidates:
            logger.warning(
                "Google API returned no candidates for %s: %s",
                self.name,
                str(data)[:300],
            )
            return None

        try:
            content = candidates[0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as exc:
            logger.error("Google response shape error for %s: %s", self.name, exc)
            return None

        latency_ms = int((time.time() - start) * 1000)
        return ProviderResult(
            type="text",
            content=content,
            meta={"provider": self.name, "model": self.model, "latency_ms": latency_ms},
        )


def _as_messages(payload: Dict[str, Any]) -> List[Dict[str, str]]:
    messages = payload.get("messages")
    if messages:
        return messages
    prompt = payload.get("prompt") or payload.get("content") or ""
    return [{"role": "user", "content": prompt}]
