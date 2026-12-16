"""YAML-backed curriculum loader (authoring source of truth).

This module loads the curriculum tree from the authored YAML files.
Runtime reads in the API go through the packaged curriculum catalog
(``catalog.py``) via the public ``reads`` module. The
YAML loader is authoritative for the deterministic artifact compiler
(``compiler.py``) and the strict cross-file validators run in CI.

Do not import from this module in request-serving code paths. Use
``learn_to_cloud.curriculum.reads`` (catalog-backed, in-memory)
instead.
"""

from __future__ import annotations

import logging
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from learn_to_cloud.core.config import get_worker_settings
from learn_to_cloud.curriculum.legacy_urls import is_retired_module_slug
from learn_to_cloud.curriculum.prompts import PROMPT_KINDS, invalid_prompt_fences
from learn_to_cloud.schemas.curriculum import Phase
from learn_to_cloud.schemas.requirements import HandsOnRequirementAdapter

logger = logging.getLogger(__name__)


class ContentValidationError(Exception):
    """Raised when content YAML fails structural validation."""


def _validate_lessons_payload(lessons: object, phase_slug: str) -> None:
    """Validate that lesson slugs exist only on file lessons and are unique."""
    if not isinstance(lessons, list):
        raise ContentValidationError(f"phase '{phase_slug}': lessons must be a list")

    seen_slugs: set[str] = set()
    for lesson in lessons:
        if not isinstance(lesson, dict):
            raise ContentValidationError(
                f"phase '{phase_slug}': each lesson must be a mapping"
            )
        if "markdown" in lesson:
            raise ContentValidationError(
                f"phase '{phase_slug}': markdown is generated, not authored"
            )
        slug = lesson.get("slug")
        if "file" not in lesson:
            if slug is not None:
                raise ContentValidationError(
                    f"phase '{phase_slug}': lesson slug requires a file"
                )
            continue
        if not isinstance(slug, str) or not re.fullmatch(
            r"[a-z0-9]+(?:-[a-z0-9]+)*", slug
        ):
            raise ContentValidationError(
                f"phase '{phase_slug}': invalid lesson slug {slug!r}"
            )
        if slug == "verification":
            raise ContentValidationError(
                f"phase '{phase_slug}': lesson slug 'verification' is reserved"
            )
        if slug in seen_slugs:
            raise ContentValidationError(
                f"phase '{phase_slug}': duplicate lesson slug '{slug}'"
            )
        seen_slugs.add(slug)


def _read_lesson_markdown(phase_file: Path, file: object) -> str:
    """Read one lesson's Markdown file, relative to its phase directory."""
    if not isinstance(file, str) or not file.strip():
        raise ContentValidationError(f"{phase_file}: file must be a non-empty path")
    path = Path(file)
    if path.is_absolute() or path.suffix.lower() != ".md":
        raise ContentValidationError(f"{phase_file}: invalid lesson file {file!r}")
    phase_dir = phase_file.parent.resolve()
    resolved = (phase_dir / path).resolve()
    if not resolved.is_relative_to(phase_dir):
        raise ContentValidationError(f"{phase_file}: lesson file escapes its phase")
    try:
        markdown = resolved.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ContentValidationError(
            f"{phase_file}: cannot read lesson file {file!r}: {exc}"
        ) from exc
    if not markdown.strip():
        raise ContentValidationError(f"{phase_file}: lesson file {file!r} is empty")
    return markdown


def _get_content_dir() -> Path:
    """Get the content directory from settings.

    Lazily accessed to avoid module-level settings initialization.
    """
    return get_worker_settings().content.dir_path


def get_content_root_dir() -> Path:
    """Get the ``content/`` directory (parent of ``phases/``).

    Used by the deterministic artifact compiler to locate
    ``curriculum.meta.yaml`` and to write the compiled
    ``curriculum.json`` next to ``phases/`` and ``schemas/``.
    """
    return _get_content_dir().parent


