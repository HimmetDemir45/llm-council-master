"""Local Ollama provider (OpenAI-compatible chat completions endpoint)."""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

import httpx

from ...config import OLLAMA_BASE_URL
from ...router.task_types import TaskType
from ..base import ProviderAdapter, ProviderResult

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 120.0


class OllamaLLM(ProviderAdapter):
    """Ollama via its `/v1/chat/completions` shim.

    `model` is the bare model id like ``deepseek-r1:8b``. Ollama runs locally
    so failures usually mean the server is down or the model is missing.
    """

    supported_tasks = {
        TaskType.GENERAL_CHAT,
        TaskType.CODE_GENERATION,
        TaskType.REASONING,
        TaskType.CREATIVE_WRITING,
    }

    def __init__(self, model: str, name: Optional[str] = None) -> None:
        self.model = model
        self.name = name or f"ollama/{model}"

    async def invoke(self, payload: Dict[str, Any]) -> Optional[ProviderResult]:
        messages = _as_messages(payload)
        timeout = float(payload.get("timeout", DEFAULT_TIMEOUT))
        url = f"{OLLAMA_BASE_URL}/chat/completions"
        body = {"model": self.model, "messages": messages, "stream": False}

        start = time.time()
        async with httpx.AsyncClient(timeout=timeout) as client:
            try:
                response = await client.post(url, json=body)
            except httpx.HTTPError as exc:
                logger.error("Ollama connection error for %s: %s", self.name, exc)
                return None

        if response.status_code != 200:
            logger.error(
                "Ollama API error (%s, status %s): %s",
                self.name,
                response.status_code,
                response.text[:300],
            )
            return None

        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except (KeyError, ValueError, IndexError) as exc:
            logger.error("Ollama response shape error for %s: %s", self.name, exc)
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
