#!/usr/bin/env bash
#
# Podman preflight check for local development.
#
# Run this script to confirm that scripts/setup.sh can start the services in compose.yaml.
#
# Usage: scripts/check-podman.sh
#
# Exit codes:
#   0  Podman and podman-compose are available.
#   1  Podman is not ready (see the printed guidance to fix it).
set -uo pipefail

fail() {
    echo "❌ $1"
    echo
    echo "Install Podman with 'sudo apt install podman podman-compose'."
    echo "Under WSL, set systemd=true under [boot] in /etc/wsl.conf."
    exit 1
}

if ! command -v podman >/dev/null 2>&1; then
    fail "The 'podman' command was not found on the PATH."
fi

if ! command -v podman-compose >/dev/null 2>&1; then
    fail "The 'podman-compose' command was not found on the PATH."
fi

if ! podman info >/dev/null 2>&1; then
    fail "'podman info' failed, so Podman cannot run containers."
fi

echo "✅ Podman is available."
echo "   podman:         $(podman version --format '{{.Client.Version}}' 2>/dev/null)"
echo "   podman-compose: $(podman-compose version 2>/dev/null | sed -n 's/^podman-compose version //p')"
echo "   containers:     $(podman ps --format '{{.Names}}' 2>/dev/null | wc -l | tr -d ' ') running"
