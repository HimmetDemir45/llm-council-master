"""In-process provider registry with a tiny circuit breaker.

The registry is a global singleton (`registry`). Providers register themselves
during application startup (see `backend.providers.bootstrap`).

Failure handling:
- After 3 consecutive failures a provider is "tripped" for `BAN_SECONDS`.
- Successful invocation immediately resets the failure counter.
- Tripped providers are filtered out of `get_for_task()` results but remain
  reachable via `get()` so they can be probed by health checks.
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict
from typing import Dict, Iterable, List, Optional

from ..router.task_types import TaskType
from .base import ProviderAdapter

logger = logging.getLogger(__name__)

#: How long a provider stays tripped after the failure threshold is hit.
BAN_SECONDS = 60
#: Consecutive failure count that trips the breaker.
FAILURE_THRESHOLD = 3


class _Health:
    __slots__ = ("failures", "banned_until")

    def __init__(self) -> None:
        self.failures = 0
        self.banned_until = 0.0

    def is_banned(self) -> bool:
        return self.banned_until > time.time()


class ProviderRegistry:
    def __init__(self) -> None:
        self._providers: Dict[str, ProviderAdapter] = {}
        self._by_task: Dict[TaskType, List[str]] = defaultdict(list)
        self._health: Dict[str, _Health] = defaultdict(_Health)

    # ---- registration ----------------------------------------------------

    def register(self, provider: ProviderAdapter) -> None:
        """Register (or overwrite) a provider keyed by `provider.name`."""
        if provider.name in self._providers:
            logger.debug("Overwriting existing provider registration: %s", provider.name)
            # Remove from task lists before re-adding.
            for names in self._by_task.values():
                while provider.name in names:
                    names.remove(provider.name)

        self._providers[provider.name] = provider
        for task in provider.supported_tasks:
            self._by_task[task].append(provider.name)

        logger.info(
            "Registered provider %s for tasks=%s",
            provider.name,
            sorted(t.value for t in provider.supported_tasks),
        )

    def clear(self) -> None:
        """Wipe the registry. Mainly useful in tests."""
        self._providers.clear()
        self._by_task.clear()
        self._health.clear()

    # ---- lookup ----------------------------------------------------------

    def get(self, name: str) -> Optional[ProviderAdapter]:
        """Return the adapter by name, or None if unknown."""
        return self._providers.get(name)

    def get_for_task(
        self,
        task: TaskType,
        hint: Optional[str] = None,
    ) -> List[ProviderAdapter]:
        """Return non-banned adapters for `task`, hinted-first.

        If `hint` matches a registered provider that supports the task it is
        placed at the head of the returned list. Banned providers are
        filtered out entirely.
        """
        names = list(self._by_task.get(task, []))
        if hint and hint in self._providers and hint not in names:
            # Hint isn't natively registered for this task — only honor it
            # when the provider actually supports the task.
            if task in self._providers[hint].supported_tasks:
                names.insert(0, hint)
        elif hint and hint in names:
            names = [hint] + [n for n in names if n != hint]

        result: List[ProviderAdapter] = []
        for name in names:
            if self._health[name].is_banned():
                continue
            result.append(self._providers[name])
        return result

    def names(self) -> Iterable[str]:
        return self._providers.keys()

    # ---- circuit breaker -------------------------------------------------

    def record_failure(self, name: str) -> None:
        health = self._health[name]
        health.failures += 1
        if health.failures >= FAILURE_THRESHOLD:
            health.banned_until = time.time() + BAN_SECONDS
            health.failures = 0
            logger.warning(
                "Provider %s tripped circuit breaker for %ds",
                name,
                BAN_SECONDS,
            )

    def record_success(self, name: str) -> None:
        health = self._health[name]
        health.failures = 0
        health.banned_until = 0.0

    def is_banned(self, name: str) -> bool:
        return self._health[name].is_banned()


#: Process-wide singleton.
registry = ProviderRegistry()
