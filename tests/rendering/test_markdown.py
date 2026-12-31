"""Unit tests for the markdown renderer.

Covers:
- ``render_md`` markdown to HTML conversion
- ``_process_admonitions`` blockquote callout conversion
- ``render_md`` is memoized so repeated calls hit the cache
"""

import re
from pathlib import Path

import pytest

import learn_to_cloud
from learn_to_cloud.rendering.markdown import (
    _process_admonitions,
    render_lesson_md,
    render_md,
)
from learn_to_cloud.rendering.pipeline import render_pipeline_fence
from learn_to_cloud.schemas.pipeline_diagram import (
    CHIP_COLUMNS,
    MAX_ROWS,
    MAX_STAGES,
    PipelineDiagramError,
    pipeline_fence_errors,
)


@pytest.mark.unit
class TestRenderMd:
    def test_basic_paragraph(self):
        result = render_md("hello world")
        assert "<p>" in result
        assert "hello world" in result

    def test_empty_string(self):
        assert render_md("") == ""

    def test_none(self):
        assert render_md(None) == ""

    def test_fenced_code(self):
        result = render_md("```\ncode\n```")
        assert "<pre>" in result and "<code>" in result

    def test_output_fence_renders_as_labeled_figure(self):
        result = render_md("```python\nprint(1)\n```\n\n```output\n1 < 2\n```")
        assert '<code class="language-python">' in result
        assert (
            '<figure class="code-output">'
            '<figcaption class="code-output-label">Output</figcaption>'
            "<pre><code>1 &lt; 2\n</code></pre></figure>"
        ) in result
        assert "language-output" not in result

    def test_table(self):
        md = "| a | b |\n|---|---|\n| 1 | 2 |"
        result = render_md(md)
        assert "<table>" in result

    def test_pipeline_fence_renders_staged_figure(self):
        md = (
            "```pipeline\n"
            "caption: Two stages\n"
            "blocks:\n"
            "  - label: cut\n"
            "    code: |\n"
            "      10.0.0.5\n"
            "    note: keeps field one\n"
            "  - label: sort\n"
            "    text: Groups equal lines < together.\n"
            "    kind: accent\n"
            "```\n"
        )
        result = render_md(md)
        assert '<figure class="pipeline-figure">' in result
        assert '<figcaption class="pipeline-caption">Two stages</figcaption>' in result
        assert '<li class="pipeline-step pipeline-step-data">' in result
        assert '<li class="pipeline-step pipeline-step-accent">' in result
        assert "<code>10.0.0.5\n</code>" in result
        assert "Groups equal lines &lt; together." in result
        assert "language-pipeline" not in result

    def test_pipeline_note_leads_as_title_before_label(self):
        md = (
            "```pipeline\n"
            "blocks:\n"
            "  - label: cut -f 1\n"
            "    text: x\n"
            "    note: Keeps the first field\n"
            "  - label: Is this the right server?\n"
            "    text: y\n"
            "```\n"
        )
        result = render_md(md)
        assert (
            '<p class="pipeline-title">Keeps the first field</p>'
            '<p class="pipeline-label">cut -f 1</p>'
        ) in result
        assert (
            '<p class="pipeline-title">Is this the right server?</p>'
            '<p class="pipeline-text">'
        ) in result

    def test_pipeline_chip_block_renders_colored_chips(self):
        md = (
            "```pipeline\n"
            "blocks:\n"
            "  - label: access.log\n"
            "    columns: [ip, status]\n"
            "    lines:\n"
            '      - ["10.0.0.5", "200"]\n'
            "```\n"
        )
        result = render_md(md)
        assert '<figure class="pipeline-figure" data-player="chips">' in result
        assert '<div class="pipeline-rows" role="list">' in result
        assert '<div class="pipeline-row" role="listitem">' in result
        assert (
            '<span class="pipeline-chip chip-ip" data-col="ip">10.0.0.5</span>'
            in result
        )
        assert (
            '<span class="pipeline-chip chip-status" data-col="status">200</span>'
            in result
        )

    def test_pipeline_file_cell_renders_lines_and_empty_cell_no_chip(self):
        md = (
            "```pipeline\n"
            "blocks:\n"
            "  - label: x\n"
            "    columns: [location, file, value]\n"
            "    lines:\n"
            '      - ["Staging area", "", "(empty)"]\n'
            '      - ["Working tree", "one\\ntwo", ""]\n'
            "```\n"
        )
        result = render_md(md)
        assert 'data-col="value">(empty)</span>' in result
        assert (
            '<span class="pipeline-chip chip-file" data-col="file">'
            '<span class="pipeline-file-line">one</span>'
            '<span class="pipeline-file-line">two</span></span>'
        ) in result
        assert result.count('data-col="file"') == 1
        assert result.count('data-col="value"') == 1

    def test_pipeline_terminal_cell_renders_lines(self):
        md = (
            "```pipeline\n"
            "blocks:\n"
            "  - label: x\n"
            "    columns: [location, terminal]\n"
            "    lines:\n"
            '      - ["Terminal", "hello\\nchild sees:"]\n'
            "```\n"
        )
        assert (
            '<span class="pipeline-chip chip-terminal" data-col="terminal">'
            '<span class="pipeline-file-line">hello</span>'
            '<span class="pipeline-file-line">child sees:</span></span>'
        ) in render_md(md)

    def test_pipeline_code_block_has_no_player(self):
        result = render_md("```pipeline\nblocks:\n  - label: sort\n    code: x\n```\n")
        assert "data-player" not in result
        assert "pipeline-rows" not in result

    def test_pipeline_with_seven_stages_emits_count_class(self):
        blocks = "\n".join(
            f"  - label: step{i}\n    text: content {i}" for i in range(1, 8)
        )
        result = render_md(f"```pipeline\nblocks:\n{blocks}\n```\n")
        assert '<ol class="pipeline pipeline-n7" role="list">' in result

    def test_pipeline_with_five_stages_emits_count_class(self):
        blocks = "\n".join(
            f"  - label: step{i}\n    text: content {i}" for i in range(1, 6)
        )
        result = render_md(f"```pipeline\nblocks:\n{blocks}\n```\n")
        assert '<ol class="pipeline pipeline-n5" role="list">' in result

    def test_pipeline_with_four_stages_emits_count_class(self):
        blocks = "\n".join(
            f"  - label: step{i}\n    text: content {i}" for i in range(1, 5)
        )
        result = render_md(f"```pipeline\nblocks:\n{blocks}\n```\n")
        assert '<ol class="pipeline pipeline-n4" role="list">' in result

    def test_pipeline_with_three_stages_uses_plain_class(self):
        blocks = "\n".join(
            f"  - label: step{i}\n    text: content {i}" for i in range(1, 4)
        )
        result = render_md(f"```pipeline\nblocks:\n{blocks}\n```\n")
        assert '<ol class="pipeline" role="list">' in result

    def test_pipeline_fence_without_caption(self):
        result = render_md(
            "```pipeline\nblocks:\n  - label: only\n    text: one\n```\n"
        )
        assert "pipeline-caption" not in result
        assert "only" in result

    def test_invalid_pipeline_fence_raises_at_render_time(self):
        with pytest.raises(PipelineDiagramError):
            render_md("```pipeline\nblocks: []\n```\n")

    def test_pipeline_fence_errors_scans_raw_markdown(self):
        good = "```pipeline\nblocks:\n  - label: ok\n    text: fine\n```\n"
        bad = "```pipeline\nblocks: []\n```\n"
        assert pipeline_fence_errors(good) == []
        errors = pipeline_fence_errors(f"before\n{bad}after\n")
        assert len(errors) == 1
        assert "'blocks' must be a non-empty list" in errors[0]

    def test_render_pipeline_fence_rejects_unknown_top_level_key(self):
        with pytest.raises(PipelineDiagramError, match="unknown top-level key"):
            render_pipeline_fence("steps:\n  - label: x\n")

    def test_pipeline_rejects_more_stages_than_layout_supports(self):
        blocks = "".join(
            f"  - label: s{i}\n    text: t\n" for i in range(MAX_STAGES + 1)
        )
        with pytest.raises(PipelineDiagramError, match="at most"):
            render_pipeline_fence(f"blocks:\n{blocks}")

    def test_pipeline_rejects_too_many_chip_rows(self):
        rows = "".join('      - ["1"]\n' for _ in range(MAX_ROWS + 1))
        payload = f"blocks:\n  - label: x\n    columns: [count]\n    lines:\n{rows}"
        with pytest.raises(PipelineDiagramError, match="at most"):
            render_pipeline_fence(payload)

    def test_pipeline_rejects_column_without_chip_color(self):
        payload = 'blocks:\n  - label: x\n    columns: [host]\n    lines: [["a"]]\n'
        with pytest.raises(PipelineDiagramError, match="without a chip color: host"):
            render_pipeline_fence(payload)

    _MAP_NODES = (
        "nodes:\n"
        "  - {id: laptop, label: Laptop, col: 1, row: 1}\n"
        "  - {id: resolver, label: Resolver, col: 2, row: 1}\n"
    )

    def test_pipeline_map_renders_nodes_and_stage_hops(self):
        result = render_pipeline_fence(
            self._MAP_NODES + "blocks:\n  - label: ask\n    text: t\n"
            "    hops: [[laptop, resolver], [resolver, laptop]]\n"
        )
        assert '<div class="pipeline-map" data-cols="2" data-rows="1">' in result
        assert (
            '<div class="pipeline-node" data-node="laptop" data-x="1" data-y="1">'
            "Laptop</div>"
        ) in result
        assert 'data-hops="laptop>resolver resolver>laptop"' in result

    @pytest.mark.parametrize(
        ("payload", "expected"),
        [
            (
                "blocks:\n  - label: x\n    text: t\n    hops: [[a, b]]\n",
                "needs a top-level 'nodes'",
            ),
            (
                _MAP_NODES + "blocks:\n  - label: x\n    text: t\n"
                "    hops: [[laptop, dns]]\n",
                "unknown node(s): dns",
            ),
            (
                _MAP_NODES + "blocks:\n  - label: x\n    text: t\n",
                "at least one block with 'hops'",
            ),
            (
                "nodes:\n  - {id: a, label: A, col: 1, row: 1}\n"
                "  - {id: b, label: B, col: 1, row: 1}\n"
                "blocks:\n  - label: x\n    text: t\n    hops: [[a, b]]\n",
                "must not share a col and row",
            ),
        ],
    )
    def test_pipeline_map_rejects_invalid_hops_and_nodes(self, payload, expected):
        with pytest.raises(PipelineDiagramError, match=re.escape(expected)):
            render_pipeline_fence(payload)

    def test_every_chip_column_has_a_css_color(self):
        css = (
            Path(learn_to_cloud.__file__).parent / "static" / "css" / "input.css"
        ).read_text()
        missing = [c for c in CHIP_COLUMNS if f".chip-{c} {{" not in css]
        assert missing == []

    def test_is_cached(self):
        # Sentinel: two calls with the same input return the *exact same*
        # string instance, proving the lru_cache is wired.
        a = render_md("# Hello")
        b = render_md("# Hello")
        assert a is b

    @pytest.mark.parametrize(
        "admon_type,expected_class,expected_label",
        [
            ("TIP", "callout-tip", '<p class="callout-label">Tip</p>'),
            ("WARNING", "callout-warning", '<p class="callout-label">Warning</p>'),
            (
                "IMPORTANT",
                "callout-important",
                '<p class="callout-label">Important</p>',
            ),
            ("NOTE", "callout-note", '<p class="callout-label">Note</p>'),
            ("HINT", "callout-tip", '<p class="callout-label">Hint</p>'),
        ],
    )
    def test_admonition_types(self, admon_type, expected_class, expected_label):
        result = render_md(f"> [!{admon_type}] Body here")
        assert expected_class in result
        assert expected_label in result

    def test_reference_definitions_do_not_leak_between_documents(self):
        first = render_md(
            "[first-document-only]: https://example.com/first-document\n\n"
            "[reference][first-document-only]"
        )
        second = render_md("[reference][first-document-only]")

        assert '<a href="https://example.com/first-document">' in first
        assert "[reference][first-document-only]" in second
        assert "<a " not in second


