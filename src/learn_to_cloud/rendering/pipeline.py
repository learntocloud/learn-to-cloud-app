"""Render validated ```pipeline payloads as staged explainer figures.

Payload parsing and validation live in ``schemas/pipeline_diagram.py`` so
content validation can share them. The renderer emits semantic HTML; CSS
(static/css/input.css) handles layout, arrows, and dark mode, so diagrams
need no JavaScript.
"""

from __future__ import annotations

import re
from html import escape, unescape

from learn_to_cloud.schemas.pipeline_diagram import PipelineNode, parse_pipeline

# Matches the HTML python-markdown emits for a ```pipeline fence.
_HTML_FENCE_RE = re.compile(
    r'<pre><code class="language-pipeline">(.*?)</code></pre>', re.DOTALL
)


def render_pipeline_fence(payload: str) -> str:
    """Render one pipeline fence payload to figure HTML.

    Raises :class:`~learn_to_cloud.schemas.pipeline_diagram.PipelineDiagramError`
    when the payload is invalid.
    """
    diagram = parse_pipeline(payload)
    blocks = diagram.blocks
    figure_attrs = ' data-player="chips"' if any(b.lines for b in blocks) else ""
    parts = [f'<figure class="pipeline-figure"{figure_attrs}>']
    if diagram.caption:
        parts.append(
            '<figcaption class="pipeline-caption">'
            f"{escape(diagram.caption)}</figcaption>"
        )
    if diagram.nodes:
        parts.append(_render_map(diagram.nodes))
    # Four or more stages switch from a stretched flex row to a count-based
    # grid so cards keep room for their content (see input.css).
    count = min(len(blocks), 7)
    steps_class = f"pipeline pipeline-n{count}" if len(blocks) >= 4 else "pipeline"
    parts.append(f'<ol class="{steps_class}" role="list">')
    for block in blocks:
        hops_attr = (
            ' data-hops="' + " ".join(f"{a}>{b}" for a, b in block.hops) + '"'
            if block.hops
            else ""
        )
        parts.append(
            f'<li class="pipeline-step pipeline-step-{block.kind}"{hops_attr}>'
        )
        # The note says what happened in plain words, so it leads as the
        # title and the label (usually the command) follows it. A block
        # without a note uses its label as the title.
        title = block.note or block.label
        parts.append(f'<p class="pipeline-title">{escape(title)}</p>')
        if block.note:
            parts.append(f'<p class="pipeline-label">{escape(block.label)}</p>')
        if block.code:
            parts.append(
                f'<pre class="pipeline-code"><code>{escape(block.code)}</code></pre>'
            )
        if block.lines:
            parts.append(_render_chips(block.columns, block.lines))
        if block.text:
            parts.append(f'<p class="pipeline-text">{escape(block.text)}</p>')
        parts.append("</li>")
    parts.append("</ol>")
    parts.append("</figure>")
    return "".join(parts)


def _render_map(nodes: list[PipelineNode]) -> str:
    cols = max(node.col for node in nodes)
    rows = max(node.row for node in nodes)
    parts = [f'<div class="pipeline-map" data-cols="{cols}" data-rows="{rows}">']
    for node in nodes:
        parts.append(
            f'<div class="pipeline-node" data-node="{node.id}" '
            f'data-x="{node.col}" data-y="{node.row}">{escape(node.label)}</div>'
        )
    parts.append("</div>")
    return "".join(parts)


def _chip_class(column: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", column.lower()).strip("-")
    return f"chip-{slug}" if slug else "chip"


def _render_chips(columns: list[str], lines: list[list[str]]) -> str:
    parts = ['<div class="pipeline-rows" role="list">']
    for row in lines:
        parts.append('<div class="pipeline-row" role="listitem">')
        for column, cell in zip(columns, row):
            # An empty cell means "not applicable here", so it gets no chip.
            if not cell:
                continue
            if column in ("file", "terminal"):
                inner = "".join(
                    f'<span class="pipeline-file-line">{escape(line)}</span>'
                    for line in cell.split("\n")
                )
            else:
                inner = escape(cell)
            parts.append(
                f'<span class="pipeline-chip {_chip_class(column)}" '
                f'data-col="{escape(column)}">{inner}</span>'
            )
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def render_pipeline_html_fences(html: str) -> str:
    """Replace ```pipeline fence HTML with rendered figures."""

    def _replace(match: re.Match) -> str:
        return render_pipeline_fence(unescape(match.group(1)))

    return _HTML_FENCE_RE.sub(_replace, html)
