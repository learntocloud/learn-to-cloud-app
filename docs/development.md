# Development

## Prerequisites

Development runs directly in WSL or Linux. On Windows, install
[WSL 2](https://learn.microsoft.com/en-us/windows/wsl/install), keep the clone
inside the WSL filesystem, and install Podman inside that distribution.

- Git
- [uv](https://docs.astral.sh/uv/). It installs the required Python 3.13
  runtime.
- [Podman](https://podman.io/) and
  [podman-compose](https://github.com/containers/podman-compose). On Ubuntu,
  run `sudo apt install podman podman-compose`. Under WSL, set
  `systemd=true` under `[boot]` in `/etc/wsl.conf`. Podman uses systemd timers
  for container health checks. Run `bash scripts/check-podman.sh` to check it.
- Node.js 20+ to rebuild CSS and run the full test suite. Run `npm ci` once.

Infrastructure and agent workflows need more tools; see the
[maintainer guide](maintainer-guide.md). The hooks in `.pre-commit-config.yaml`
show which tool each check runs.

## Setup

```bash
bash scripts/setup.sh
```

The script:

1. Keeps an existing `.env`. Otherwise it links the main checkout's `.env` if
   there is one, or copies `.env.example`.
2. Runs `uv sync --locked` and installs the `prek` pre-commit hook.
3. Starts PostgreSQL and the Aspire Dashboard from `compose.yaml` with
   `podman-compose`, skipping any service whose port is already in use.
4. In a development `.env` without `LABS__VERIFICATION_SECRET`, adds the local
   lab token secret.
5. Runs `alembic upgrade head`.

Copilot's `sessionStart` hook runs this script. To retry, run it again.

## Run the API

```bash
uv run poe dev
```

The server listens on `http://127.0.0.1:8000`. If another worktree already uses
port 8000, it takes the next free port and prints the URL. Use `127.0.0.1`, not
`localhost`: GitHub OAuth accepts any port only for loopback IP callbacks. Stop
it with Ctrl+C or `uv run poe dev-stop`. Copilot's `sessionEnd` hook stops the
server started from that worktree.

The API does not start local dependencies. Manage them with
`podman-compose -p learn-to-cloud start` and
`podman-compose -p learn-to-cloud stop`.

The API also runs verification. See
[background verification](architecture.md#background-verification).

| Service | URL |
|---------|-----|
| App | http://127.0.0.1:8000 |
| API docs | http://127.0.0.1:8000/docs (in development or with `WEB_SECURITY__ENABLE_DOCS=true`) |
| PostgreSQL | `127.0.0.1:55432` (user `postgres`, password `postgres`) |
| Aspire Dashboard | http://127.0.0.1:18888 |

## Shared database

All worktrees share one Compose project, `learn-to-cloud`, and one database
volume, `learn-to-cloud_postgres_data`. Do not remove it. Podman cannot use
volumes from Docker or WSL containers. To keep old data, export it with
`pg_dump` before you switch.

## CSS

The repository commits `static/css/styles.css` so the API runs without Node.
After you change Tailwind classes or `input.css`, rebuild it:

```bash
uv run poe css
```

The production image rebuilds the file during the Docker build.

## Checks

```bash
uv run poe check
```

Run it before you open a pull request. It also checks untracked files.
`uv run poe --help` lists the other tasks.

## Dog-food runs

Before a dog-food run, `uv run poe dogfood-preflight` checks the local
environment and creates the local dog-food user. Set `DOGFOOD_GITHUB_USERNAME`
and `DOGFOOD_GITHUB_ID` to use a different GitHub account.