@pytest.mark.unit
class TestRenderLessonMd:
    def test_headings_get_ids_and_toc(self):
        html, toc = render_lesson_md("## Install Terraform\n\n### Details\n")
        assert '<h2 id="install-terraform">Install Terraform</h2>' in html
        assert '<h3 id="details">Details</h3>' in html
        assert toc == [
            {"id": "install-terraform", "title": "Install Terraform", "level": 2},
            {"id": "details", "title": "Details", "level": 3},
        ]

    def test_inline_markup_is_stripped_from_toc_titles(self):
        html, toc = render_lesson_md("## Run `terraform init`\n")
        assert "<code>" in html
        assert toc == [
            {"id": "run-terraform-init", "title": "Run terraform init", "level": 2}
        ]

    def test_duplicate_headings_get_unique_ids(self):
        html, toc = render_lesson_md("## Setup\n\n## Setup\n")
        assert '<h2 id="setup">' in html and '<h2 id="setup-1">' in html
        assert [item["id"] for item in toc] == ["setup", "setup-1"]

    def test_h1_is_not_anchored(self):
        html, toc = render_lesson_md("# Title\n\n## Body\n")
        assert "<h1>Title</h1>" in html
        assert [item["title"] for item in toc] == ["Body"]

    def test_empty_input(self):
        assert render_lesson_md(None) == ("", [])
        assert render_lesson_md("") == ("", [])


@pytest.mark.unit
class TestProcessAdmonitions:
    def test_admonition_markup_is_converted(self):
        result = _process_admonitions(
            "<blockquote><p>[!NOTE] Keep this body.</p></blockquote>"
        )
        assert 'class="callout callout-note"' in result
        assert '<p class="callout-label">Note</p>' in result
        assert '<div class="callout-content">Keep this body.</div>' in result
        assert "<blockquote>" not in result

    def test_blockquote_without_admonition_is_preserved(self):
        html = "<blockquote><p>Plain quote</p></blockquote>"
        assert _process_admonitions(html) == html
