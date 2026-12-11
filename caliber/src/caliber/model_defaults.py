"""Repository-wide model defaults, and capability checks for OpenAI models."""

from __future__ import annotations

import re
from typing import Literal, cast

ReasoningEffort = Literal["none", "minimal", "low", "medium", "high", "xhigh", "max"]
DEFAULT_OPENAI_MODEL = "gpt-5.6-luna"
#: Claude model the Anthropic assistant engine uses when none is configured. Keep it on a model
#: Anthropic still serves: the previous default (claude-sonnet-4-20250514) was retired on
#: 2026-06-15, after which every Aria turn on the Anthropic engine failed with a 404.
DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-5-5"
DEFAULT_OPENAI_REASONING_EFFORT: ReasoningEffort = "high"
OPENAI_REASONING_EFFORTS = frozenset({"none", "minimal", "low", "medium", "high", "xhigh", "max"})

_REASONING_MODEL_RE = re.compile(r"^o\d", re.IGNORECASE)


def is_reasoning_model(model: str | None) -> bool:
    """Whether ``model`` is an OpenAI reasoning model (o-series or ``gpt-5*``)."""
    lowered = (model or "").lower()
    return bool(_REASONING_MODEL_RE.match(lowered)) or "gpt-5" in lowered


def supports_temperature(model: str | None) -> bool:
    """Whether ``model`` accepts a custom sampling temperature."""
    return not is_reasoning_model(model)


def reasoning_effort_for_model(model: str | None, effort: str | None) -> ReasoningEffort | None:
    """Return a normalized OpenAI reasoning effort when the model accepts it."""
    normalized = (effort or "").strip().lower()
    if is_reasoning_model(model) and normalized in OPENAI_REASONING_EFFORTS:
        return cast(ReasoningEffort, normalized)
    return None
