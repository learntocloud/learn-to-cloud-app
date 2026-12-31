"""Validation for ```pipeline lesson fences (staged explainer diagrams).

A pipeline fence holds a small YAML payload: an optional ``caption`` and a
required ``blocks`` list. Each block needs a ``label`` plus ``text`` or
``code`` (or both) and may add a ``note`` and a ``kind``. An optional
top-level ``nodes`` list places parties on a small grid map; blocks then
list ``hops`` (``[from, to]`` node ids) that the player animates as a packet
moving between them. Parsing and
validation live here so both ``curriculum`` (content validation) and
``rendering`` (HTML output) can use them without crossing import layers.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import yaml

# Visual weight of a block. "data" is the neutral default.
BLOCK_KINDS: tuple[str, ...] = ("data", "action", "accent", "warn")

# Stage layout CSS (ol.pipeline-n4 to n7 in input.css) supports at most seven.
MAX_STAGES = 7

MAX_ROWS = 6

# Map grids stay small so nodes keep readable widths on a phone.
MAX_MAP_SIZE = 4

# Column names with a .chip-<name> color rule in static/css/input.css.
CHIP_COLUMNS: tuple[str, ...] = (
    "ip",
    "method",
    "path",
    "status",
    "count",
    "who",
    "message",
    "location",
    "file",
    "terminal",
    "scope",
    "value",
)

_BLOCK_KEYS = frozenset(
    {"label", "text", "code", "note", "kind", "columns", "lines", "hops"}
)
_NODE_KEYS = frozenset({"id", "label", "col", "row"})
_NODE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")

# Matches a ```pipeline fence in raw lesson markdown.
RAW_FENCE_RE = re.compile(
    r"^```pipeline[^\S\n]*\n(.*?)^```[^\S\n]*$",
    re.MULTILINE | re.DOTALL,
)


class PipelineDiagramError(ValueError):
    """Raised when a pipeline fence payload is not a valid diagram."""


@dataclass(frozen=True)
class PipelineBlock:
    """One validated stage of a pipeline diagram."""

    label: str
    kind: str
    text: str | None = None
    code: str | None = None
    note: str | None = None
    columns: list[str] = field(default_factory=list)
    lines: list[list[str]] = field(default_factory=list)
    hops: list[tuple[str, str]] = field(default_factory=list)


@dataclass(frozen=True)
class PipelineNode:
    """One party placed on a diagram's map grid."""

    id: str
    label: str
    col: int
    row: int


@dataclass(frozen=True)
class PipelineDiagram:
    """A validated pipeline fence payload."""

    caption: str | None
    blocks: list[PipelineBlock]
    nodes: list[PipelineNode] = field(default_factory=list)