def _build_requirement(req_file: Path) -> Any:
    """Parse and validate one requirement YAML file into a typed requirement."""
    with open(req_file, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ContentValidationError(
            f"requirement {req_file.name} must be a YAML mapping"
        )
    file_stem = req_file.stem
    yaml_slug = str(data.get("slug", "")).strip()
    if yaml_slug != file_stem:
        raise ContentValidationError(
            f"requirement {req_file.name}: slug '{yaml_slug}' does not "
            f"match filename stem '{file_stem}'"
        )
    return HandsOnRequirementAdapter.validate_python(data)


def _load_requirement(
    phase_dir: Path, requirement_slug: str, *, strict: bool = False
) -> Any | None:
    """Load a single hands-on requirement from its YAML file.

    Returns one of the typed ``HandsOnRequirement`` subclasses (resolved
    via the discriminated union). In tolerant mode (the default),
    returns ``None`` if the file is missing or fails validation. In
    strict mode, the same conditions raise instead.
    """
    req_file = phase_dir / "requirements" / f"{requirement_slug}.yaml"
    if not req_file.exists():
        if strict:
            raise ContentValidationError(f"missing requirement file: {req_file}")
        return None

    if strict:
        return _build_requirement(req_file)

    try:
        return _build_requirement(req_file)
    except (
        yaml.YAMLError,
        ContentValidationError,
        ValidationError,
        ValueError,
        KeyError,
    ) as exc:
        logger.error(
            "content.requirement.load_failed",
            extra={
                "content.requirement.slug": requirement_slug,
                "error.type": type(exc).__name__,
            },
        )
        return None


def _build_phase(
    phase_slug: str, phase_dir: Path, meta_file: Path, *, strict: bool
) -> Phase:
    """Parse and validate one phase directory into a ``Phase``."""
    with open(meta_file, encoding="utf-8") as f:
        data: dict = yaml.safe_load(f)

    # The phase directory name is authoritative -- the loader injects
    # the slug here rather than trusting any YAML field, so a file
    # accidentally placed in the wrong directory still ends up tagged
    # with that directory's slug.
    data["slug"] = phase_slug

    if "modules" in data:
        raise ContentValidationError(
            f"phase '{phase_slug}': replace 'modules' with a 'lessons' list"
        )
    lessons = data.setdefault("lessons", [])
    _validate_lessons_payload(lessons, phase_slug)
    for lesson in lessons:
        if "file" in lesson:
            lesson["markdown"] = _read_lesson_markdown(meta_file, lesson["file"])

    hov = data.get("hands_on_verification")
    if isinstance(hov, dict):
        if "markdown" in hov:
            raise ContentValidationError(
                f"phase '{phase_slug}': verification markdown is generated, "
                "not authored"
            )
        if "file" in hov:
            hov["markdown"] = _read_lesson_markdown(meta_file, hov["file"])
        requirement_slugs: list[str] = hov.get("requirements", []) or []
        if not all(isinstance(s, str) for s in requirement_slugs):
            raise ContentValidationError(
                f"phase '{phase_slug}' hands_on_verification.requirements "
                "must be a list of slug strings"
            )
        loaded_requirements = [
            r
            for slug in requirement_slugs
            if (r := _load_requirement(phase_dir, slug, strict=strict)) is not None
        ]
        hov["requirement_slugs"] = requirement_slugs
        hov["requirements"] = loaded_requirements

    return Phase.model_validate(data)


def _load_phase(phase_slug: str, *, strict: bool = False) -> Phase | None:
    """Load a single phase from its directory.

    In tolerant mode (the default), a missing ``_phase.yaml`` or any
    validation failure (in this phase, its lessons, or its requirements)
    is logged and skipped. In strict mode, the same failures raise.
    """
    phase_dir = _get_content_dir() / phase_slug
    meta_file = phase_dir / "_phase.yaml"

    if not meta_file.exists():
        if strict:
            raise ContentValidationError(f"missing phase metadata file: {meta_file}")
        return None

    if strict:
        return _build_phase(phase_slug, phase_dir, meta_file, strict=strict)

    try:
        return _build_phase(phase_slug, phase_dir, meta_file, strict=strict)
    except (yaml.YAMLError, ContentValidationError, ValueError, KeyError) as exc:
        logger.error(
            "content.phase.load_failed",
            extra={
                "content.phase.slug": phase_slug,
                "error.type": type(exc).__name__,
            },
        )
        return None


def _discover_phases(*, strict: bool) -> tuple[Phase, ...]:
    """Load every phase directory under the content dir, in directory order."""
    phases: list[Phase] = []
    content_dir = _get_content_dir()
    if not content_dir.exists():
        if strict:
            raise ContentValidationError(
                f"content directory does not exist: {content_dir}"
            )
        return ()

    for phase_dir in sorted(content_dir.iterdir()):
        if phase_dir.is_dir() and phase_dir.name.startswith("phase"):
            phase = _load_phase(phase_dir.name, strict=strict)
            if phase:
                phases.append(phase)

    return tuple(sorted(phases, key=lambda p: p.order))


@lru_cache(maxsize=1)
def get_all_phases_from_yaml() -> tuple[Phase, ...]:
    """Get all phases in order from authored YAML files.

    Results are cached for performance. Dynamically discovers phase
    directories (phase0, phase1, ...). Tolerant of broken individual
    files (logs and skips). Used by authoring tools and validators.
    """
    return _discover_phases(strict=False)


def get_all_phases_from_yaml_strict() -> tuple[Phase, ...]:
    """Get all phases in order, raising on any missing/malformed content.

    Unlike ``get_all_phases_from_yaml``, this never silently skips a
    broken file -- every phase, lesson, and requirement must parse and
    validate cleanly. Used by the deterministic curriculum artifact
    compiler, which must fail the build rather than emit a
    partially-populated artifact. Not cached: it's only invoked from a
    one-shot compile step.
    """
    return _discover_phases(strict=True)


def clear_cache() -> None:
    """Clear the YAML loader cache (useful for testing)."""
    get_all_phases_from_yaml.cache_clear()


# ---------------------------------------------------------------------------
# Cross-file validators (issue #462)
#
# Authoring validation reports cross-file errors from the loaded tree.
# The compiler uses strict loading before running these validators.
# ---------------------------------------------------------------------------


def _collect_uuids(phases: tuple[Phase, ...]) -> list[tuple[str, str]]:
    """Return (uuid_str, locator) tuples for every curriculum entity."""
    items: list[tuple[str, str]] = []
    for phase in phases:
        items.append((str(phase.uuid), f"phase[{phase.slug}]"))
        if phase.hands_on_verification:
            for req in phase.hands_on_verification.requirements:
                items.append(
                    (
                        str(req.uuid),
                        f"phase[{phase.slug}].requirements[{req.slug}]",
                    )
                )
    return items


def _check_uuid_uniqueness(phases: tuple[Phase, ...]) -> list[str]:
    """Return error messages for any duplicate UUIDs."""
    by_uuid: dict[str, list[str]] = {}
    for uuid_str, locator in _collect_uuids(phases):
        by_uuid.setdefault(uuid_str, []).append(locator)

    errors: list[str] = []
    for uuid_str, locators in by_uuid.items():
        if len(locators) > 1:
            errors.append(f"Duplicate uuid {uuid_str} used by: {', '.join(locators)}")
    return errors


def _check_requirement_slugs_resolve(phases: tuple[Phase, ...]) -> list[str]:
    """Return errors for requirement slugs in phase yaml without a loaded file."""
    errors: list[str] = []
    for phase in phases:
        if phase.hands_on_verification is None:
            continue
        declared = phase.hands_on_verification.requirement_slugs
        loaded = phase.hands_on_verification.requirements
        if len(loaded) < len(declared):
            loaded_slugs = {r.slug for r in loaded}
            errors.append(
                f"phase[{phase.slug}] expected {len(declared)} requirements "
                f"but only {len(loaded)} loaded. "
                f"Listed: {declared}. Loaded slugs: {sorted(loaded_slugs)}. "
                "Check for YAML parse errors in the missing requirement files."
            )
    return errors


def _check_requirement_slugs_globally_unique(
    phases: tuple[Phase, ...],
) -> list[str]:
    """Return errors for requirement slugs that collide across the curriculum."""
    by_slug: dict[str, list[str]] = {}
    for phase in phases:
        if phase.hands_on_verification is None:
            continue
        for req in phase.hands_on_verification.requirements:
            by_slug.setdefault(req.slug, []).append(phase.slug)

    errors: list[str] = []
    for req_slug, phase_slugs in by_slug.items():
        if len(phase_slugs) > 1:
            errors.append(
                f"Duplicate requirement slug '{req_slug}' appears in phases: "
                f"{', '.join(phase_slugs)}"
            )
    return errors


def _check_lesson_slugs(phases: tuple[Phase, ...]) -> list[str]:
    """Return errors for lesson slugs that clash within a phase's URL space."""
    errors: list[str] = []
    for phase in phases:
        seen: set[str] = set()
        for lesson in phase.lessons:
            if lesson.slug is None:
                continue
            if lesson.slug in seen:
                errors.append(
                    f"phase[{phase.slug}] duplicate lesson slug '{lesson.slug}'"
                )
            seen.add(lesson.slug)
            if is_retired_module_slug(phase.order, lesson.slug):
                errors.append(
                    f"phase[{phase.slug}] lesson slug '{lesson.slug}' is a "
                    "retired module slug that redirects to the phase page"
                )
    return errors


def _check_phase_order_sequence(phases: tuple[Phase, ...]) -> list[str]:
    """Return errors unless phase orders form a gapless 0..N-1 sequence.

    Phase ``order`` is author-supplied in ``_phase.yaml`` (unlike lesson
    order, it isn't derived from list position), so it can
    drift -- a duplicate or a gap would silently break the ``/phase/{order}``
    URL contract and phase navigation.
    """
    orders = sorted(phase.order for phase in phases)
    expected = list(range(len(phases)))
    if orders == expected:
        return []
    return [
        f"Phase orders must be a gapless 0..{len(phases) - 1} sequence with no "
        f"duplicates; found {orders}"
    ]


def _check_prompt_kinds(phases: tuple[Phase, ...]) -> list[str]:
    """Return errors for lesson prompt fences without a known kind."""
    kinds = ", ".join(f"prompt-{kind}" for kind in PROMPT_KINDS)
    return [
        f"phase[{phase.slug}] lesson '{lesson.slug}' has fence '{tag}'. "
        f"Use one of: {kinds}"
        for phase in phases
        for lesson in phase.lessons
        for tag in invalid_prompt_fences(lesson.markdown)
    ]


def _check_study_prompts(phases: tuple[Phase, ...]) -> list[str]:
    """Return errors for lesson pages without a study prompt."""
    return [
        f"phase[{phase.slug}] lesson '{lesson.slug}' needs a study_prompt"
        for phase in phases
        for lesson in phase.lessons
        if lesson.has_page and not lesson.study_prompt
    ]


def validate_content(phases: tuple[Phase, ...] | None = None) -> list[str]:
    """Run all cross-file validators against the given (or YAML-loaded) content.

    Returns a list of error messages; empty list means no issues. Does
    not raise -- callers (CI scripts and the artifact
    compiler) decide how to handle the result. Pass ``phases`` to
    validate an already-loaded (e.g. strictly-loaded) tree instead of
    re-reading the tolerant cached loader.
    """
    if phases is None:
        phases = get_all_phases_from_yaml()
    errors: list[str] = []
    errors.extend(_check_uuid_uniqueness(phases))
    errors.extend(_check_requirement_slugs_resolve(phases))
    errors.extend(_check_requirement_slugs_globally_unique(phases))
    errors.extend(_check_lesson_slugs(phases))
    errors.extend(_check_phase_order_sequence(phases))
    errors.extend(_check_prompt_kinds(phases))
    errors.extend(_check_study_prompts(phases))
    return errors
