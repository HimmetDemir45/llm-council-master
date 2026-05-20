"""Top-level request orchestrator.

This module replaces `council.py`. It still hosts the 3-stage council
implementation (now backed by the provider registry instead of the old
`openrouter.py` helper) and exposes stub hooks for the specialist branch
that lands in F2.

`council.py` is preserved as a thin re-export shim so existing imports
continue to work.
"""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from .config import CHAIRMAN_MODEL, COUNCIL_MODELS
from .providers import bootstrap, registry

logger = logging.getLogger(__name__)

# Ensure providers are registered the first time this module is imported.
bootstrap()


class CouncilError(Exception):
    """Raised when the council cannot produce any meaningful response."""


# ----------------------------------------------------------------------
# Legacy helpers — keep the public surface of the old `openrouter.py`.
# Now delegated to the provider registry.
# ----------------------------------------------------------------------


async def query_model(
    model: str,
    messages: List[Dict[str, str]],
    timeout: float = 120.0,
) -> Optional[Dict[str, Any]]:
    """Run a single LLM call. Returns ``{"content": ...}`` or None on failure."""
    provider = registry.get(model)
    if provider is None:
        logger.error("No provider registered for model %s", model)
        return None

    result = await provider.invoke({"messages": messages, "timeout": timeout})
    if result is None:
        registry.record_failure(model)
        return None

    registry.record_success(model)
    return {"content": result.content}


async def query_models_parallel(
    models: List[str],
    messages: List[Dict[str, str]],
) -> Dict[str, Optional[Dict[str, Any]]]:
    """Run several LLM calls concurrently. Returns ``{model: response or None}``."""
    tasks = [query_model(model, messages) for model in models]
    responses = await asyncio.gather(*tasks)
    return {model: response for model, response in zip(models, responses)}


# ----------------------------------------------------------------------
# COUNCIL MODE — the original 3-stage flow.
# ----------------------------------------------------------------------


async def stage1_collect_responses(user_query: str) -> List[Dict[str, Any]]:
    """Stage 1: query every council member in parallel; drop failures."""
    messages = [{"role": "user", "content": user_query}]
    responses = await query_models_parallel(COUNCIL_MODELS, messages)

    stage1_results: List[Dict[str, Any]] = []
    for model, response in responses.items():
        if response is None:
            continue
        stage1_results.append(
            {"model": model, "response": response.get("content", "")}
        )
    return stage1_results


