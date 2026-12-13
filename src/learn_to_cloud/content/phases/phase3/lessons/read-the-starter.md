You have now met every idea the Journal Starter uses. Before you change a
line, read the whole project once, in the order a request moves through it.
Real cloud work starts this way. You join a team, clone a repository you did
not write, and learn it by reading and running it.

In this lesson, you set up the starter, tour every file, and run the tests to
see what is unfinished. You do not solve any TODO here. The starter's `docs/`
chapters walk you through each one.

## Fork, clone, and open the container

The starter's own setup chapter, `docs/02-project-setup.md`, has every click.
The short version:

1. On GitHub, fork `learntocloud/journal-starter`. In your fork's **Actions**
   tab, enable workflows if GitHub asks.
2. Clone your fork on your host machine and open it in VS Code:

   ```bash
   git clone https://github.com/YOUR_USERNAME/journal-starter.git
   cd journal-starter
   code .
   ```

3. Copy the sample settings, and check that Git ignores the copy:

   ```bash
   cp .env-sample .env
   git check-ignore .env
   ```

   ```text
   .env
   ```

4. Stop the `notes-db` practice stack from PostgreSQL with Docker, Compose,
   and Dev Containers. Its database publishes host port 5432, and the
   starter's database needs the same port. Close the `notes-db` VS Code
   window, then run this on your host:

   ```bash
   cd ~/notes-db
   docker compose -p notes-db_devcontainer -f .devcontainer/docker-compose.yml down
   ```

   Do not add `-v`. Without it, `down` removes the containers and keeps the
   `notes_data` volume, so your practice notes are still there the next time
   you open that project. Check that nothing else holds the port:

   ```bash
   docker ps --filter publish=5432
   ```

   The output shows only the header line.
5. Open the Command Palette with `Ctrl+Shift+P` (`Cmd+Shift+P` on macOS) and
   select **Dev Containers: Reopen in Container**. The first build takes a few
   minutes. When it is done, the bottom-left corner shows
   **Dev Container: Journal Starter**.

Open a terminal in VS Code. It now runs inside the container. Install the
dependencies:

```bash
uv sync
```

## Tour the files in request order

Open each file as you read its row. The last column names the lesson that
taught what you will see.

| File | What it does | Lesson |
| --- | --- | --- |
| `pyproject.toml` | Lists runtime and dev dependencies, and configures Ruff and Pyright. | Modules, packages, and imports |
| `.devcontainer/docker-compose.yml` | Runs your dev container next to a `postgres:15` service with a health check and a data volume. | PostgreSQL with Docker, Compose, and Dev Containers |
| `.devcontainer/devcontainer.json` | Tells VS Code which service to open and which port to forward. | PostgreSQL with Docker, Compose, and Dev Containers |
| `database_setup.sql` | Creates the `entries` table with a `data JSONB` column. Postgres runs it once, on an empty volume. | SQL basics in VS Code, JSON in PostgreSQL with JSONB |
| `.env-sample` and `api/config.py` | Define the settings, validate them, and hide the key with `SecretStr`. | Configuration and secrets |
| `api/main.py` | Builds the app, opens the database in `lifespan`, stores it on `app.state`, and includes the router. | Async, context managers, and lifespan |
| `api/logging_config.py` | Will configure logging for the whole app. | Logging |
| `api/routers/journal_router.py` | Declares every endpoint and turns failures into status codes. | FastAPI first steps, routers, and path parameters, Dependency injection, Handling errors |
| `api/models/entry.py` | Defines the request, response, and analysis shapes. | Request bodies and Pydantic validation, Type hints |
| `api/services/entry_service.py` | Builds entries, adds IDs and timestamps, and logs what happened. | Routers, services, and repositories |
| `api/repositories/interface_repository.py` | Declares `DatabaseInterface`, the methods any database must provide. | Abstract base classes and interfaces |
| `api/repositories/postgres_repository.py` | Implements that interface with an asyncpg pool and `$1` queries. | Query PostgreSQL from Python with asyncpg |
| `api/services/llm_service.py` | Builds the `AsyncOpenAI` client and will call the model. | Call a model with the Responses API, Structured output |
| `tests/conftest.py` | Shares fixtures, and swaps in the test database with `dependency_overrides`. | Testing with pytest, Dependency injection |

Now follow one request by hand. Open each file as you read:

