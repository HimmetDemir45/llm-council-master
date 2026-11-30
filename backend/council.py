"""Legacy entry point for the 3-stage council.

The real implementation moved to :mod:`backend.orchestrator` during the
F0 refactor. This module re-exports the same public API so older
imports (``from backend.council import run_full_council``, etc.)
continue to work without changes.
"""

from .orchestrator import (
    CouncilError,
    calculate_aggregate_rankings,
    dispatch,
    generate_conversation_title,
    parse_ranking_from_text,
    query_model,
    query_models_parallel,
    run_full_council,
    run_specialist,
    stage1_collect_responses,
    stage2_collect_rankings,
    stage3_synthesize_final,
)

__all__ = [
    "CouncilError",
    "calculate_aggregate_rankings",
    "dispatch",
    "generate_conversation_title",
    "parse_ranking_from_text",
    "query_model",
    "query_models_parallel",
    "run_full_council",
    "run_specialist",
    "stage1_collect_responses",
    "stage2_collect_rankings",
    "stage3_synthesize_final",
]
