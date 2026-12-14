The Journal API talks to PostgreSQL through asyncpg. asyncpg is a database
driver: a library that opens connections, sends SQL, and turns the rows that
come back into Python values. It is built for `async` code, so an endpoint can
wait for the database while the server handles other requests.

Libraries such as SQLAlchemy add an ORM, which maps classes to tables and
writes SQL for you. The starter writes SQL by hand instead. You see exactly
what runs, and you already know the SQL from the last two lessons.

## Set up the project

Open your `notes-db` project in its dev container. Run every command in this
lesson in a VS Code terminal, which runs inside the container:

```bash
uv init --no-package --python 3.14
uv add asyncpg
```

`uv init` without a name turns the current folder into a project and runs
`git init`. `uv add` writes `asyncpg` into `pyproject.toml` and installs it
into `.venv`. Add a line with `.env` to the new `.gitignore`, so the password
never reaches Git.

> [!TIP]
> Your project folder is shared with your computer. A `.venv` made inside the
> container does not work outside it, and the other way around. Run `uv` for
> this project only inside the dev container.

Your `.env` already has
`DATABASE_URL=postgresql://postgres:postgres@postgres:5432/notes`.
`uv run --env-file .env` loads it into the environment before your script
starts.

## Connect and run one query

Create `connect.py`:

```python
import asyncio
import os

import asyncpg


async def main() -> None:
    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    try:
        version = await conn.fetchval("SELECT version()")
        print(version)
    finally:
        await conn.close()


asyncio.run(main())
```

```bash
uv run --env-file .env connect.py
```

```output
PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5) on aarch64-unknown-linux-gnu, compiled by gcc (Debian 14.2.0-19) 14.2.0, 64-bit
```

Your version and platform may differ. Every asyncpg call that talks to the
server is a coroutine, so you `await` it. `finally` closes the connection
even if the query fails. Now point it at `localhost`:

```bash
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/notes uv run connect.py
```

```output
OSError: Multiple exceptions: [Errno 111] Connect call failed ('::1', 5432, 0, 0), [Errno 111] Connect call failed ('127.0.0.1', 5432)
```

Inside the dev container, `localhost` is the dev container. The database is
`postgres`.

## The four query methods

| Method | Returns | Use it for |
| --- | --- | --- |
| `fetch(sql, ...)` | A list of `Record` objects | Many rows |
| `fetchrow(sql, ...)` | One `Record`, or `None` | One row |
| `fetchval(sql, ...)` | One value from the first row | A count or an ID |
| `execute(sql, ...)` | A status string such as `DELETE 1` | Statements where you do not need rows |

## Use a pool

Opening a connection takes time. A web app keeps a pool: a set of open
connections that requests borrow and give back. Create `notes_db.py`:

```python
import asyncio
import json
import os
from datetime import UTC, datetime

import asyncpg


def note_from_row(row: asyncpg.Record) -> dict:
    data = json.loads(row["data"])
    return {"id": row["id"], "title": data["title"], "updated_at": row["updated_at"]}


async def create_note(pool: asyncpg.Pool, note_id: str, title: str, body: str) -> dict:
    now = datetime.now(UTC)
    query = """
    INSERT INTO notes (id, data, created_at, updated_at)
    VALUES ($1, $2, $3, $4)
    RETURNING *
    """
    data_json = json.dumps({"title": title, "body": body})
    async with pool.acquire() as conn:
        row = await conn.fetchrow(query, note_id, data_json, now, now)
    return note_from_row(row)


async def rename_note(pool: asyncpg.Pool, note_id: str, title: str) -> dict | None:
    query = """
    UPDATE notes
    SET data = data || $2::jsonb, updated_at = $3
    WHERE id = $1
    RETURNING *
    """
    data_json = json.dumps({"title": title})
    async with pool.acquire() as conn:
        row = await conn.fetchrow(query, note_id, data_json, datetime.now(UTC))
    return note_from_row(row) if row else None


async def main() -> None:
    async with asyncpg.create_pool(os.environ["DATABASE_URL"]) as pool:
        print(await create_note(pool, "py-1", "From Python", "Sent with placeholders"))
        print(await rename_note(pool, "py-1", "Renamed from Python"))
        print(await rename_note(pool, "nope", "Nothing"))

        async with pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT id, data->>'title' AS title FROM notes ORDER BY id"
            )
            print([dict(r) for r in rows])
            print(await conn.fetchval("SELECT count(*) FROM notes"))
            print(await conn.execute("DELETE FROM notes WHERE id = $1", "py-1"))


asyncio.run(main())
```

```bash
uv run --env-file .env notes_db.py
```

```output
{'id': 'py-1', 'title': 'From Python', 'updated_at': datetime.datetime(2026, 12, 13, 18, 20, 47, 837404, tzinfo=datetime.timezone.utc)}
{'id': 'py-1', 'title': 'Renamed from Python', 'updated_at': datetime.datetime(2026, 12, 13, 18, 20, 47, 841571, tzinfo=datetime.timezone.utc)}
None
[{'id': 'n1', 'title': 'Compose'}, {'id': 'n2', 'title': 'JSONB'}, {'id': 'py-1', 'title': 'Renamed from Python'}, {'id': 'welcome', 'title': 'Welcome'}]
4
DELETE 1
```