1. `POST /entries` arrives at `create_entry` in the router.
2. FastAPI validates the body as `EntryCreate` and calls `get_entry_service`,
   which calls `get_database` to read `app.state.database`.
3. `EntryService.create_entry` adds a UUID and two timestamps, logs, and calls
   the repository.
4. `PostgresDB.create_entry` runs `INSERT ... RETURNING *` and turns the row
   back into an `Entry` with `_entry_from_row`.
5. The router wraps it in `EntryCreatedResponse` and returns `201`.

If you can explain each step, you can read the rest of the project.

## Run the tests

Run the starter's own safety net first. The `exercise` marker labels tests for
work you have not done yet, and `-m 'not exercise'` leaves them out:

```bash
uv run pytest -m 'not exercise'
```

The last line looks like this. Your time will differ:

```text
262 passed, 118 deselected in 23.03s
```

Every one of those must keep passing while you work. Now run everything:

```bash
uv run pytest
```

```text
99 failed, 281 passed in 31.15s
```

The counts can change as the starter is updated. Some exercise tests already
pass. They guard behavior your changes must keep. Pick one failing group and
read why it fails:

```bash
uv run pytest tests/test_api.py::TestGetSingleEntry --tb=line
```

Among the output, you see these lines:

```text
E   assert 501 == 200
     +  where 501 = <Response [501 Not Implemented]>.status_code
E   assert 501 == 404
     +  where 501 = <Response [501 Not Implemented]>.status_code
```

The test expected `200` and `404`. The endpoint still raises `501 Not
Implemented`. That gap is your first task. Read a failing test before you
read its TODO. The test tells you exactly what "done" means.

## Map each TODO to its chapter

Search the project for the word `TODO` in VS Code with `Ctrl+Shift+F`
(`Cmd+Shift+F` on macOS). Each TODO belongs to one chapter in `docs/` and one
group of tests:

| TODO | Where | Tests that fail now | Chapter | PR label |
| --- | --- | --- | --- | --- |
| Add a cloud CLI | `.devcontainer/devcontainer.json` | None. You run the CLI with `--version`. | `docs/02-project-setup.md` | `task:setup` |
| Return one entry | `get_entry` in `api/routers/journal_router.py` | `tests/test_api.py::TestGetSingleEntry` | `docs/04-get-entry.md` | `task:get-entry` |
| Delete one entry | `delete_entry` in `api/routers/journal_router.py` | `tests/test_api.py::TestDeleteEntry` | `docs/05-delete-entry.md` | `task:delete-entry` |
| Validate input and wire partial updates | `EntryText` in `api/models/entry.py`, `update_entry` in the router | `TestEntryCreateValidation` and `TestEntryUpdateModel` in `tests/test_models.py`, `TestCreateEntry` and `TestUpdateEntry` in `tests/test_api.py` | `docs/06-input-validation.md` | `task:validation` |
| Configure logging and log startup and shutdown | `configure_logging` in `api/logging_config.py`, `lifespan` in `api/main.py` | `tests/test_logging.py` | `docs/07-logging.md` | `task:logging` |
| Analyze an entry with AI | `analyze_journal_entry` in `api/services/llm_service.py` | `tests/test_llm_service.py::TestAnalysisImplementation` | `docs/08-ai-setup.md`, `docs/09-ai-analysis.md` | `task:analysis` |

Each chapter's pull request runs its own tests plus every earlier chapter's,
so do the chapters in order. To run the same selection on your machine:

```bash
uv run python -m scripts.ci_tests --task get-entry
```

> [!WARNING]
> Do not edit a test to make it pass. The tests are the specification. If a
> test fails, change your code.

## Find this in the starter

- `README.md` lists the ten chapters in order and links each one in `docs/`.
- `pytest.ini` declares the `exercise` and `no_db` markers and sets `asyncio_mode = auto`.
- `scripts/ci_tests.py` has `TASK_TESTS`, which maps each task label to the test groups in the table above.
- `docs/reference/testing-and-ci.md` explains the labels, the cumulative checks, and why the tests need a database name that ends in `_test`.

You are done when your fork is open in the dev container,
`uv run pytest -m 'not exercise'` passes, the full run shows the expected
failures, and you can name the file, the tests, and the chapter for every
TODO without opening this page.

The capstone repository is [learntocloud/journal-starter](https://github.com/learntocloud/journal-starter).
