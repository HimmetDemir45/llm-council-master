"""Base interfaces shared by every provider adapter."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional, Set

from ..router.task_types import TaskType


@dataclass
class Attachment:
    """A piece of media produced or consumed by a provider.

    Either `path` (relative path under ATTACHMENTS_DIR) or `url` (external)
    should be set. `prompt_used` records what produced the artifact so the
    UI can show it next to the image/audio.
    """

    kind: Literal["image", "audio", "video", "file"]
    path: Optional[str] = None
    url: Optional[str] = None
    mime: Optional[str] = None
    prompt_used: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "path": self.path,
            "url": self.url,
            "mime": self.mime,
            "prompt_used": self.prompt_used,
        }


@dataclass
class ProviderResult:
    """Normalized return value from any provider invocation.

    `type` matches the dominant output modality. `content` carries plain
    text for `type == "text"`. For media types the bytes/URL live in
    `attachments`. `meta` is free-form telemetry (latency, cost, model id).
    """

    type: Literal["text", "image", "audio", "video"]
    content: Optional[str] = None
    attachments: List[Attachment] = field(default_factory=list)
    meta: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "content": self.content,
            "attachments": [a.to_dict() for a in self.attachments],
            "meta": self.meta,
        }


class ProviderError(Exception):
    """Raised by adapters for unrecoverable failures.

    Adapters should *prefer* returning None for transient/recoverable
    failures (so callers can keep the parallel batch alive). Raise this
    only when the failure is misuse (missing required payload field, etc.).
    """


class ProviderAdapter(ABC):
    """All concrete providers (LLM, image, TTS, ...) implement this."""

    #: Unique identifier in the registry (e.g. "groq/llama-3.3-70b-versatile").
    name: str

    #: Tasks this adapter can be selected for.
    supported_tasks: Set[TaskType]

    @abstractmethod
    async def invoke(self, payload: Dict[str, Any]) -> Optional[ProviderResult]:
        """Run the provider.

        Return a `ProviderResult` on success or `None` on a transient failure
        the caller can ignore. Raise `ProviderError` for misuse.
        """

    async def health_check(self) -> bool:
        """Optional probe used by the registry to skip dead providers.

        Default implementation always reports healthy. Override for cheap
        liveness checks (HEAD request, local socket test, etc.).
        """
        return True

    def __repr__(self) -> str:  # pragma: no cover - debug only
        tasks = ",".join(sorted(t.value for t in self.supported_tasks))
        return f"<{self.__class__.__name__} name={self.name!r} tasks={tasks}>"
