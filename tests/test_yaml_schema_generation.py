"""Tests for curriculum YAML authoring schemas."""

from scripts.generate_yaml_schemas import _phase_authoring_schema


def test_phase_schema_exposes_lesson_file_but_not_generated_markdown():
    lesson = _phase_authoring_schema()["$defs"]["Lesson"]
    assert "file" in lesson["properties"]
    assert lesson["properties"]["file"]["pattern"] == r"\.[mM][dD]$"
    assert "markdown" not in lesson["properties"]
    assert lesson["additionalProperties"] is False


def test_phase_schema_lesson_fields_are_all_required():
    lesson = _phase_authoring_schema()["$defs"]["Lesson"]
    assert set(lesson["required"]) == {"slug", "title", "file", "study_prompt"}