async def stage2_collect_rankings(
    user_query: str,
    stage1_results: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
    """Stage 2: anonymize Stage 1 outputs, ask every model to rank them."""
    labels = [chr(65 + i) for i in range(len(stage1_results))]
    label_to_model = {
        f"Response {label}": result["model"]
        for label, result in zip(labels, stage1_results)
    }

    responses_text = "\n\n".join(
        f"Response {label}:\n{result['response']}"
        for label, result in zip(labels, stage1_results)
    )

    ranking_prompt = f"""You are evaluating different responses to the following question:

Question: {user_query}

Here are the responses from different models (anonymized):

{responses_text}

Your task:
1. First, evaluate each response individually. For each response, explain what it does well and what it does poorly.
2. Then, at the very end of your response, provide a final ranking.

IMPORTANT: Your final ranking MUST be formatted EXACTLY as follows:
- Start with the line "FINAL RANKING:" (all caps, with colon)
- Then list the responses from best to worst as a numbered list
- Each line should be: number, period, space, then ONLY the response label (e.g., "1. Response A")
- Do not add any other text or explanations in the ranking section

Example of the correct format for your ENTIRE response:

Response A provides good detail on X but misses Y...
Response B is accurate but lacks depth on Z...
Response C offers the most comprehensive answer...

FINAL RANKING:
1. Response C
2. Response A
3. Response B

Now provide your evaluation and ranking:"""

    messages = [{"role": "user", "content": ranking_prompt}]
    responses = await query_models_parallel(COUNCIL_MODELS, messages)

    stage2_results: List[Dict[str, Any]] = []
    for model, response in responses.items():
        if response is None:
            continue
        full_text = response.get("content", "")
        stage2_results.append(
            {
                "model": model,
                "ranking": full_text,
                "parsed_ranking": parse_ranking_from_text(full_text),
            }
        )

    return stage2_results, label_to_model


async def stage3_synthesize_final(
    user_query: str,
    stage1_results: List[Dict[str, Any]],
    stage2_results: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Stage 3: ask the chairman to synthesize a final answer."""
    stage1_text = "\n\n".join(
        f"Model: {result['model']}\nResponse: {result['response']}"
        for result in stage1_results
    )
    stage2_text = "\n\n".join(
        f"Model: {result['model']}\nRanking: {result['ranking']}"
        for result in stage2_results
    )

    chairman_prompt = f"""You are the Chairman of an LLM Council. Multiple AI models have provided responses to a user's question, and then ranked each other's responses.

Original Question: {user_query}

STAGE 1 - Individual Responses:
{stage1_text}

STAGE 2 - Peer Rankings:
{stage2_text}

Your task as Chairman is to synthesize all of this information into a single, comprehensive, accurate answer to the user's original question. Consider:
- The individual responses and their insights
- The peer rankings and what they reveal about response quality
- Any patterns of agreement or disagreement

Provide a clear, well-reasoned final answer that represents the council's collective wisdom:"""

    messages = [{"role": "user", "content": chairman_prompt}]
    response = await query_model(CHAIRMAN_MODEL, messages)

    if response is None:
        logger.error("Chairman model %s failed to produce a synthesis", CHAIRMAN_MODEL)
        return {
            "model": CHAIRMAN_MODEL,
            "response": (
                "Başkan modeli (Chairman) bir sentez üretemedi. "
                "Lütfen tekrar deneyin; sorun devam ederse API anahtarlarını ve model durumunu kontrol edin."
            ),
        }

    return {"model": CHAIRMAN_MODEL, "response": response.get("content", "")}


def parse_ranking_from_text(ranking_text: str) -> List[str]:
    """Extract the FINAL RANKING list (or any "Response X" hits as fallback)."""
    if "FINAL RANKING:" in ranking_text:
        _, _, ranking_section = ranking_text.partition("FINAL RANKING:")
        numbered = re.findall(r"\d+\.\s*Response [A-Z]", ranking_section)
        if numbered:
            return [re.search(r"Response [A-Z]", m).group() for m in numbered]
        return re.findall(r"Response [A-Z]", ranking_section)
    return re.findall(r"Response [A-Z]", ranking_text)


def calculate_aggregate_rankings(
    stage2_results: List[Dict[str, Any]],
    label_to_model: Dict[str, str],
) -> List[Dict[str, Any]]:
    """Average each model's position across peer rankings (lower = better)."""
    from collections import defaultdict

    positions: Dict[str, List[int]] = defaultdict(list)
    for ranking in stage2_results:
        parsed = parse_ranking_from_text(ranking["ranking"])
        for position, label in enumerate(parsed, start=1):
            model_name = label_to_model.get(label)
            if model_name:
                positions[model_name].append(position)

    aggregate: List[Dict[str, Any]] = []
    for model, model_positions in positions.items():
        if not model_positions:
            continue
        aggregate.append(
            {
                "model": model,
                "average_rank": round(sum(model_positions) / len(model_positions), 2),
                "rankings_count": len(model_positions),
            }
        )

    aggregate.sort(key=lambda x: x["average_rank"])
    return aggregate


async def generate_conversation_title(user_query: str) -> str:
    """Produce a short title for the conversation from the user's first message."""
    title_prompt = f"""Generate a very short title (3-5 words maximum) that summarizes the following question.
The title should be concise and descriptive. Do not use quotes or punctuation in the title.

Question: {user_query}

Title:"""

    messages = [{"role": "user", "content": title_prompt}]
    response = await query_model("google/gemini-2.5-flash", messages, timeout=30.0)

    if response is None:
        return "New Conversation"

    title = response.get("content", "New Conversation").strip().strip('"\'')
    if len(title) > 50:
        title = title[:47] + "..."
    return title


async def run_full_council(
    user_query: str,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any], Dict[str, Any]]:
    """End-to-end 3-stage council run.

    Returns ``(stage1, stage2, stage3, metadata)``. Raises ``CouncilError``
    if no council member produced a Stage 1 response.
    """
    stage1_results = await stage1_collect_responses(user_query)
    if not stage1_results:
        logger.error("All council models failed in Stage 1")
        raise CouncilError(
            "Konsey üyelerinin hiçbiri yanıt veremedi. Lütfen API anahtarlarını ve model erişimini kontrol edin."
        )

    stage2_results, label_to_model = await stage2_collect_rankings(
        user_query, stage1_results
    )
    aggregate_rankings = calculate_aggregate_rankings(stage2_results, label_to_model)
    stage3_result = await stage3_synthesize_final(
        user_query, stage1_results, stage2_results
    )

    metadata = {
        "label_to_model": label_to_model,
        "aggregate_rankings": aggregate_rankings,
    }
    return stage1_results, stage2_results, stage3_result, metadata


# ----------------------------------------------------------------------
# SPECIALIST MODE — placeholder, real implementation lands in F1/F2.
# Exposed now so callers can refer to the symbol without breaking imports
# later when intent routing is added.
# ----------------------------------------------------------------------


async def run_specialist(
    task_type: Any,
    prompt: str,
    attachments: Optional[List[Dict[str, Any]]] = None,
    provider_hint: Optional[str] = None,
) -> Dict[str, Any]:
    """Run a single specialist provider for a known task type.

    Not implemented until F2 — raises ``NotImplementedError`` so any
    accidental usage during F0 fails loudly instead of silently.
    """
    raise NotImplementedError(
        "Specialist mode arrives in F2. Use run_full_council() for now."
    )


async def dispatch(
    user_query: str,
    attachments: Optional[List[Dict[str, Any]]] = None,
) -> Tuple[str, Any]:
    """Top-level entry: pick council vs specialist and run it.

    F0 stub: always returns ``("council", run_full_council(...))`` so the
    public shape is final even though no intent routing exists yet.
    """
    return "council", await run_full_council(user_query)
