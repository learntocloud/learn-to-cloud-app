"""Compile the authored curriculum YAML into the canonical curriculum.json artifact.

Runs the strict deterministic compiler in ``curriculum/compiler.py`` and
writes ``curriculum.json`` next to ``phases/`` and ``schemas/`` under
``content/``. That file is committed to the repo and packaged as
``learn-to-cloud`` wheel data (see ``pyproject.toml``).

Run from the repository root::

    uv run python scripts/compile_curriculum.py

Pass ``--base REF`` (the prek hook uses ``origin/main``) or
``--previous-artifact PATH`` to also enforce the curriculum_version policy
(must not decrease; may repeat only if content is unchanged) against the
artifact at the branch point. The ``compile-curriculum`` prek hook also
catches drift from the committed copy.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from learn_to_cloud.curriculum.compiler import (
    ContentCompileError,
    compile_and_write,
)

_ARTIFACT = "src/learn_to_cloud/content/curriculum.json"


def _artifact_at_branch_point(base: str) -> Path | None:
    """Write the base branch's artifact to a temp file; skip locally if absent."""
    git = ["git", "-C", str(Path(__file__).resolve().parents[1])]
    merge_base = subprocess.run(
        [*git, "merge-base", base, "HEAD"], capture_output=True, text=True
    )
    if merge_base.returncode != 0:
        if os.environ.get("CI"):
            raise SystemExit(f"CI must fetch {base} to check curriculum_version.")
        print(f"No {base} to compare; skipping curriculum_version check.")
        return None
    prior = subprocess.run(
        [*git, "show", f"{merge_base.stdout.strip()}:{_ARTIFACT}"],
        capture_output=True,
    )
    if prior.returncode != 0:
        print(f"No curriculum.json at {base}; skipping curriculum_version check.")
        return None
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as handle:
        handle.write(prior.stdout)
    return Path(handle.name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--previous-artifact",
        type=Path,
        default=None,
        help="Prior curriculum.json to check the curriculum_version policy against.",
    )
    parser.add_argument(
        "--base",
        default=None,
        help="Git ref whose branch-point artifact is the prior curriculum.json.",
    )
    args = parser.parse_args(argv)

    previous = args.previous_artifact
    fetched = None
    if previous is None and args.base is not None:
        previous = fetched = _artifact_at_branch_point(args.base)

    try:
        path = compile_and_write(previous_artifact_path=previous)
    except ContentCompileError as exc:
        print(f"Curriculum compile failed: {exc}", file=sys.stderr)
        return 1
    finally:
        if fetched is not None:
            fetched.unlink()

    print(f"Curriculum compiled: OK -> {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
