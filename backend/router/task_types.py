"""Canonical task type enum used by intent router and provider adapters."""

from enum import Enum


class TaskType(str, Enum):
    """High-level categories a user message can fall into.

    Keep this list closed: every provider declares which subset it supports.
    The intent classifier (F1) maps a user message to exactly one of these.
    """

    GENERAL_CHAT = "general_chat"
    CODE_GENERATION = "code_generation"
    REASONING = "reasoning"
    CREATIVE_WRITING = "creative_writing"

    IMAGE_GENERATION = "image_generation"
    IMAGE_EDITING = "image_editing"
    VISION = "vision"

    TTS = "tts"
    STT = "stt"

    MUSIC = "music"
    VIDEO = "video"

    UNKNOWN = "unknown"


# Tasks for which a "council of LLMs" comparison is meaningful.
# Everything else is meant for a single specialist provider.
COUNCIL_ELIGIBLE_TASKS = frozenset(
    {
        TaskType.GENERAL_CHAT,
        TaskType.CODE_GENERATION,
        TaskType.REASONING,
        TaskType.CREATIVE_WRITING,
        TaskType.UNKNOWN,
    }
)
