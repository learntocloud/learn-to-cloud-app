"""Lesson prompt fence kinds and study prompt helpers."""

from __future__ import annotations

import re

# Each lesson prompt fence names one kind, such as ```prompt-clarify.
PROMPT_KINDS: tuple[str, ...] = ("clarify", "quiz", "verify", "tools")

_PROMPT_FENCE_OPEN = re.compile(r"^```prompt(\S*)", re.MULTILINE)


def invalid_prompt_fences(markdown: str | None) -> list[str]:
    """Return each prompt fence tag in the markdown that has no known kind."""
    return [
        f"prompt{suffix}"
        for suffix in _PROMPT_FENCE_OPEN.findall(markdown or "")
        if not (suffix.startswith("-") and suffix[1:] in PROMPT_KINDS)
    ]


def lesson_study_prompt(study_prompt: str, lesson_url: str) -> str:
    """Return a lesson's study prompt with the lesson URL the AI should read."""
    return f"{study_prompt}\n\nLesson: {lesson_url}"


def study_prompt_anchor(phase_order: int, lesson_slug: str) -> str:
    """Return the /prompts page anchor for a lesson's study prompt."""
    return f"study-{phase_order}-{lesson_slug}"
