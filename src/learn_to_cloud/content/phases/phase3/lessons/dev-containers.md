The Journal API needs a PostgreSQL server. I do not install PostgreSQL on my
computer. I run it in Docker, and I let VS Code open my project inside a
container next to it. The Journal Starter works this way, so in this lesson
you build a small copy of its setup for a notes database. You use this
`notes-db` project for the next three lessons.

An image is a read-only package that holds a program and everything it needs.
A container is a running copy of an image. Phase 5 covers containers in depth.

## Install Docker

- **Windows with WSL:** Install
  [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/)
  with the WSL 2 engine. Turn on
  [WSL integration](https://docs.docker.com/desktop/features/wsl/) for Ubuntu.
  Do not also install Docker Engine inside Ubuntu.
- **macOS:** Install [Docker Desktop](https://docs.docker.com/desktop/).
- **Native Ubuntu:** Install
  [Docker Engine](https://docs.docker.com/engine/install/ubuntu/), then do the
  [post-install steps](https://docs.docker.com/engine/install/linux-postinstall/).

Also install the **Dev Containers** extension
(`ms-vscode-remote.remote-containers`) in VS Code.

## One container with docker run

Start a throwaway PostgreSQL server:

```bash
docker run -d --name pg-quick -e POSTGRES_PASSWORD=postgres -p 127.0.0.1:5432:5432 postgres:18
```

Wait about five seconds. Then ask it who you are:

```bash
docker exec pg-quick psql -U postgres -c 'SELECT current_user, current_database();'
```

```output
 current_user | current_database
--------------+------------------
 postgres     | postgres
(1 row)
```

`-d` runs it in the background. `-e` sets an environment variable. Without
`POSTGRES_PASSWORD`, the image refuses to start. `-p HOST_IP:HOST_PORT:CONTAINER_PORT`
publishes the port. `127.0.0.1` keeps it reachable only from your computer.
`docker exec` runs `psql` inside the container, so you do not need it
installed. Remove the container with `docker rm -f pg-quick`.

A long `docker run` line is hard to share. Docker Compose puts the same
settings in a file.

## Write the Compose file

Create the project:

```bash
mkdir -p ~/notes-db/.devcontainer ~/notes-db/db
cd ~/notes-db
code .
```

Create `.env` with the settings the database reads:

```text
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=notes
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/notes
```

Create `db/setup.sql`:

```sql
CREATE TABLE IF NOT EXISTS notes (
    id varchar PRIMARY KEY,
    data jsonb NOT NULL,
    created_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL
);

INSERT INTO notes (id, data, created_at, updated_at)
VALUES ('welcome', '{"title": "Welcome", "body": "Created by setup.sql"}', now(), now());
```

Create `.devcontainer/docker-compose.yml`:

```yaml
services:
  devcontainer:
    image: mcr.microsoft.com/devcontainers/python:3-3.14-bookworm
    depends_on:
      postgres:
        condition: service_healthy
    volumes:
      - ..:/workspaces/notes-db:cached
    command: sleep infinity
  postgres:
    image: postgres:18
    container_name: notes-db-postgres
    ports:
      - "127.0.0.1:5432:5432"
    env_file: ["../.env"]
    volumes:
      - notes_data:/var/lib/postgresql
      - ../db/setup.sql:/docker-entrypoint-initdb.d/setup.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U \"$${POSTGRES_USER}\" -d \"$${POSTGRES_DB}\""]
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  notes_data:
```

| Key | What it does |
| --- | --- |
| `services` | One entry per container. `devcontainer` is where your code runs. |
| `image` | The image and tag. The tag pins the version. |
| `command: sleep infinity` | Keeps the dev container running so VS Code can attach. |
| `container_name` | A fixed name you can type in `docker exec`. |
| `env_file` | Loads `.env`. The image reads the three `POSTGRES_` values. |
| `volumes` | `notes_data:` is a named volume for the data. PostgreSQL 18 and later images store data under `/var/lib/postgresql`. Older guides mount `/var/lib/postgresql/data`, which does not work with these images. `../db/setup.sql:` mounts a file from your project. Paths are relative to the Compose file. |
| `healthcheck` | Runs `pg_isready` until the server accepts connections. `$$` passes a literal `$` to the shell. |
| `depends_on` with `service_healthy` | Starts `devcontainer` only after the check passes. |

## Open the dev container

Create `.devcontainer/devcontainer.json`:

```json
{
  "name": "Notes DB",
  "dockerComposeFile": ["docker-compose.yml"],
  "service": "devcontainer",
  "workspaceFolder": "/workspaces/notes-db",
  "features": {
    "ghcr.io/va-h/devcontainers-features/uv": {}
  },
  "customizations": {
    "vscode": {
      "extensions": ["ms-python.python", "ms-ossdata.vscode-pgsql"]
    }
  }
}
```

`service` names the container VS Code attaches to. `features` installs `uv`
into it. `extensions` installs VS Code extensions inside the container.

The starter's `devcontainer.json` uses four more things:

| Item | What it does |
| --- | --- |
| `"runServices": ["postgres"]` | Lists the other Compose services to start with the dev container. Without it, VS Code starts all of them. |
| `"forwardPorts": [8000]` | Forwards port 8000 from the dev container to your computer, so `http://localhost:8000` reaches the API you run inside. |
| `portsAttributes` | Sets options per port. The starter labels 8000 as `FastAPI` in the **Ports** view. |
| `devcontainer-lock.json` | A file next to `devcontainer.json`. It records the exact version and SHA-256 digest of each feature, so a rebuild installs the same feature code. Commit it, like `uv.lock`. |

When you close the window, VS Code stops the Compose services. The data stays
in the volume.

Stop anything else on port 5432 first. Open the Command Palette with
`Ctrl+Shift+P` and run **Dev Containers: Reopen in Container**. The first build
takes a few minutes. The bottom-left corner then shows
**Dev Container: Notes DB**. After you change these files, run
**Dev Containers: Rebuild Container**.

From an Ubuntu terminal outside VS Code, check the data:

```bash
docker exec notes-db-postgres psql -U postgres -d notes -c 'SELECT id, data FROM notes;'
```

```output
   id    |                         data
---------+------------------------------------------------------
 welcome | {"body": "Created by setup.sql", "title": "Welcome"}
(1 row)
```

## Init scripts run only once

The image runs files in `/docker-entrypoint-initdb.d` only when the data
volume is empty. Rebuilding the container keeps the volume, so a changed
`setup.sql` does nothing. `docker logs notes-db-postgres` shows:

```output
PostgreSQL Database directory appears to contain a database; Skipping initialization
```

To start over, close the VS Code window. Then, in `~/notes-db`, delete the
containers and the volume. VS Code names the Compose project
`notes-db_devcontainer`:

```bash
docker compose -p notes-db_devcontainer -f .devcontainer/docker-compose.yml down -v
```

> [!WARNING]
> `down -v` deletes every row in the database. Use it only for practice data.

## postgres or localhost

Compose puts both containers on one network. Each service is reachable by its
name. Open a terminal in VS Code, which now runs inside the dev container:

```bash
getent hosts postgres
```

```output
172.21.0.2      postgres
```

Your address differs. The host name depends on where the program runs:

| Program runs in | Host in the URL |
| --- | --- |
| The dev container | `postgres` |
| Your Ubuntu terminal outside the container | `localhost` |

Inside the dev container, `localhost` is the dev container itself, and no
database listens there. That is why `DATABASE_URL` in `.env` uses
`@postgres:5432`.

## Find this in the starter

- `.devcontainer/docker-compose.yml` has the same two services, the
  `service_healthy` condition, the `pg_isready` healthcheck, and the
  `postgres_data` volume. Its port line is `"5432:5432"`, without `127.0.0.1`.
- `.devcontainer/devcontainer.json` sets `dockerComposeFile`,
  `"service": "devcontainer"`, the `uv` feature, `runServices`, and
  `forwardPorts` for port 8000.
- `.devcontainer/devcontainer-lock.json` pins the `uv` feature to version
  `1.1.4` with a `sha256:` digest.
- `database_setup.sql` creates the `entries` table, and the Compose file mounts
  it into `/docker-entrypoint-initdb.d`.
- `.env-sample` sets `POSTGRES_DB=career_journal` and a `DATABASE_URL` with the
  host `postgres`.

Once **Dev Container: Notes DB** appears in VS Code, `docker exec`
returns the `welcome` row, and `getent hosts postgres` resolves inside
the container, keep the dev container open. In the next lesson, you will
connect VS Code's PostgreSQL extension to `postgres` and write SQL
queries against this database.

Want more detail? VS Code's
[Dev Containers guide](https://code.visualstudio.com/docs/devcontainers/containers)
covers every setting used here.
