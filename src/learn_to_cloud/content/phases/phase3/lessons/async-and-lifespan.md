A web server spends most of its time waiting. It waits for the database, for an
AI model, for a slow client. Async code lets one Python process do useful work
during those waits. The Journal API is async from top to bottom, and it opens
its database pool once at startup and closes it at shutdown. This lesson covers
both ideas: `async`/`await`, and the context managers that FastAPI's lifespan is
built on.

## The event loop in plain words

Picture one cook with ten orders. A bad cook puts a pot on the stove and stares
at it until it boils. A good cook starts the pot, chops vegetables for the next
order, and comes back when the water boils.

The event loop is the good cook. It is one thread that runs many tasks. When a
task reaches a wait, such as a network call, it hands control back. The loop
runs another task that is ready. Nothing runs in parallel. The loop just never
sits idle.

## async def and await

`async def` defines a coroutine function. Calling it does not run the body. It
creates a coroutine object. `await` runs it and waits for the result.

`await` is where a task *can* hand control back. It does so only when the
awaited operation suspends, which means it has to wait for something, such as
a network reply or `asyncio.sleep`. Then the loop runs other tasks in the gap.
If the awaited coroutine finishes without waiting on anything, the task keeps
running and never gives up control.

Three mistakes show up often:

| Mistake | What Python says |
| --- | --- |
| `await` inside a plain `def` | `SyntaxError: 'await' outside async function` |
| `await time.sleep(1)` | `TypeError: 'NoneType' object can't be awaited` |
| `asyncio.sleep(1)` with no `await` | `RuntimeWarning: coroutine 'sleep' was never awaited` |

The last one is the quiet one. Nothing waits, and you only get a warning. When
you see it, look for a missing `await`.

## See the difference with timed requests

Start fresh. If a server from the previous lesson is still running, stop it with
`Ctrl+C` first. In your notes API project, create `slow.py`. Each endpoint waits one second in
a different way. The wait stands in for a slow database query:

```python
import asyncio
import time

from fastapi import FastAPI

app = FastAPI()


@app.get("/slow/awaiting")
async def slow_awaiting():
    await asyncio.sleep(1)
    return {"waited": "await asyncio.sleep"}


@app.get("/slow/blocking")
async def slow_blocking():
    time.sleep(1)
    return {"waited": "time.sleep in async def"}


@app.get("/slow/threaded")
def slow_threaded():
    time.sleep(1)
    return {"waited": "time.sleep in def"}
```

Start it with `uv run uvicorn slow:app --port 8061`. In a second terminal, send
five requests at once to each endpoint:

```bash
time (for i in 1 2 3 4 5; do curl -s -o /dev/null http://127.0.0.1:8061/slow/awaiting & done; wait)
time (for i in 1 2 3 4 5; do curl -s -o /dev/null http://127.0.0.1:8061/slow/blocking & done; wait)
time (for i in 1 2 3 4 5; do curl -s -o /dev/null http://127.0.0.1:8061/slow/threaded & done; wait)
```

The `real` lines:

```output
real    0m1.010s
real    0m5.013s
real    0m1.017s
```

| Endpoint | 5 requests | Why |
| --- | --- | --- |
| `async def` + `await asyncio.sleep(1)` | about 1 second | Each request handed control back while it waited. |
| `async def` + `time.sleep(1)` | about 5 seconds | `time.sleep` froze the event loop. Requests ran one at a time. |
| `def` + `time.sleep(1)` | about 1 second | FastAPI ran each call in a worker thread. |

The middle row is the mistake to avoid. While `time.sleep` runs, the whole
server is stuck, health checks included. In production, that looks like random
timeouts under load.

My rule: if the libraries you call are async, use `async def` and `await`
them. If you must call a blocking library, use plain `def`. The Journal API
uses `asyncpg` and `AsyncOpenAI`, which are async, so its routes are
`async def`. Stop the server with `Ctrl+C`.

## Context managers: setup and cleanup

Some things must be closed after you open them: files, network connections, a
database pool. A context manager pairs the open and the close, and it runs the
close even when an error happens.

You already used one in the Testing lesson: `with pytest.raises(...)`. If your
notes project does not have pytest yet, run `uv add --dev pytest`. A
`with` block calls the object's `__enter__` method at the start and its
`__exit__` method at the end. If the block raises, `__exit__` receives the
exception. Save this as `raises_demo.py` and run `uv run python raises_demo.py`:

```python
import pytest

with pytest.raises(ValueError):
    int("abc")
print("still running")

with pytest.raises(ValueError):
    int("42")
```

```output
still running
Traceback (most recent call last):
  ...
Failed: DID NOT RAISE ValueError
```

