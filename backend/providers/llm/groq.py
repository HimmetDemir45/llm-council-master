"""Groq Chat Completions provider (OpenAI-compatible API)."""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

import httpx

from ...config import GROQ_API_KEY
from ...router.task_types import TaskType
from ..base import ProviderAdapter, ProviderResult

logger = logging.getLogger(__name__)

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_TIMEOUT = 120.0


class GroqLLM(ProviderAdapter):
    """Groq chat model. `model` is the bare model id like ``llama-3.3-70b-versatile``.

    The adapter `name` keeps the legacy ``groq/<model>`` prefix so existing
    storage records (which embed full model identifiers) remain readable.
    """

    supported_tasks = {
        TaskType.GENERAL_CHAT,
        TaskType.CODE_GENERATION,
        TaskType.REASONING,
        TaskType.CREATIVE_WRITING,
    }

    def __init__(self, model: str, name: Optional[str] = None) -> None:
        self.model = model
        self.name = name or f"groq/{model}"

    async def invoke(self, payload: Dict[str, Any]) -> Optional[ProviderResult]:
        if not GROQ_API_KEY:
            logger.warning("GROQ_API_KEY not set; skipping %s", self.name)
            return None

        messages = _as_messages(payload)
        timeout = float(payload.get("timeout", DEFAULT_TIMEOUT))
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        }
        body = {"model": self.model, "messages": messages}

        start = time.time()
        async with httpx.AsyncClient(timeout=timeout) as client:
            try:
                response = await client.post(GROQ_URL, headers=headers, json=body)
            except httpx.HTTPError as exc:
                logger.error("Groq connection error for %s: %s", self.name, exc)
                return None

        if response.status_code != 200:
            logger.error(
                "Groq API error (%s, status %s): %s",
                self.name,
                response.status_code,
                response.text[:300],
            )
            return None

        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except (KeyError, ValueError, IndexError) as exc:
            logger.error("Groq response shape error for %s: %s", self.name, exc)
            return None

        latency_ms = int((time.time() - start) * 1000)
        return ProviderResult(
            type="text",
            content=content,
            meta={"provider": self.name, "model": self.model, "latency_ms": latency_ms},
        )


def _as_messages(payload: Dict[str, Any]) -> List[Dict[str, str]]:
    """Accept either ``messages=[...]`` or a flat ``prompt``/``content`` string."""
    messages = payload.get("messages")
    if messages:
        return messages
    prompt = payload.get("prompt") or payload.get("content") or ""
    return [{"role": "user", "content": prompt}]
