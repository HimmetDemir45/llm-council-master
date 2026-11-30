"""OpenRouter Chat Completions provider."""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

import httpx

from ...config import OPENROUTER_API_KEY
from ...router.task_types import TaskType
from ..base import ProviderAdapter, ProviderResult

logger = logging.getLogger(__name__)

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_TIMEOUT = 120.0


class OpenRouterLLM(ProviderAdapter):
    """OpenRouter relay. `model` is the full upstream id like ``mistralai/mistral-7b-instruct:free``."""

    supported_tasks = {
        TaskType.GENERAL_CHAT,
        TaskType.CODE_GENERATION,
        TaskType.REASONING,
        TaskType.CREATIVE_WRITING,
    }

    def __init__(self, model: str, name: Optional[str] = None) -> None:
        self.model = model
        self.name = name or f"openrouter/{model}"

    async def invoke(self, payload: Dict[str, Any]) -> Optional[ProviderResult]:
        if not OPENROUTER_API_KEY:
            logger.warning("OPENROUTER_API_KEY not set; skipping %s", self.name)
            return None

        messages = _as_messages(payload)
        timeout = float(payload.get("timeout", DEFAULT_TIMEOUT))
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "HTTP-Referer": "http://localhost:3000",
            "X-Title": "LLM Council",
            "Content-Type": "application/json",
        }
        body = {"model": self.model, "messages": messages}

        start = time.time()
        async with httpx.AsyncClient(timeout=timeout) as client:
            try:
                response = await client.post(OPENROUTER_URL, headers=headers, json=body)
            except httpx.HTTPError as exc:
                logger.error("OpenRouter connection error for %s: %s", self.name, exc)
                return None

        if response.status_code != 200:
            logger.error(
                "OpenRouter API error (%s, status %s): %s",
                self.name,
                response.status_code,
                response.text[:300],
            )
            return None

        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except (KeyError, ValueError, IndexError) as exc:
            logger.error("OpenRouter response shape error for %s: %s", self.name, exc)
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