In the first block, `__exit__` got the `ValueError`, saw the expected type,
and returned `True`. A true return value tells Python to swallow the
exception, so the script kept going. In the second block, nothing was raised,
so `__exit__` raised `Failed` instead.

The async version is `async with`, which calls `__aenter__` and `__aexit__`.
Both are coroutines, so opening and closing can await network calls. Create
`store.py`:

```python
import asyncio
from types import TracebackType
from typing import Self


class NoteStore:
    def __init__(self, name: str) -> None:
        self.name = name
        self.is_open = False

    async def __aenter__(self) -> Self:
        await asyncio.sleep(0.1)  # Stands in for opening a connection pool.
        self.is_open = True
        print(f"{self.name}: opened")
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.is_open = False
        print(f"{self.name}: closed (error: {exc_type})")


async def main() -> None:
    async with NoteStore("demo") as store:
        print("inside the block, open =", store.is_open)
    print("after the block, open =", store.is_open)

    try:
        async with NoteStore("crash") as store:
            raise ValueError("something broke")
    except ValueError as e:
        print("caught:", e)


if __name__ == "__main__":
    asyncio.run(main())
```

```bash
uv run python store.py
```

```output
demo: opened
inside the block, open = True
demo: closed (error: None)
after the block, open = False
crash: opened
crash: closed (error: <class 'ValueError'>)
caught: something broke
```

`as store` receives whatever `__aenter__` returns, so it returns `self`. When
the block raises, `__aexit__` still runs and gets the exception's details. It
returns `None`, so the exception keeps going and the `except` catches it.

## The lifespan

A server needs one store, opened before the first request and closed after the
last one. FastAPI's `lifespan` does that. It is an async context manager that
wraps the whole life of the app.

`@asynccontextmanager` from `contextlib` turns an async generator function
into a context manager without writing a class. Code before `yield` is setup.
Code after `yield` is cleanup. Replace `main.py`:

```python
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from routers.notes import router as notes_router
from store import NoteStore


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    async with NoteStore("notes-api") as store:
        app.state.store = store
        try:
            yield
        finally:
            del app.state.store


app = FastAPI(title="Notes API", lifespan=lifespan)
app.include_router(notes_router)
```

The server runs every request while `lifespan` is paused at `yield`. The
`finally` block runs on shutdown, even after an error. Then the `async with`
closes the store.

`app.state` is a place to keep objects for the whole app. A route reaches it
through the request. Add this to `routers/notes.py`, and add `Request` to its
`fastapi` import:

```python
@router.get("/store")
async def store_status(request: Request):
    store = request.app.state.store
    return {"name": store.name, "open": store.is_open}
```

Run `uv run uvicorn main:app`, call `curl http://127.0.0.1:8000/store`, then
press `Ctrl+C`:

```output
INFO:     Waiting for application startup.
notes-api: opened
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     127.0.0.1:32968 - "GET /store HTTP/1.1" 200 OK
INFO:     Shutting down
INFO:     Waiting for application shutdown.
notes-api: closed (error: None)
INFO:     Application shutdown complete.
```

The curl call returns `{"name":"notes-api","open":true}`. The store opened
once, before any request, and closed once, on shutdown.

> [!TIP]
> If startup fails, read the lines after `Waiting for application startup.`
> An exception in the lifespan stops the server before it accepts requests.
> In the capstone, a wrong `DATABASE_URL` fails right there.

## Find this in the starter

- `api/main.py`: `lifespan` is an `@asynccontextmanager` that opens
  `PostgresDB` with `async with`, stores it on `app.state.database`, and
  removes it in `finally`.
- `api/main.py`: `FastAPI(..., lifespan=lifespan)` connects it to the app.
- `api/repositories/postgres_repository.py`: `PostgresDB.__aenter__` creates
  the asyncpg pool and returns `self`, and `__aexit__` closes the pool.
- `api/routers/journal_router.py`: `get_database` returns
  `request.app.state.database`, and every route is `async def`.
- `tests/test_lifespan.py`: `async with application.router.lifespan_context(application):`
  runs startup and shutdown inside a test.

Keep the three experiments from this lesson in mind: blocking the event
loop turned five 1-second requests into a 5-second pileup, `async with`
closed `NoteStore` even when `ValueError` escaped, and `lifespan` opened
the store once before the first request and closed it on `Ctrl+C`. Next,
use FastAPI dependency injection (`Depends`) so routes receive that
shared store cleanly and tests can swap it out.

For more detail, see FastAPI's page on [lifespan events](https://fastapi.tiangolo.com/advanced/events/).
