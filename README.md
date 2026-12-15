# Learn to Cloud App

A web application for tracking your progress through the [Learn to Cloud](https://learntocloud.guide) guide.

## Features

- All 8 phases of the Learn to Cloud curriculum, with in-app lessons
- A collection of copyable AI prompts linked to their curriculum lessons
- Progress tracking for lesson steps and hands-on projects
- Sign-in with GitHub
- Progress shown on the home page
- Automatic verification of hands-on project submissions, run in the background
  inside the API

## Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | Python 3.13+, FastAPI, SQLAlchemy (async), PostgreSQL |
| **Verification** | Sequential API background worker |
| **Frontend** | HTMX, Jinja2 templates, Alpine.js, Tailwind CSS v4 |
| **Auth** | GitHub OAuth (Authlib) |
| **Infra** | Azure Container Apps, Azure PostgreSQL, Terraform |
| **CI/CD** | GitHub Actions |

GitHub sign-in creates a session that is stored in PostgreSQL and can be
revoked.

## Quick Start

### WSL / Linux Setup

Development runs directly in WSL or Linux. On Windows, install
[WSL 2](https://learn.microsoft.com/en-us/windows/wsl/install), keep the clone
inside the WSL filesystem, and install Podman inside that distribution.

#### Prerequisites

- Git
- [uv](https://docs.astral.sh/uv/)
- [Podman](https://podman.io/) and
  [podman-compose](https://github.com/containers/podman-compose). On Ubuntu,
  run `sudo apt install podman podman-compose`. Under WSL, set
  `systemd=true` under `[boot]` in `/etc/wsl.conf`. Podman uses systemd timers
  for container health checks.
- Node.js 20+ for the full test suite (not required just to start the API)

Run `bash scripts/check-podman.sh` to check Podman.

`uv` installs the required Python 3.13 runtime. Frontend, verification,
infrastructure, and agent workflows need additional optional tools. The hooks
in `.pre-commit-config.yaml` show which tool each check runs.

#### Local Development

**1. Start local dependencies**

```bash
bash scripts/setup.sh
```

The script uses `podman-compose` to start PostgreSQL and the Aspire Dashboard
from `compose.yaml`. The script also does the Python setup and migrations in
step 2. Step 2 shows these commands for reference.

**2. Install Python dependencies**

Install the app and its development tools into a virtual environment:

```bash
uv sync --locked
uv run prek install   # Run checks on staged files at each commit
cp .env.example .env  # Create environment config (edit if needed)
```

Run database migrations:

```bash
uv run alembic upgrade head
```

Start the API:

```bash
uv run poe dev
```

The server listens on `http://127.0.0.1:8000`. If another worktree already uses port 8000, it takes the next free port and prints the URL. Use `127.0.0.1`, not `localhost`: GitHub OAuth accepts any port only for loopback IP callbacks. Stop it with Ctrl+C or `uv run poe dev-stop`.

The API starts verification automatically: one sequential background loop per
API process atomically claims attempts from PostgreSQL. No separate host,
external queue, or verification job is required. Attempts have an execution
timeout and overdue cleanup, with no workflow retries or checkpoints.

**Notes:**
- The API does not start local dependencies for you. Run `bash scripts/setup.sh` first.
- Manage dependencies with `podman-compose -p learn-to-cloud start` / `podman-compose -p learn-to-cloud stop`.
- Copilot's `sessionEnd` hook runs `scripts/dev_server.py stop`. It stops the dev server started from that worktree, so the port is free for other sessions.
- Copilot's `sessionStart` hook runs `bash scripts/setup.sh`. To retry, select **Run > Setup** in the app or run the command in a terminal.
- Setup preserves an existing `.env`. Otherwise, it links the main checkout's `.env` if available or copies `.env.example` into the worktree. It runs `uv sync --locked`, installs the `prek` pre-commit hook, and starts PostgreSQL (55432) and the Aspire Dashboard (18888) only if their respective ports are free. Then it runs `alembic upgrade head`. In a development `.env` without `LABS__VERIFICATION_SECRET`, it adds the local lab token secret.
- All worktrees share one Compose project, `learn-to-cloud`, and one database volume, `learn-to-cloud_postgres_data`. Do not remove it. Podman cannot use data from Docker or WSL containers volumes. To keep old data, export it with `pg_dump` before you switch.
- Before a dog-food run, `uv run poe dogfood-preflight` checks the local environment and creates the local dog-food user. Set `DOGFOOD_GITHUB_USERNAME` and `DOGFOOD_GITHUB_ID` to use a GitHub account other than the default.

| Service | URL |
|---------|-----|
| App | http://127.0.0.1:8000 |
| API Docs | http://127.0.0.1:8000/docs (enabled in development or with `WEB_SECURITY__ENABLE_DOCS=true`) |
| PostgreSQL | `127.0.0.1:55432` (user: `postgres`, password: `postgres`) |
| Aspire Dashboard | http://127.0.0.1:18888 |

## Project Structure

```
├── src/
│   └── learn_to_cloud/   # FastAPI app (serves HTML + JSON API)
│       ├── main.py       # App entry point
│       ├── routes/       # API + page endpoints
│       ├── services/     # Business logic
│       ├── core/         # Config, auth, database, telemetry
│       ├── repositories/ # Database access
│       ├── verification/ # Verification checks and engine
│       ├── content/      # Curriculum YAML and compiled JSON
│       ├── migrations/   # Alembic migrations (shipped in the package)
│       ├── templates/    # Jinja2 templates (HTMX)
│       └── static/       # CSS, JS, images
├── tests/                # pytest suite
├── scripts/              # Dev and operator scripts
├── docs/                 # Contributor docs
├── infra/                # Terraform (Azure)
├── Dockerfile            # API runtime image (also runs migrations)
├── pyproject.toml        # Dependencies, tool config, poe tasks
└── .github/
    ├── workflows/        # CI/CD
    ├── copilot-instructions.md # Copilot custom instructions
    ├── agents/           # Copilot custom agents
    ├── hooks/            # Copilot session hooks
    └── skills/           # Copilot agent skills
```

## Contributing

Run `uv run poe check` before you open a pull request. It also checks
untracked files. `uv run poe --help` lists the other development tasks.

Read [Architecture](docs/architecture.md) before you change package
boundaries or verification. Read [Database migrations](docs/migrations.md)
before you change the schema.
Read [Telemetry](docs/telemetry.md) before you change logs, metrics, or
alerts.

## Deployment

CI runs on pull requests. Pushes to `main` that change infrastructure,
application runtime files, or the deploy workflow run `deploy.yml`, one ordered
pipeline that runs a single deploy at a time:

1. Plans Terraform and applies it when there are changes.
2. Releases the API when application files (`src/`, `Dockerfile`, dependency
   manifests) differ from the commit production currently runs. It builds and
   pushes one API image, runs migrations in that image, and updates the API.
   The build fails if the installed package fails its runtime check.
3. Verifies that the latest revision runs the expected image, is healthy, and
   returns 200 from `/ready`.
4. Tags the verified image as `api:latest`. Terraform uses that tag only when
   it creates or recreates a container resource.

Each run releases the latest `main`, not just the commit that triggered it, so
a run that waited behind another deploy cannot roll production back. Tests and
documentation do not deploy.

Ship infrastructure and application changes as separate pull requests,
infrastructure first, so either can be reverted on its own.

A manual **Deploy** run redeploys the current `main`; select `force_rebuild` to
rebuild the API without cache.

After a failed deployment, fix and rerun it before shipping another release. Do
not use an old workflow run as an image-only rollback.

## License

MIT License. See [LICENSE](LICENSE).
