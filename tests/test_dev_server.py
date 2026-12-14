"""The dev server script must pick a free port and stop only this worktree's server."""

import importlib.util
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[1] / "scripts" / "dev_server.py"
_SPEC = importlib.util.spec_from_file_location("dev_server", _PATH)
assert _SPEC is not None and _SPEC.loader is not None
dev_server = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(dev_server)

_SLEEPER = [sys.executable, "-c", "import time; time.sleep(60)"]


def _wait_exit(proc: subprocess.Popen[bytes]) -> int | None:
    try:
        return proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        return None


@pytest.mark.unit
def test_pick_port_skips_busy_port():
    with socket.socket() as busy:
        busy.bind((dev_server.HOST, 0))
        busy.listen()
        port = busy.getsockname()[1]
        assert dev_server.pick_port(port, 5) != port


@pytest.mark.unit
@pytest.mark.skipif(not Path("/proc").is_dir(), reason="requires /proc")
def test_stop_ends_recorded_process_group(tmp_path):
    leader = subprocess.Popen(
        [
            sys.executable,
            "-c",
            f"import subprocess, sys; subprocess.Popen({_SLEEPER!r}); import time; time.sleep(60)",
        ],
        cwd=tmp_path,
        start_new_session=True,
    )
    deadline = time.monotonic() + 10
    while len(dev_server._group_pids(leader.pid, tmp_path)) < 2:
        assert time.monotonic() < deadline
        time.sleep(0.1)
    (tmp_path / dev_server.STATE_FILE).write_text(
        json.dumps({"pgid": leader.pid, "port": 8000})
    )

    stopped = dev_server.stop(tmp_path)

    assert len(stopped) == 2
    assert _wait_exit(leader) is not None
    assert dev_server._group_pids(leader.pid, tmp_path) == []
    assert not (tmp_path / dev_server.STATE_FILE).exists()


@pytest.mark.unit
@pytest.mark.skipif(not Path("/proc").is_dir(), reason="requires /proc")
def test_stop_ignores_stale_group_from_another_directory(tmp_path):
    worktree = tmp_path / "worktree"
    other = tmp_path / "other"
    worktree.mkdir()
    other.mkdir()
    unrelated = subprocess.Popen(_SLEEPER, cwd=other, start_new_session=True)
    try:
        (worktree / dev_server.STATE_FILE).write_text(
            json.dumps({"pgid": unrelated.pid, "port": 8000})
        )

        assert dev_server.stop(worktree) == []
        assert unrelated.poll() is None
    finally:
        unrelated.kill()
        unrelated.wait()