def _as_str(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PipelineDiagramError(f"'{field}' must be a non-empty string")
    return value


def _parse_node(node: object, index: int) -> PipelineNode:
    where = f"node {index + 1}"
    if not isinstance(node, dict):
        raise PipelineDiagramError(f"{where} must be a mapping")
    unknown = set(node) - _NODE_KEYS
    if unknown:
        raise PipelineDiagramError(
            f"{where} has unknown key(s): {', '.join(sorted(unknown))}. "
            f"Allowed keys: {', '.join(sorted(_NODE_KEYS))}"
        )
    node_id = _as_str(node.get("id"), f"{where} 'id'")
    if not _NODE_ID_RE.match(node_id):
        raise PipelineDiagramError(
            f"{where} 'id' must use lowercase letters, digits, and hyphens"
        )
    label = _as_str(node.get("label"), f"{where} 'label'")
    position: list[int] = []
    for axis in ("col", "row"):
        value = node.get(axis)
        if not isinstance(value, int) or isinstance(value, bool):
            raise PipelineDiagramError(f"{where} '{axis}' must be an integer")
        if not 1 <= value <= MAX_MAP_SIZE:
            raise PipelineDiagramError(
                f"{where} '{axis}' must be between 1 and {MAX_MAP_SIZE}"
            )
        position.append(value)
    return PipelineNode(id=node_id, label=label, col=position[0], row=position[1])


def _parse_nodes(raw: object) -> list[PipelineNode]:
    if not isinstance(raw, list) or len(raw) < 2:
        raise PipelineDiagramError("'nodes' must be a list of at least two nodes")
    nodes = [_parse_node(node, i) for i, node in enumerate(raw)]
    if len({node.id for node in nodes}) != len(nodes):
        raise PipelineDiagramError("'nodes' must not repeat an id")
    if len({(node.col, node.row) for node in nodes}) != len(nodes):
        raise PipelineDiagramError("'nodes' must not share a col and row")
    return nodes


def _parse_hops(raw: object, where: str, node_ids: set[str]) -> list[tuple[str, str]]:
    if not node_ids:
        raise PipelineDiagramError(f"{where} 'hops' needs a top-level 'nodes' list")
    if not isinstance(raw, list) or not raw:
        raise PipelineDiagramError(f"{where} 'hops' must be a non-empty list")
    hops: list[tuple[str, str]] = []
    for hop in raw:
        if (
            not isinstance(hop, list)
            or len(hop) != 2
            or not all(isinstance(end, str) for end in hop)
        ):
            raise PipelineDiagramError(
                f"{where} each hop must be a [from, to] pair of node ids"
            )
        source, target = hop
        missing = [end for end in hop if end not in node_ids]
        if missing:
            raise PipelineDiagramError(
                f"{where} hop names unknown node(s): {', '.join(missing)}"
            )
        if source == target:
            raise PipelineDiagramError(f"{where} hop must join two different nodes")
        hops.append((source, target))
    return hops


def _parse_block(block: object, index: int, node_ids: set[str]) -> PipelineBlock:
    where = f"block {index + 1}"
    if not isinstance(block, dict):
        raise PipelineDiagramError(f"{where} must be a mapping")
    unknown = set(block) - _BLOCK_KEYS
    if unknown:
        raise PipelineDiagramError(
            f"{where} has unknown key(s): {', '.join(sorted(unknown))}. "
            f"Allowed keys: {', '.join(sorted(_BLOCK_KEYS))}"
        )
    label = _as_str(block.get("label"), f"{where} 'label'")
    text, code, lines = block.get("text"), block.get("code"), block.get("lines")
    if text is None and code is None and lines is None:
        raise PipelineDiagramError(f"{where} needs 'text', 'code', or 'lines'")
    text_str = _as_str(text, f"{where} 'text'") if text is not None else None
    code_str = _as_str(code, f"{where} 'code'") if code is not None else None
    note_raw = block.get("note")
    note = _as_str(note_raw, f"{where} 'note'") if note_raw is not None else None
    kind = block.get("kind", "data")
    if kind not in BLOCK_KINDS:
        raise PipelineDiagramError(
            f"{where} has kind '{kind}'. Use one of: {', '.join(BLOCK_KINDS)}"
        )
    columns: list[str] = []
    parsed_lines: list[list[str]] = []
    if lines is not None:
        if code is not None:
            raise PipelineDiagramError(f"{where} cannot combine 'code' with 'lines'")
        raw_columns = block.get("columns")
        if not isinstance(raw_columns, list) or not raw_columns:
            raise PipelineDiagramError(
                f"{where} 'lines' needs a non-empty 'columns' list"
            )
        if len(set(raw_columns)) != len(raw_columns):
            raise PipelineDiagramError(f"{where} 'columns' must not repeat a name")
        columns = [_as_str(column, f"{where} column") for column in raw_columns]
        uncolored = [column for column in columns if column not in CHIP_COLUMNS]
        if uncolored:
            raise PipelineDiagramError(
                f"{where} has column(s) without a chip color: "
                f"{', '.join(uncolored)}. Use one of: {', '.join(CHIP_COLUMNS)}, "
                "or add a .chip-<name> rule to input.css and to CHIP_COLUMNS"
            )
        if not isinstance(lines, list) or not lines:
            raise PipelineDiagramError(f"{where} 'lines' must be a non-empty list")
        if len(lines) > MAX_ROWS:
            raise PipelineDiagramError(
                f"{where} has {len(lines)} lines. Use at most {MAX_ROWS}"
            )
        for row_index, row in enumerate(lines):
            if not isinstance(row, list) or len(row) != len(columns):
                raise PipelineDiagramError(
                    f"{where} line {row_index + 1} needs exactly "
                    f"{len(columns)} cell(s) matching 'columns'"
                )
            for cell in row:
                if not isinstance(cell, str):
                    raise PipelineDiagramError(
                        f"{where} line {row_index + 1} has a non-string cell"
                    )
        parsed_lines = [[str(cell) for cell in row] for row in lines]
    raw_hops = block.get("hops")
    hops = _parse_hops(raw_hops, where, node_ids) if raw_hops is not None else []
    return PipelineBlock(
        label=label,
        kind=kind,
        text=text_str,
        code=code_str,
        note=note,
        columns=columns,
        lines=parsed_lines,
        hops=hops,
    )


def parse_pipeline(payload: str) -> PipelineDiagram:
    """Parse and validate one pipeline fence payload.

    Raises :class:`PipelineDiagramError` with a message naming the offending
    key when the payload is invalid.
    """
    try:
        data = yaml.safe_load(payload)
    except yaml.YAMLError as exc:
        raise PipelineDiagramError(f"payload is not valid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise PipelineDiagramError("payload must be a mapping with 'blocks'")
    unknown = set(data) - {"caption", "blocks", "nodes"}
    if unknown:
        raise PipelineDiagramError(
            f"unknown top-level key(s): {', '.join(sorted(unknown))}. "
            "Allowed keys: blocks, caption, nodes"
        )
    blocks = data.get("blocks")
    if not isinstance(blocks, list) or not blocks:
        raise PipelineDiagramError("'blocks' must be a non-empty list")
    if len(blocks) > MAX_STAGES:
        raise PipelineDiagramError(
            f"'blocks' has {len(blocks)} stages. Use at most {MAX_STAGES}"
        )
    caption = data.get("caption")
    if caption is not None:
        caption = _as_str(caption, "'caption'")
    raw_nodes = data.get("nodes")
    nodes = _parse_nodes(raw_nodes) if raw_nodes is not None else []
    node_ids = {node.id for node in nodes}
    parsed = [_parse_block(block, i, node_ids) for i, block in enumerate(blocks)]
    if nodes and not any(block.hops for block in parsed):
        raise PipelineDiagramError("'nodes' needs at least one block with 'hops'")
    return PipelineDiagram(caption=caption, blocks=parsed, nodes=nodes)


def pipeline_fence_errors(markdown: str | None) -> list[str]:
    """Return one error per invalid ```pipeline fence in lesson markdown."""
    errors: list[str] = []
    for match in RAW_FENCE_RE.finditer(markdown or ""):
        try:
            parse_pipeline(match.group(1))
        except PipelineDiagramError as exc:
            errors.append(f"pipeline fence: {exc}")
    return errors
