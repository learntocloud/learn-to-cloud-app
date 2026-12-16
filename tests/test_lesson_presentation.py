"""Unit tests for Lesson validation and presentation enums."""

import pytest
from pydantic import ValidationError

from learn_to_cloud.schemas.curriculum import (
    Lesson,
    LessonAction,
    ProviderOption,
    TipItem,
    TipType,
)


@pytest.mark.unit
class TestNormalizeLessonAction:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("Practice:", LessonAction.PRACTICE),
            ("practice", LessonAction.PRACTICE),
            ("PRACTICE", LessonAction.PRACTICE),
            ("  Watch:  ", LessonAction.WATCH),
            ("Build", LessonAction.BUILD),
        ],
    )
    def test_yaml_style_input_normalizes(self, raw, expected):
        assert Lesson(title="t", action=raw).action is expected

    @pytest.mark.parametrize("raw", [None, ""])
    def test_missing_action_is_none(self, raw):
        assert Lesson(title="t", action=raw).action is None

    def test_unknown_action_raises(self):
        with pytest.raises(ValueError, match="Unknown lesson action"):
            Lesson(title="t", action="frobnicate")


@pytest.mark.unit
class TestLessonShape:
    def test_file_lesson_has_page(self):
        lesson = Lesson(title="t", file="a.md", slug="a", markdown="# A")
        assert lesson.has_page

    def test_inline_lesson_has_no_page(self):
        assert not Lesson(title="t", url="https://example.com").has_page

    @pytest.mark.parametrize(
        "fields",
        [
            {"file": "a.md", "slug": "a", "markdown": "# A", "url": "https://x"},
            {"file": "a.md", "slug": "a"},
            {"file": "a.md", "markdown": "# A"},
            {"slug": "a", "url": "https://x"},
            {"file": "a.md", "slug": "a", "markdown": "# A", "description": "d"},
            {"url": "https://x", "study_prompt": "Quiz me."},
        ],
    )
    def test_invalid_combinations_raise(self, fields):
        with pytest.raises(ValidationError):
            Lesson(title="t", **fields)


@pytest.mark.unit
class TestLessonSortedOptions:
    def test_canonical_provider_order(self):
        lesson = Lesson(
            title="t",
            options=[
                ProviderOption(provider="gcp", title="G", url="https://g"),
                ProviderOption(provider="aws", title="A", url="https://a"),
                ProviderOption(provider="azure", title="Az", url="https://az"),
                ProviderOption(provider="oracle", title="O", url="https://o"),
            ],
        )
        assert [o.provider for o in lesson.sorted_options] == [
            "azure",
            "aws",
            "gcp",
            "oracle",
        ]


@pytest.mark.unit
class TestTipType:
    def test_string_value_normalizes_to_enum(self):
        item = TipItem(type="warning", text="hi")
        assert item.type is TipType.WARNING
