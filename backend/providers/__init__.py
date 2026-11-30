"""Provider package — adapters + registry + bootstrap.

Public surface:
- `registry`                 — process-wide ProviderRegistry singleton
- `ProviderAdapter`, ...     — base types so consumers can import from one place
- `bootstrap()`              — idempotent: registers configured providers
"""

from __future__ import annotations

import logging
from typing import Optional

from ..config import CHAIRMAN_MODEL, COUNCIL_MODELS
from .base import Attachment, ProviderAdapter, ProviderError, ProviderResult
from .llm import GoogleLLM, GroqLLM, OllamaLLM, OpenRouterLLM
from .registry import registry

logger = logging.getLogger(__name__)

_bootstrapped = False


def bootstrap() -> None:
    """Idempotently register every provider implied by the current config.

    Today we only auto-derive LLM providers from ``COUNCIL_MODELS`` plus
    ``CHAIRMAN_MODEL``. Image/TTS/Vision providers are added explicitly in
    F2+.
    """
    global _bootstrapped
    if _bootstrapped:
        return

    seen: set[str] = set()
    for model_id in list(COUNCIL_MODELS) + [CHAIRMAN_MODEL]:
        if not model_id or model_id in seen:
            continue
        seen.add(model_id)
        adapter = _llm_from_id(model_id)
        if adapter is not None:
            registry.register(adapter)

    _bootstrapped = True
    logger.info("Provider bootstrap complete (%d providers)", len(seen))


def _llm_from_id(model_id: str) -> Optional[ProviderAdapter]:
    """Map a `<provider>/<model>` identifier to a concrete LLM adapter."""
    if "/" not in model_id:
        logger.warning("Model id missing provider prefix, ignored: %s", model_id)
        return None

    prefix, _, model = model_id.partition("/")

    if prefix == "groq":
        return GroqLLM(model=model, name=model_id)
    if prefix == "google":
        return GoogleLLM(model=model, name=model_id)
    if prefix == "ollama":
        return OllamaLLM(model=model, name=model_id)
    if prefix == "openrouter":
        return OpenRouterLLM(model=model, name=model_id)

    logger.warning("Unknown provider prefix %r for model %s", prefix, model_id)
    return None


def reset_for_tests() -> None:
    """Wipe registry and allow re-bootstrap (test helper)."""
    global _bootstrapped
    registry.clear()
    _bootstrapped = False


__all__ = [
    "Attachment",
    "ProviderAdapter",
    "ProviderError",
    "ProviderResult",
    "bootstrap",
    "registry",
    "reset_for_tests",
]
