"""Reject branches that change both infrastructure and application runtime files.

Infrastructure must merge and deploy before the application code that needs it,
so the two kinds of change ship in separate pull requests.

Run from the repository root::

    uv run python scripts/check_change_scope.py [--base origin/main]
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_RUNTIME_PREFIXES = ("src/",)
_RUNTIME_FILES = {
    "Dockerfile",
    "pyproject.toml",
    "uv.lock",
    "package.json",
    "package-lock.json",
}


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(_ROOT), *args], capture_output=True, text=True
    )


def changed_files(base: str) -> list[str] | None:
    """Return files changed since the merge-base with ``base``, staged or not."""
    merge_base = _git("merge-base", base, "HEAD")
    if merge_base.returncode != 0:
        return None
    diff = _git("diff", "--name-only", merge_base.stdout.strip())
    untracked = _git("ls-files", "--others", "--exclude-standard")
    return sorted({*diff.stdout.split(), *untracked.stdout.split()})


def mixed_scope(paths: list[str]) -> tuple[list[str], list[str]]:
    """Split paths into infrastructure and runtime groups."""
    infra = [p for p in paths if p.startswith("infra/")]
    runtime = [
        p for p in paths if p.startswith(_RUNTIME_PREFIXES) or p in _RUNTIME_FILES
    ]
    return infra, runtime


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="origin/main")
    args = parser.parse_args(argv)

    paths = changed_files(args.base)
    if paths is None:
        if os.environ.get("CI"):
            print(f"CI must fetch {args.base} to check change scope.", file=sys.stderr)
            return 1
        print(f"No {args.base} to compare; skipping change-scope check.")
        return 0

    infra, runtime = mixed_scope(paths)
    if infra and runtime:
        print(
            "This branch changes both infrastructure and application runtime files."
            " Ship infra/** in its own PR first, then the application change after"
            " deploy.yml succeeds.",
            f"  infra: {', '.join(infra[:5])}",
            f"  runtime: {', '.join(runtime[:5])}",
            sep="\n",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
