"""Curriculum prompt kinds and the fence syntax that marks them in lessons."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PromptKind:
    """One kind of curriculum prompt and where it fits in a study session."""

    slug: str
    title: str
    description: str


# Ordered as the study loop: clarify, quiz, verify, then tool tasks.
PROMPT_KINDS: tuple[PromptKind, ...] = (
    PromptKind(
        slug="clarify",
        title="Clarify",
        description=(
            "Use these after your first pass through a lesson. Ask about the "
            "words, commands, and errors you did not understand."
        ),
    ),
    PromptKind(
        slug="quiz",
        title="Quiz me",
        description=(
            "Use these to test your memory. Answer each question before you "
            "look anything up."
        ),
    ),
    PromptKind(
        slug="verify",
        title="Verify",
        description=(
            "Use these after you write what you learned in your own words. The "
            "AI lists your gaps. It does not explain or rewrite. You close the "
            "gaps yourself."
        ),
    ),
    PromptKind(
        slug="tools",
        title="Use tools",
        description=(
            "Use these to give an AI agent a task with tools. Check what the "
            "agent did before you trust the result."
        ),
    ),
)

PROMPT_KIND_SLUGS = frozenset(kind.slug for kind in PROMPT_KINDS)

PROMPT_FENCE = re.compile(
    r"^```prompt-([a-z]+)[ \t]*\n(.*?)^```[ \t]*$", re.MULTILINE | re.DOTALL
)

_PROMPT_FENCE_OPEN = re.compile(r"^```prompt(\S*)", re.MULTILINE)


def invalid_prompt_fences(markdown: str | None) -> list[str]:
    """Return each prompt fence tag in the markdown that has no known kind."""
    return [
        f"prompt{suffix}"
        for suffix in _PROMPT_FENCE_OPEN.findall(markdown or "")
        if not (suffix.startswith("-") and suffix[1:] in PROMPT_KIND_SLUGS)
    ]
