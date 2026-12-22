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

In `api/main.py`, `lifespan` opens `PostgresDB` and stores it on
`app.state.database`. `app.include_router(journal_router)` adds the routes.
Now a request can arrive.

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

Before the function runs, FastAPI validates the body against `EntryCreate`.
Bad input gets `422`, and no other layer runs. Then FastAPI resolves
`EntryServiceDependency` through `get_database` and `get_entry_service`, as in
the Dependency injection lesson. The router body is one line of work:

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

`PostgresDB.create_entry` borrows a pooled connection, turns the three text
fields into one JSON string, and runs:

```sql
INSERT INTO entries (id, data, created_at, updated_at)
VALUES ($1, $2, $3, $4)
RETURNING *
```

`_entry_from_row` turns the returned row into an `Entry`.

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

## Where validation, logging, and errors live

Validation happens at three depths:

| Where | Checks |
| --- | --- |
| Pydantic models | The shape and type of the request body, before your code runs. |
| Service | Business rules. `update_entry` keeps only `work`, `struggle`, and `intention` from the changes. |
| Database | `PRIMARY KEY` and `NOT NULL`, the last line of defense. |

Logging of normal events lives in the service. The router logs only
failures it turns into error responses, such as `_log_analysis_failure`. The
repository does not log.

The repository returns `None` or `False` for "not found". Only the router
turns that into `404`, because only the router knows HTTP.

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

The final three lessons cover the AI integration: calling a model with the
Responses API, enforcing structured output, and handling upstream failures.
