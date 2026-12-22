"""Markdown → HTML rendering with GitHub-style admonition support.

A single renderer instance is shared across threads (Markdown is not
strictly thread-safe across renders, so ``render_md`` resets state on
each call). Results are memoized per input string with ``functools.cache``
so repeated renders of the same authored content are free after the
first hit; the curriculum is small (~272 steps, mostly stable text)
which makes this strategy effectively zero-cost in the request path.
"""

from __future__ import annotations

import re
from functools import cache
from html import unescape

import markdown

from learn_to_cloud.rendering.pipeline import render_pipeline_html_fences

_md = markdown.Markdown(extensions=["fenced_code", "tables"])

# GitHub-style admonition types → (CSS class suffix, label)
_ADMONITION_TYPES: dict[str, tuple[str, str]] = {
    "TIP": ("tip", "Tip"),
    "HINT": ("tip", "Hint"),
    "WARNING": ("warning", "Warning"),
    "IMPORTANT": ("important", "Important"),
    "NOTE": ("note", "Note"),
}

_ADMONITION_TYPES_PATTERN = "|".join(_ADMONITION_TYPES)

# Matches <p>[!TYPE] content</p> inside a blockquote
_ADMONITION_P_RE = re.compile(
    r"<p>\[!(" + _ADMONITION_TYPES_PATTERN + r")\]\s*\n?(.*?)</p>",
    re.DOTALL | re.IGNORECASE,
)


_OUTPUT_FENCE_RE = re.compile(
    r'<pre><code class="language-output">(.*?)</code></pre>', re.DOTALL
)

_HEADING_RE = re.compile(r"<h([23])>(.*?)</h\1>", re.DOTALL)
_TAG_RE = re.compile(r"<[^>]+>")


def _process_output_blocks(html: str) -> str:
    """Wrap ```output fences in a labeled figure so readers do not copy them."""
    return _OUTPUT_FENCE_RE.sub(
        r'<figure class="code-output">'
        r'<figcaption class="code-output-label">Output</figcaption>'
        r"<pre><code>\1</code></pre>"
        r"</figure>",
        html,
    )


def _p_to_callout(match: re.Match) -> str:
    """Convert a single <p>[!TYPE] ...</p> into a callout div."""
    admonition_type = match.group(1).upper()
    body = match.group(2).strip()
    css_class, label = _ADMONITION_TYPES[admonition_type]
    return (
        f'<div class="callout callout-{css_class}">'
        f'<p class="callout-label">{label}</p>'
        f'<div class="callout-content">{body}</div>'
        f"</div>"
    )


def _process_admonitions(html: str) -> str:
    """Convert GitHub-style blockquote admonitions to styled callout divs.

    Handles both single-admonition blockquotes and merged blockquotes
    where Markdown combines consecutive ``>`` lines into one
    ``<blockquote>`` with multiple ``<p>`` tags.
    """

    def _replace_blockquote(bq_match: re.Match) -> str:
        inner = bq_match.group(1)
        # If this blockquote has no admonition markers, leave it alone
        if "[!" not in inner:
            return bq_match.group(0)
        # Replace each <p>[!TYPE]...</p> with a callout div
        result = _ADMONITION_P_RE.sub(_p_to_callout, inner)
        # If everything was converted (no leftover <p> tags), unwrap the blockquote
        if "<p>" not in result:
            return result
        # Mixed content: keep non-admonition parts in the blockquote
        return f"<blockquote>{result}</blockquote>"

    return re.sub(
        r"<blockquote>\s*(.*?)\s*</blockquote>",
        _replace_blockquote,
        html,
        flags=re.DOTALL,
    )


@cache
def render_md(text: str | None) -> str:
    """Render markdown text to HTML with GitHub-style admonition support.

    Supports callout syntax in blockquotes:
    ``> [!TIP] Your tip text``
    ``> [!WARNING] Warning text``
    ``> [!IMPORTANT] Important text``
    ``> [!NOTE] Note text``
    ``> [!HINT] Hint text``

    Fences tagged ``output`` render as a labeled figure with no copy button.
    Fences tagged ``pipeline`` render as staged explainer diagrams.

    Returns empty string if falsy input. Results are memoized across
    the process lifetime keyed by raw input.
    """
    if not text:
        return ""
    _md.reset()
    html = _md.convert(text)
    html = _process_admonitions(html)
    html = _process_output_blocks(html)
    html = render_pipeline_html_fences(html)
    return html


def _slugify_heading(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "section"


@cache
def render_lesson_md(
    text: str | None,
) -> tuple[str, list[dict[str, object]]]:
    """Render lesson markdown with h2/h3 anchors and a table-of-contents list."""
    if not text:
        return "", []
    html = render_md(text)
    toc: list[dict[str, object]] = []
    seen: dict[str, int] = {}

    def _anchor(match: re.Match) -> str:
        level = int(match.group(1))
        inner = match.group(2)
        title = unescape(_TAG_RE.sub("", inner)).strip()
        base = _slugify_heading(title)
        count = seen.get(base, 0)
        seen[base] = count + 1
        slug = base if count == 0 else f"{base}-{count}"
        toc.append({"id": slug, "title": title, "level": level})
        return f'<h{level} id="{slug}">{inner}</h{level}>'

    return _HEADING_RE.sub(_anchor, html), toc
