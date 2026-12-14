"""Run prek on tracked and untracked files and fail if hooks change untracked files.

`prek run --all-files` skips untracked files, and prek detects hook changes with
`git diff`, so it reports "Passed" when a hook rewrites an untracked file.

Run from the repository root::

    uv run python scripts/run_static.py
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]


def _ls_files(*args: str) -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z", "--exclude-standard", *args],
        cwd=_ROOT,
        check=True,
        capture_output=True,
    ).stdout
    return [p for p in out.decode().split("\0") if p]


def _snapshot_untracked() -> dict[str, str]:
    snapshot = {}
    for name in _ls_files("--others"):
        path = _ROOT / name
        if path.is_file():
            snapshot[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return snapshot


def main() -> int:
    before = _snapshot_untracked()
    files = _ls_files("--cached", "--others")
    status = subprocess.run(
        ["prek", "run", "--show-diff-on-failure", "--files", *files], cwd=_ROOT
    ).returncode

    after = _snapshot_untracked()
    changed = sorted(
        p for p in before.keys() | after.keys() if before.get(p) != after.get(p)
    )
    if changed:
        print("\nHooks modified untracked files:", file=sys.stderr)
        for name in changed:
            print(f"  {name}", file=sys.stderr)
        print("Review the changes, then run the checks again.", file=sys.stderr)
        return status or 1
    return status


if __name__ == "__main__":
    sys.exit(main())
