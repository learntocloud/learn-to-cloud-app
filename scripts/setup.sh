#!/usr/bin/env bash
set -eu

cd "$(dirname "$0")/.."

if [ ! -e .env ] && [ ! -L .env ]; then
    common_dir=$(git rev-parse --path-format=absolute --git-common-dir)
    shared_env="$(dirname "$common_dir")/.env"
    if [ -f "$shared_env" ]; then
        ln -s "$shared_env" .env
    else
        cp .env.example .env
    fi
fi

uv sync --locked
uv run --no-sync prek install

port_open() {
    uv run --no-sync python -c "import socket, sys; socket.create_connection(('127.0.0.1', int(sys.argv[1])), 1).close()" "$1" 2>/dev/null
}

services=()
port_open 55432 || services+=(db)
port_open 18888 || services+=(aspire-dashboard)
if (( ${#services[@]} )); then
    podman-compose -p learn-to-cloud up -d "${services[@]}"
fi

# Run the healthcheck directly: a restarted container can still report its old status.
if [[ " ${services[*]} " == *" db "* ]]; then
    for _ in $(seq 60); do
        podman healthcheck run learn-to-cloud_db_1 >/dev/null 2>&1 && break
        sleep 1
    done
    if ! podman healthcheck run learn-to-cloud_db_1 >/dev/null 2>&1; then
        echo "PostgreSQL did not become healthy. Run: podman logs learn-to-cloud_db_1" >&2
        exit 1
    fi
fi

if grep -q '^ENVIRONMENT=development$' .env && ! grep -q '^LABS__VERIFICATION_SECRET=' .env; then
    printf '\n# Local-only lab token secret used by scripts/mint_lab_token.py\nLABS__VERIFICATION_SECRET=local_dev_secret_at_least_32_chars\n' >> .env
fi

uv run --no-sync alembic upgrade head
