"""Generate JSON Schema files from Pydantic curriculum models.

These JSON Schemas drive editor support (autocomplete, validation) for
the curriculum YAML files. They are generated from the same Pydantic
models that the loader uses at runtime, so they stay in lock-step.

Run from the repository root::

    uv run python scripts/generate_yaml_schemas.py

Output:
    src/learn_to_cloud/content/schemas/phase.schema.json
    src/learn_to_cloud/content/schemas/requirement.schema.json

A CI check regenerates these and fails if the committed files differ
(see .github/workflows/ci.yml).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from learn_to_cloud.schemas.curriculum import Phase
from learn_to_cloud.schemas.requirements import HandsOnRequirementAdapter

SCHEMAS_DIR = (
    Path(__file__).resolve().parent.parent
    / "src"
    / "learn_to_cloud"
    / "content"
    / "schemas"
)


def _write_schema(path: Path, schema: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(schema, indent=2, sort_keys=True) + "\n"
    path.write_text(text, encoding="utf-8")


def _phase_authoring_schema() -> dict:
    """Adapt the runtime Phase schema to the authored YAML format."""
    schema = Phase.model_json_schema()

    lesson_schema = schema["$defs"]["Lesson"]
    lesson_schema["properties"].pop("markdown")
    lesson_schema["properties"]["file"] = {
        "type": "string",
        "minLength": 1,
        "pattern": r"\.[mM][dD]$",
        "title": "File",
    }
    lesson_schema["additionalProperties"] = False
    return schema


def main() -> int:
    phase_schema = _phase_authoring_schema()
    requirement_schema = HandsOnRequirementAdapter.json_schema()

    phase_path = SCHEMAS_DIR / "phase.schema.json"
    requirement_path = SCHEMAS_DIR / "requirement.schema.json"

    _write_schema(phase_path, phase_schema)
    _write_schema(requirement_path, requirement_schema)

    print(f"Wrote {phase_path.relative_to(Path.cwd())}")
    print(f"Wrote {requirement_path.relative_to(Path.cwd())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
