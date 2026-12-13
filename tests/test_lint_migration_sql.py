import subprocess
from pathlib import Path

import pytest

from scripts import lint_migration_sql


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=repo,
        check=True,
        capture_output=True,
    )


def test_untracked_new_migration_is_linted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    versions = tmp_path / "versions"
    versions.mkdir()
    (versions / "0001_base.py").write_text("")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "base")
    (versions / "0002_new.py").write_text("")
    monkeypatch.setattr(lint_migration_sql, "REPO_ROOT", tmp_path)

    new = lint_migration_sql._changed_migration_files("HEAD", versions, "A")
    edited = lint_migration_sql._changed_migration_files("HEAD", versions, "MDR")

    assert new == ["versions/0002_new.py"]
    assert edited == []
