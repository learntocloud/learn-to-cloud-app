"""Unit tests for the curriculum YAML loader.

Tests cover:
- _validate_lessons_payload lesson slug rules
- _load_phase directory-based phase loading
- get_all_phases discovery and sorting
- validate_content cross-file checks
"""

from pathlib import Path
from unittest.mock import patch
from uuid import UUID

import pytest
import yaml
from pydantic import ValidationError

from learn_to_cloud.curriculum.yaml_loader import (
    ContentValidationError,
    _load_phase,
    _validate_lessons_payload,
    clear_cache,
    validate_content,
)
from learn_to_cloud.curriculum.yaml_loader import (
    get_all_phases_from_yaml as get_all_phases,
)
from learn_to_cloud.schemas.curriculum import (
    Lesson,
    Phase,
    PhaseHandsOnVerificationOverview,
)


@pytest.fixture(autouse=True)
def _clear_content_cache():
    """Clear lru_cache between tests."""
    clear_cache()
    yield
    clear_cache()


# ---------------------------------------------------------------------------
# _validate_lessons_payload
# ---------------------------------------------------------------------------


@pytest.mark.unit
class TestValidateLessonsPayload:
    def test_valid_payload(self):
        lessons = [
            {"title": "Intro", "file": "intro.md", "slug": "intro"},
        ]
        _validate_lessons_payload(lessons, "phase0")

    def test_requires_slug_for_file_lesson(self):
        lessons = [{"title": "Intro", "file": "intro.md"}]
        with pytest.raises(ContentValidationError, match="invalid lesson slug"):
            _validate_lessons_payload(lessons, "phase0")

    def test_rejects_lesson_without_file(self):
        lessons = [{"title": "Read", "slug": "read", "study_prompt": "Quiz me."}]
        with pytest.raises(ContentValidationError, match="non-empty file"):
            _validate_lessons_payload(lessons, "phase0")

    @pytest.mark.parametrize("slug", ["Uppercase", "two words"])
    def test_rejects_invalid_slug(self, slug: str):
        lessons = [{"title": "Intro", "file": "intro.md", "slug": slug}]
        with pytest.raises(ContentValidationError, match="invalid lesson slug"):
            _validate_lessons_payload(lessons, "phase0")

    def test_rejects_duplicate_slugs(self):
        lessons = [
            {"title": "One", "file": "one.md", "slug": "intro"},
            {"title": "Two", "file": "two.md", "slug": "intro"},
        ]
        with pytest.raises(ContentValidationError, match="duplicate"):
            _validate_lessons_payload(lessons, "phase0")

    def test_rejects_reserved_verification_slug(self):
        lessons = [
            {"title": "Verify", "file": "verification.md", "slug": "verification"}
        ]
        with pytest.raises(ContentValidationError, match="reserved"):
            _validate_lessons_payload(lessons, "phase0")

    def test_rejects_authored_markdown(self):
        lessons = [{"title": "Intro", "markdown": "not from a file"}]
        with pytest.raises(ContentValidationError, match="generated, not authored"):
            _validate_lessons_payload(lessons, "phase0")

    def test_non_list_lessons_raises(self):
        with pytest.raises(ContentValidationError, match="must be a list"):
            _validate_lessons_payload("nope", "phase0")

    def test_non_dict_lesson_raises(self):
        with pytest.raises(ContentValidationError, match="must be a mapping"):
            _validate_lessons_payload(["nope"], "phase0")


# ---------------------------------------------------------------------------
# _load_phase
# ---------------------------------------------------------------------------


