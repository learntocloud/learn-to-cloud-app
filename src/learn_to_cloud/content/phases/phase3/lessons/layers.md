The Journal Starter splits its code into three layers. The router speaks HTTP.
The service holds the rules of the app. The repository talks to the database.
Each layer calls only the one below it. When something breaks, the layers tell
you where to look. When a requirement changes, they tell you which file to
edit.

In this lesson you follow one request, `POST /entries`, from the moment
FastAPI receives it to the row in PostgreSQL and back. You do not need the
starter on your computer yet. Open the files on GitHub in
[learntocloud/journal-starter](https://github.com/learntocloud/journal-starter)
and read along.

## The three layers

| Layer | File | Knows about | Does not know about |
| --- | --- | --- | --- |
| Router | `api/routers/journal_router.py` | Paths, methods, status codes, `HTTPException` | SQL, asyncpg |
| Service | `api/services/entry_service.py` | IDs, timestamps, which fields may change, logging of events | HTTP, SQL |
| Repository | `api/repositories/postgres_repository.py` | SQL, the pool, JSON in the `data` column | HTTP, status codes |

`api/models/entry.py` holds the Pydantic models that every layer passes
around. `api/repositories/interface_repository.py` holds `DatabaseInterface`,
the ABC the service depends on.

## Before the first request

`api/main.py` sets up two things at startup. The `lifespan` function opens the
repository and stores it on the app:

```python
async with PostgresDB(settings.database_url) as database:
    app.state.database = database
```

Then `app.include_router(journal_router)` adds every route from the router
file to the app. Now a request can arrive.

## Step 1: the router receives the request

A client sends this body to `POST /entries`:

```json
{"work": "Wrote a compose file", "struggle": "Healthchecks", "intention": "Learn asyncpg"}
```

FastAPI matches the path and method to this function:

```python
@router.post("/entries", status_code=201)
async def create_entry(
    entry_data: EntryCreate, entry_service: EntryServiceDependency
) -> EntryCreatedResponse:
```

Two things happen before the first line of the function runs:

1. FastAPI validates the body against `EntryCreate`. If `work` is missing or
   is not a string, the client gets `422`. The route handler, the service, and
   the repository never run.
2. FastAPI resolves `EntryServiceDependency`. It calls `get_database`, which
   returns `request.app.state.database`. Then it calls `get_entry_service`,
   which wraps that database in `EntryService(database)`.

The router body is one line of work:

```python
created_entry = await entry_service.create_entry(entry_data)
```

## Step 2: the service applies the rules

`EntryService.create_entry` decides what a new entry looks like. The client
does not choose the ID or the timestamps. If the body includes an `id`,
`EntryCreate` has no such field, and Pydantic ignores it:

```python
now = datetime.now(UTC)
entry = Entry(
    id=str(uuid4()),
    work=entry_data.work,
    struggle=entry_data.struggle,
    intention=entry_data.intention,
    created_at=now,
    updated_at=now,
)
```

It logs `"Creating entry %s"` at `DEBUG`, calls `await self.db.create_entry(entry)`,
and logs `"Entry %s created"` at `INFO`. The log lines hold the ID, never
the journal text. `self.db` has the type `DatabaseInterface`, so the service
never imports asyncpg.

## Step 3: the repository writes the row

`PostgresDB.create_entry` borrows a connection with
`async with self.pool.acquire() as conn:`. It turns the three text fields into
one JSON string with `json.dumps`, then runs:

```sql
INSERT INTO entries (id, data, created_at, updated_at)
VALUES ($1, $2, $3, $4)
RETURNING *
```

`RETURNING *` gives back the stored row in the same round trip.
`_entry_from_row` reads the `data` column with `json.loads` and builds an
`Entry`.

## Step 4: back up the stack

The `Entry` goes back to the service, which returns it to the router. The
router wraps it:

```python
return EntryCreatedResponse(detail="Entry created successfully", entry=created_entry)
```

FastAPI turns the model into JSON and sends it with status `201`, from
`status_code=201` on the decorator. The `datetime` values become ISO 8601
strings:

```json
{"detail":"Entry created successfully","entry":{"id":"702fff00-7ccc-4a30-8ca9-3dca85416831","work":"Wrote a compose file","struggle":"Healthchecks","intention":"Learn asyncpg","created_at":"2026-12-13T18:22:37.065902Z","updated_at":"2026-12-13T18:22:37.065902Z"}}
```

## Where validation and logging live

Validation happens at three depths:

| Where | Checks |
| --- | --- |
| Pydantic models | The shape and type of the request body, before your code runs. |
| Service | Business rules. `update_entry` keeps only `work`, `struggle`, and `intention` from the changes. |
| Database | `PRIMARY KEY` and `NOT NULL`, the last line of defense. |

Logging of normal events lives in the service. The router logs only
failures it turns into error responses, such as `_log_analysis_failure`. The
repository does not log.

## Why split it

- **Tests:** `tests/test_service.py` builds an `EntryService` around
  `AsyncMock(spec=DatabaseInterface)`. Those tests check the service rules
  with no database.
- **Swaps:** A different database needs a new class that implements
  `DatabaseInterface`. The router and service do not change.
- **Clear errors:** The repository returns `None` or `False` for "not found".
  Only the router turns that into `404`, because only the router knows HTTP.

## Which layer?

Decide where each change belongs, then check the answers below.

1. Change the message `"Entry created successfully"`.
2. List entries oldest first.
3. Stop clients from changing `created_at` through `PATCH`.

Answers: (1) router, which builds the response. (2) repository, which owns the
`ORDER BY`. (3) service, which decides which fields may change. The starter
already does this in `update_entry`.

## Find this in the starter

- `api/routers/journal_router.py` has `get_database`, `get_entry_service`,
  the `EntryServiceDependency` alias, and the `create_entry` route.
- `api/services/entry_service.py` has `EntryService.__init__(self, db: DatabaseInterface)`
  and the `uuid4()` and `datetime.now(UTC)` calls.
- `api/repositories/postgres_repository.py` has `create_entry` with
  `RETURNING *` and `_entry_from_row`.
- `tests/test_service.py` has `AsyncMock(spec=DatabaseInterface)` in
  `test_service_generates_metadata_before_repository_call`.

Check your mental map of `POST /entries` before moving on: `create_entry`
in the router validates input and returns `201`, `EntryService.create_entry`
generates the UUID and timestamps against `DatabaseInterface` (never
importing `asyncpg`), and `PostgresDB.create_entry` runs `INSERT ... RETURNING *`.
With the core API layers clear, the final three lessons cover the AI
integration: calling a model with the Responses API, enforcing
structured output, and handling upstream failures safely.
