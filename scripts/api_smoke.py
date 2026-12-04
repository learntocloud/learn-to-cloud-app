"""Start a fresh API process and require healthy, ready, and OpenAPI responses.

Run from the repository root::

    uv run python scripts/api_smoke.py

Uses a free loopback port and stops only the process it started.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

_TIMEOUT_SECONDS = 60


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _get(url: str) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except OSError:
        return 0, b""


def _wait_for(
    url: str, deadline: float, server: subprocess.Popen[bytes]
) -> tuple[int, bytes]:
    status, body = 0, b""
    while time.monotonic() < deadline and server.poll() is None:
        status, body = _get(url)
        if status == 200:
            break
        time.sleep(0.5)
    return status, body


def main() -> int:
    port = _free_port()
    base = f"http://127.0.0.1:{port}"
    env = {"ENVIRONMENT": "development", **os.environ, "PYTHONUNBUFFERED": "1"}
    with tempfile.TemporaryFile(mode="w+") as log:
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "learn_to_cloud.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            env=env,
        )
        failures = []
        try:
            deadline = time.monotonic() + _TIMEOUT_SECONDS
            for path in ("/health", "/ready", "/openapi.json"):
                status, body = _wait_for(base + path, deadline, server)
                if status != 200:
                    failures.append(f"{path}: HTTP {status} {body[:200]!r}")
                elif path == "/openapi.json":
                    try:
                        json.loads(body)
                    except ValueError:
                        failures.append("/openapi.json: invalid JSON")
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()

        if failures:
            log.seek(0)
            print("API smoke test failed:", *failures, sep="\n  ", file=sys.stderr)
            print("\n--- API log ---\n" + log.read()[-4000:], file=sys.stderr)
            return 1

    print("API smoke test passed: /health, /ready, /openapi.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
