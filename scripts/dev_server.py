"""Run or stop this worktree's local API dev server.

Run from the repository root::

    uv run poe dev       # start on 127.0.0.1:8000, or the next free port
    uv run poe dev-stop  # stop the server started from this worktree

Each server runs in its own process group. Its group ID and port are kept in
``.dev-server.json`` so that ``stop`` ends only this worktree's server.
"""

from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

HOST = "127.0.0.1"
FIRST_PORT = 8000
PORT_ATTEMPTS = 20
STATE_FILE = ".dev-server.json"
_STOP_TIMEOUT_SECONDS = 10.0
_ROOT = Path(__file__).resolve().parents[1]


def port_free(port: int) -> bool:
    with socket.socket() as sock:
        # Match uvicorn so sockets in TIME_WAIT do not count as busy.
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((HOST, port))
        except OSError:
            return False
    return True


def pick_port(first: int = FIRST_PORT, attempts: int = PORT_ATTEMPTS) -> int:
    for port in range(first, first + attempts):
        if port_free(port):
            return port
    raise SystemExit(f"No free port in {first}-{first + attempts - 1} on {HOST}.")


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:
        stat = Path(f"/proc/{pid}/stat").read_text()
    except OSError:
        return True
    return stat.rsplit(")", 1)[1].split()[0] != "Z"


def _group_pids(pgid: int, root: Path) -> list[int]:
    """List live processes in ``pgid`` that run from ``root``."""
    proc = Path("/proc")
    if not proc.is_dir():
        return [pgid] if _alive(pgid) else []
    pids = []
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
            cwd = (entry / "cwd").resolve()
        except OSError:
            continue
        if int(fields[2]) == pgid and fields[0] != "Z" and cwd.is_relative_to(root):
            pids.append(int(entry.name))
    return pids


def _worktree_uvicorn_pids(root: Path) -> list[int]:
    """Find uvicorn processes, and their children, running from ``root``."""
    proc = Path("/proc")
    if not proc.is_dir():
        return []
    root = root.resolve()
    parents: dict[int, int] = {}
    matches: set[int] = set()
    for entry in proc.iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        pid = int(entry.name)
        try:
            fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
            parents[pid] = int(fields[1])
            cmdline = (entry / "cmdline").read_bytes().split(b"\0")
            cwd = (entry / "cwd").resolve()
        except OSError:
            continue
        if b"uvicorn" in cmdline and cwd.is_relative_to(root):
            matches.add(pid)
    found = set(matches)
    changed = True
    while changed:
        children = {pid for pid, ppid in parents.items() if ppid in found}
        changed = not children <= found
        found |= children
    return sorted(found)


def _signal(pids: list[int], sig: signal.Signals) -> None:
    for pid in pids:
        try:
            os.kill(pid, sig)
        except (ProcessLookupError, PermissionError):
            pass


def _terminate(pids: list[int]) -> None:
    _signal(pids, signal.SIGTERM)
    deadline = time.monotonic() + _STOP_TIMEOUT_SECONDS
    while time.monotonic() < deadline and any(_alive(pid) for pid in pids):
        time.sleep(0.1)
    _signal([pid for pid in pids if _alive(pid)], signal.SIGKILL)


def _read_state(root: Path) -> dict[str, int] | None:
    try:
        return json.loads((root / STATE_FILE).read_text())
    except (OSError, ValueError):
        return None


def stop(root: Path = _ROOT) -> list[int]:
    """Stop this worktree's dev server and return the PIDs that were signalled."""
    pids: set[int] = set()
    state = _read_state(root)
    if state:
        pids.update(_group_pids(state["pgid"], root.resolve()))
    pids.update(_worktree_uvicorn_pids(root))
    stopped = sorted(pid for pid in pids if _alive(pid))
    if stopped:
        _terminate(stopped)
    (root / STATE_FILE).unlink(missing_ok=True)
    return stopped


def start(root: Path = _ROOT) -> int:
    stopped = stop(root)
    if stopped:
        print(
            "Stopped the previous dev server for this worktree "
            f"({len(stopped)} processes)."
        )
    port = pick_port()
    if port != FIRST_PORT:
        print(f"Port {FIRST_PORT} is busy. Another worktree may be using it.")
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "learn_to_cloud.main:app",
            "--reload",
            "--host",
            HOST,
            "--port",
            str(port),
        ],
        cwd=root,
        start_new_session=True,
    )
    state_path = root / STATE_FILE
    state_path.write_text(json.dumps({"pgid": server.pid, "port": port}) + "\n")
    print(f"Dev server: http://{HOST}:{port}", flush=True)

    def _forward(signum: int, _frame: object) -> None:
        raise SystemExit(128 + signum)

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, _forward)
    try:
        return server.wait()
    finally:
        _terminate(_group_pids(server.pid, root.resolve()))
        server.wait()
        state = _read_state(root)
        if state and state.get("pgid") == server.pid:
            state_path.unlink(missing_ok=True)


def main(argv: list[str]) -> int:
    if argv == ["start"]:
        return start()
    if argv == ["stop"]:
        stopped = stop()
        print(
            f"Stopped {len(stopped)} dev server processes."
            if stopped
            else "No dev server running."
        )
        return 0
    print("Usage: dev_server.py start|stop", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
