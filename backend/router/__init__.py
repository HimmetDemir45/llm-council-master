"""Intent router package.

The router decides whether an incoming message should go to the council
(general/ambiguous tasks) or to a specialist provider (image generation,
TTS, vision, etc.).

This package is filled out across F0–F1:
- F0: Only `task_types.TaskType` is used so provider adapters can declare
  their `supported_tasks`. No classifier yet.
- F1: `classifier`, `intent`, `keywords`, `prompts` modules land here.
"""

from .task_types import TaskType

__all__ = ["TaskType"]
