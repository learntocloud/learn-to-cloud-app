"""Tests for curriculum YAML authoring schemas."""

from scripts.generate_yaml_schemas import _phase_authoring_schema


def test_phase_schema_accepts_authored_lesson_action_labels():
    action_values = _phase_authoring_schema()["$defs"]["LessonAction"]["enum"]

    assert "practice" in action_values
    assert "Practice" in action_values


def test_phase_schema_exposes_lesson_file_but_not_generated_markdown():
    lesson = _phase_authoring_schema()["$defs"]["Lesson"]
    assert "file" in lesson["properties"]
    assert "markdown" not in lesson["properties"]
    assert lesson["additionalProperties"] is False