def _write_phase(tmp_path: Path, lessons: list[dict], **fields: object) -> Path:
    phase_dir = tmp_path / "phase0"
    phase_dir.mkdir(exist_ok=True)
    data = {
        "uuid": "00000000-0000-0000-0000-000000000100",
        "name": "Foundation",
        "order": 0,
        "lessons": lessons,
        **fields,
    }
    (phase_dir / "_phase.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    return phase_dir


def _load(tmp_path: Path, *, strict: bool = True) -> Phase | None:
    with patch(
        "learn_to_cloud.curriculum.yaml_loader._get_content_dir",
        autospec=True,
        return_value=tmp_path,
    ):
        return _load_phase("phase0", strict=strict)


def _file_lesson(file: str, **fields: object) -> dict:
    return {
        "title": "Introduction",
        "file": file,
        "slug": "intro",
        "study_prompt": "Quiz me.",
        **fields,
    }


@pytest.mark.unit
class TestLoadPhase:
    def test_missing_meta_file_returns_none(self, tmp_path: Path):
        assert _load(tmp_path, strict=False) is None

    def test_loads_lessons_in_authored_order(self, tmp_path: Path):
        phase_dir = _write_phase(
            tmp_path,
            [
                _file_lesson("lessons/intro.md"),
                _file_lesson("lessons/more.md", title="Read more", slug="read-more"),
            ],
        )
        (phase_dir / "lessons").mkdir()
        (phase_dir / "lessons" / "intro.md").write_text("# Hello\n", encoding="utf-8")
        (phase_dir / "lessons" / "more.md").write_text("# More\n", encoding="utf-8")

        phase = _load(tmp_path)
        assert phase is not None
        assert phase.slug == "phase0"
        assert [lesson.title for lesson in phase.lessons] == [
            "Introduction",
            "Read more",
        ]
        assert phase.lessons[0].markdown == "# Hello\n"

    @pytest.mark.parametrize(
        "file",
        ["", "../outside.md", "missing.md", "lesson.txt", "empty.md"],
    )
    def test_rejects_invalid_lesson_files(self, tmp_path: Path, file: str):
        phase_dir = _write_phase(tmp_path, [_file_lesson(file)])
        (phase_dir / "empty.md").write_text(" \n", encoding="utf-8")
        with pytest.raises(ContentValidationError):
            _load(tmp_path)

    def test_rejects_absolute_lesson_file(self, tmp_path: Path):
        _write_phase(tmp_path, [_file_lesson(str(tmp_path / "intro.md"))])
        with pytest.raises(ContentValidationError, match="invalid lesson file"):
            _load(tmp_path)

    def test_rejects_unknown_lesson_fields(self, tmp_path: Path):
        phase_dir = _write_phase(
            tmp_path, [_file_lesson("intro.md", url="https://example.com")]
        )
        (phase_dir / "intro.md").write_text("# Hello", encoding="utf-8")
        with pytest.raises(ValidationError, match="Extra inputs"):
            _load(tmp_path)

    def test_rejects_retired_modules_key(self, tmp_path: Path):
        _write_phase(tmp_path, [], modules=["basics"])
        with pytest.raises(ContentValidationError, match="replace 'modules'"):
            _load(tmp_path)
        assert _load(tmp_path, strict=False) is None

    def test_invalid_yaml_returns_none(self, tmp_path: Path):
        (tmp_path / "phase0").mkdir()
        (tmp_path / "phase0" / "_phase.yaml").write_text("{invalid yaml: [")
        assert _load(tmp_path, strict=False) is None


# ---------------------------------------------------------------------------
# get_all_phases
# ---------------------------------------------------------------------------


@pytest.mark.unit
class TestGetAllPhases:
    def test_authored_content_contains_journal_requirement(self):
        requirements = [
            requirement
            for phase in get_all_phases()
            if phase.hands_on_verification
            for requirement in phase.hands_on_verification.requirements
        ]

        assert any(req.slug == "journal-api-implementation" for req in requirements)

    def test_phase2_exposes_single_final_journal_verification(self):
        phase2 = next(phase for phase in get_all_phases() if phase.order == 2)

        assert phase2.hands_on_verification is not None
        assert [
            requirement.slug
            for requirement in phase2.hands_on_verification.requirements
        ] == ["journal-api-implementation"]

    def test_phase4_aws_observability_link_uses_current_adot_guide(self):
        phase4 = next(phase for phase in get_all_phases() if phase.slug == "phase4")
        lesson = next(
            lesson for lesson in phase4.lessons if lesson.slug == "cloud-monitoring"
        )
        guide = "https://aws-otel.github.io/docs/getting-started/x-ray"

        assert lesson.markdown is not None
        assert f"[AWS Distro for OpenTelemetry]({guide})" in lesson.markdown

    def test_empty_directory(self, tmp_path: Path):
        with patch(
            "learn_to_cloud.curriculum.yaml_loader._get_content_dir",
            autospec=True,
            return_value=tmp_path,
        ):
            assert get_all_phases() == ()

    def test_nonexistent_directory(self, tmp_path: Path):
        with patch(
            "learn_to_cloud.curriculum.yaml_loader._get_content_dir",
            autospec=True,
            return_value=tmp_path / "nonexistent",
        ):
            assert get_all_phases() == ()

    def test_ignores_non_phase_dirs(self, tmp_path: Path):
        (tmp_path / "README.md").touch()
        (tmp_path / "not-a-phase").mkdir()
        with patch(
            "learn_to_cloud.curriculum.yaml_loader._get_content_dir",
            autospec=True,
            return_value=tmp_path,
        ):
            assert get_all_phases() == ()


# ---------------------------------------------------------------------------
# validate_content (cross-file validators -- issue #462)
# ---------------------------------------------------------------------------


@pytest.mark.unit
class TestValidateContent:
    def _build_phase(
        self,
        *,
        phase_uuid: str = "00000000-0000-0000-0000-000000000001",
        lessons: list[Lesson] | None = None,
        requirements: list | None = None,
    ):
        return Phase(
            uuid=UUID(phase_uuid),
            name="phase0",
            slug="phase0",
            order=0,
            lessons=lessons
            or [
                Lesson(
                    title="Read",
                    file="p.md",
                    slug="read",
                    study_prompt="Quiz me.",
                )
            ],
            hands_on_verification=(
                PhaseHandsOnVerificationOverview(requirements=requirements)
                if requirements is not None
                else None
            ),
        )

    def test_returns_empty_list_when_no_violations(self):
        phase = self._build_phase()
        with patch(
            "learn_to_cloud.curriculum.yaml_loader.get_all_phases_from_yaml",
            autospec=True,
            return_value=(phase,),
        ):
            assert validate_content() == []

    def test_detects_duplicate_phase_uuid(self):
        phases = (self._build_phase(), self._build_phase())
        errors = validate_content(phases)
        assert any("Duplicate uuid" in e for e in errors)

    @pytest.mark.parametrize(
        ("fence", "expected"),
        [
            ("```prompt-verify", None),
            ("```prompt", "fence 'prompt'"),
            ("```prompt-guess", "fence 'prompt-guess'"),
            ("```prompt verify", "fence 'prompt'"),
        ],
    )
    def test_prompt_fences_need_a_known_kind(self, fence, expected):
        lesson = Lesson(
            title="Page",
            file="p.md",
            slug="page",
            markdown=f"{fence}\nAsk.\n```\n",
            study_prompt="Quiz me.",
        )
        errors = validate_content((self._build_phase(lessons=[lesson]),))
        if expected is None:
            assert errors == []
        else:
            assert any(expected in e and "prompt-clarify" in e for e in errors)

    @pytest.mark.parametrize(
        ("fence", "expected"),
        [
            (
                "```pipeline\ncaption: Ok\nblocks:\n  - label: cut\n    code: x\n",
                None,
            ),
            (
                "```pipeline\nblocks: []\n",
                "'blocks' must be a non-empty list",
            ),
            (
                "```pipeline\nblocks:\n  - text: no label\n",
                "'label'",
            ),
            (
                "```pipeline\nblocks:\n  - label: cut\n",
                "needs 'text', 'code', or 'lines'",
            ),
            (
                "```pipeline\nblocks:\n  - label: cut\n    code: x\n    kind: loud\n",
                "kind 'loud'",
            ),
            (
                "```pipeline\nblocks:\n  - label: cut\n    code: x\n    colour: red\n",
                "unknown key",
            ),
            (
                "```pipeline\n- not: a mapping\n",
                "must be a mapping",
            ),
            (
                "```pipeline\nblocks:\n  - label: cut\n    columns: [ip]\n"
                '    lines:\n      - ["10.0.0.5"]\n',
                None,
            ),
            (
                "```pipeline\nblocks:\n  - label: cut\n    lines:\n"
                '      - ["10.0.0.5"]\n',
                "needs a non-empty 'columns'",
            ),
            (
                "```pipeline\nblocks:\n  - label: cut\n    columns: [ip]\n"
                '    lines:\n      - ["10.0.0.5", "GET"]\n',
                "exactly 1 cell(s)",
            ),
            (
                "```pipeline\nblocks:\n  - label: cut\n    columns: [ip, ip]\n"
                '    lines:\n      - ["1", "2"]\n',
                "must not repeat",
            ),
            (
                "```pipeline\nblocks:\n  - label: cut\n    code: x\n"
                '    columns: [ip]\n    lines:\n      - ["1"]\n',
                "cannot combine 'code' with 'lines'",
            ),
            (
                "```pipeline\nblocks:\n  - label: cut\n    columns: [ip]\n"
                "    lines:\n      - [1]\n",
                "non-string cell",
            ),
        ],
    )
    def test_pipeline_fences_need_a_valid_payload(self, fence, expected):
        lesson = Lesson(
            title="Page",
            file="p.md",
            slug="page",
            markdown=f"{fence}```\n",
            study_prompt="Quiz me.",
        )
        errors = validate_content((self._build_phase(lessons=[lesson]),))
        if expected is None:
            assert errors == []
        else:
            assert any(expected in e and "phase0" in e for e in errors)

    @pytest.mark.parametrize(
        ("second_slug", "expected"),
        [
            ("intro", "duplicate lesson slug 'intro'"),
            ("outro", None),
        ],
    )
    def test_lesson_slugs_must_not_clash(self, second_slug, expected):
        def page(slug: str) -> Lesson:
            return Lesson(
                title="Page", file="p.md", slug=slug, markdown="#", study_prompt="Q"
            )

        phase = self._build_phase(lessons=[page("intro"), page(second_slug)])
        errors = validate_content((phase,))
        if expected is None:
            assert errors == []
        else:
            assert any(expected in e for e in errors)