Your list shows the notes you have. `async with asyncpg.create_pool(...)`
opens the pool and closes every connection when the block ends. It is an async
context manager, like `NoteStore` in the Async, context managers, and lifespan
lesson. By default it keeps 10 connections.
`async with pool.acquire()` borrows one and gives it back when the block ends,
even after an error. `rename_note` returns `None` for `nope`, because
`RETURNING` gave back no row.

## Records and JSONB

A `Record` works like a read-only mapping. Use `row["id"]` by column name.
`dict(row)` makes a plain dictionary. `timestamptz` comes back as a
timezone-aware `datetime`, and Python `datetime` values go in the same way.

asyncpg sends and returns `jsonb` as a JSON string by default. That is why
the code calls `json.dumps` before a query and `json.loads` on the result. A
dictionary is refused:

```output
asyncpg.exceptions.DataError: invalid input for query argument $2: {'title': 'a'} (expected str, got dict)
```

In `rename_note`, `$2::jsonb` casts the string to `jsonb` so `||` can merge
it.

## Placeholders, never f-strings

`$1`, `$2`, and so on are placeholders. You pass the values as separate
arguments, and PostgreSQL receives them apart from the SQL text. A value can
never change the meaning of the query. Create `injection.py`:

```python
import asyncio
import os

import asyncpg


async def main() -> None:
    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    try:
        user_input = "nope' OR '1'='1"

        unsafe = await conn.fetch(f"SELECT id FROM notes WHERE id = '{user_input}'")
        print("f-string:", len(unsafe), "rows")

        safe = await conn.fetch("SELECT id FROM notes WHERE id = $1", user_input)
        print("placeholder:", len(safe), "rows")
    finally:
        await conn.close()


asyncio.run(main())
```

```output
f-string: 3 rows
placeholder: 0 rows
```

No note has that ID, so the right answer is 0 rows. The f-string turned the
input into SQL, and `OR '1'='1'` matched every row. This is SQL injection.

> [!WARNING]
> Never build SQL with f-strings, `+`, or `.format()` from values a user can
> control. Use placeholders for every value.

## Transactions

A transaction groups statements so they all succeed or none do. In SQL,
`BEGIN` starts one. `COMMIT` saves every change in it. `ROLLBACK` undoes them
all. Outside a transaction, asyncpg runs in auto-commit mode: each statement
is saved as soon as it runs. The starter needs nothing more, because each of
its methods runs one SQL statement.

Use a transaction when one request makes two or more changes that must stay
together. In asyncpg, `async with conn.transaction():` sends `BEGIN`. It
commits when the block ends and rolls back if the block raises. Create
`tx.py`:

```python
import asyncio
import json
import os

import asyncpg

INSERT = (
    "INSERT INTO notes (id, data, created_at, updated_at) VALUES ($1, $2, now(), now())"
)


async def main() -> None:
    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    try:
        try:
            async with conn.transaction():
                await conn.execute(INSERT, "tx-1", json.dumps({"title": "First"}))
                await conn.execute(INSERT, "tx-1", json.dumps({"title": "Same ID"}))
        except asyncpg.UniqueViolationError as e:
            print("Rolled back:", type(e).__name__)
        print(await conn.fetchval("SELECT count(*) FROM notes WHERE id = 'tx-1'"))
    finally:
        await conn.close()


asyncio.run(main())
```

```bash
uv run --env-file .env tx.py
```

```output
Rolled back: UniqueViolationError
0
```

The second insert broke the primary key, so the first insert was undone too.
An API must not commit half of a change. Let the error leave the block, and
return an error status to the client.

## Find this in the starter

- `api/repositories/postgres_repository.py` creates the pool with
  `asyncpg.create_pool` in `__aenter__` and closes it in `__aexit__`.
- Each query method (`create_entry`, `get_entry`, `update_entry`, and the
  rest) wraps its query in `async with self.pool.acquire() as conn:`.
- `_entry_from_row` is a `@staticmethod` that calls `json.loads(row["data"])`
  and builds an `Entry`, like `note_from_row`.
- `create_entry` uses `fetchrow` with `$1` to `$4`, `get_all_entries` uses
  `fetch`, and `delete_all_entries` uses `execute`.

## Stop notes-db

This is the last lesson that uses `notes-db`. Its database uses port 5432 on
your computer. The Journal Starter's database needs the same port, so stop
`notes-db` now. Close the `notes-db` VS Code window. Then, in an Ubuntu
terminal, run:

```bash
cd ~/notes-db
docker compose -p notes-db_devcontainer -f .devcontainer/docker-compose.yml down
```

Do not add `-v`. Your notes stay in the `notes_data` volume. Make sure that
nothing else uses the port:

```bash
docker ps --filter publish=5432
```

The output shows only the header line. Next, trace one real request across
the starter's router, service, and repository layers.

Want more detail? The [asyncpg API reference](https://magicstack.github.io/asyncpg/current/api/index.html)
covers every method used here.
