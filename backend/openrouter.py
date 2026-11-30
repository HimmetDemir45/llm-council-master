"""Legacy LLM client shim.

Provider-specific HTTP logic now lives under :mod:`backend.providers.llm`
and is reached through the registry. This module exists so that any
external code still importing ``query_model`` / ``query_models_parallel``
from ``backend.openrouter`` keeps working unchanged.

Prefer importing from :mod:`backend.orchestrator` (or the registry) in new
code.
"""

from .orchestrator import query_model, query_models_parallel

__all__ = ["query_model", "query_models_parallel"]
