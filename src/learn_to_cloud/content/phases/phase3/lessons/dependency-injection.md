A route handler should not build its own database pool or service object. It
should ask for one and let the framework hand it over. That idea is called
dependency injection. FastAPI does it with `Depends`.

It matters for two reasons. First, every route gets the same shared resource
that the lifespan opened. Second, a test can swap the real resource for a fake
one without touching the route code. The Journal API uses both.

This lesson builds a small tasks API with an in-memory store. Create a new
project for it. The configuration and logging lessons reuse this same folder:

```bash
cd ~
uv init --no-package --python 3.14 tasks-di
cd tasks-di
uv add fastapi uvicorn httpx
uv add --dev pytest pytest-asyncio
```

`httpx` provides the test client. `pytest-asyncio` lets pytest run `async`
tests.

## Ask for a dependency

Replace the generated `main.py` with this:

```python
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Request


class TaskStore:
    def __init__(self) -> None:
        self.tasks = {1: "Write the README", 2: "Fix the login bug"}

    def all(self) -> dict[int, str]:
        return self.tasks


class TaskService:
    def __init__(self, store: TaskStore) -> None:
        self.store = store

    def titles(self) -> list[str]:
        return sorted(self.store.all().values())


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    app.state.store = TaskStore()
    yield


app = FastAPI(lifespan=lifespan)


def get_store(request: Request) -> TaskStore:
    return request.app.state.store


def get_task_service(store: Annotated[TaskStore, Depends(get_store)]) -> TaskService:
    return TaskService(store)


TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]


@app.get("/tasks")
async def list_tasks(service: TaskServiceDep) -> list[str]:
    return service.titles()
```

Run it:

```bash
uv run uvicorn main:app --port 8017
```

In a second terminal, call the route:

```bash
curl -s http://127.0.0.1:8017/tasks
```

```output
["Fix the login bug","Write the README"]
```

Here is what happens on each request:

1. FastAPI sees that `list_tasks` needs a `TaskServiceDep`.
2. The alias tells FastAPI to call `get_task_service` to get it.
3. `get_task_service` needs a `TaskStore`, so FastAPI calls `get_store` first.
4. `get_store` takes a `Request`. FastAPI fills that in. The function returns
   the store that the lifespan put on `app.state`.
5. FastAPI passes the results down the chain and then calls your route.

A dependency is a plain function. Its parameters can be other dependencies,
`Request`, path parameters, or a body. FastAPI resolves the whole chain before
your route runs. `Request` is special: it never shows up in the API docs, and
the client never sends it.

## Use an Annotated alias

You saw `Annotated` in the type hints lesson. FastAPI reads the extra metadata
inside it. `Annotated[TaskService, Depends(get_task_service)]` means "the type
is `TaskService`, and FastAPI gets the value from `get_task_service`."

I store that in a name, `TaskServiceDep`, once. Then every route writes
`service: TaskServiceDep`. Ten routes do not repeat `Depends(...)` ten times. If
the way you build the service changes, you edit one line.

> [!NOTE]
> FastAPI calls each dependency once per request, even if two parameters in
> the chain ask for it. A new request calls it again. That is why
> `get_task_service` builds a fresh, cheap `TaskService` per request, while the
> expensive store is built once in the lifespan.

## Keep the chain thin

Each link in the chain has one job:

| Function | Job |
| --- | --- |
| `lifespan` | Build the shared store once at startup. |
| `get_store` | Read the shared store from `app.state`. |
| `get_task_service` | Wrap the store in a service. |
| `list_tasks` | Turn HTTP into a service call and back. |

The route never knows where the store lives. The service never knows about
HTTP. That split makes the next step possible.

## Override a dependency in a test

`app.dependency_overrides` is a dictionary. The key is the original dependency
function. The value is the callable FastAPI should use instead. A class works
too, because calling a class builds an object.

Create `pytest.ini` so async tests and fixtures run without extra decorators.
The second line gives async fixtures one event loop per test, as the starter
does, and silences a `pytest-asyncio` warning:

```text
[pytest]
asyncio_mode = auto
asyncio_default_fixture_loop_scope = function
```

Save this as `test_main.py` in the same folder:

```python
from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient

from main import TaskStore, app, get_store


class FakeStore(TaskStore):
    def __init__(self) -> None:
        self.tasks = {7: "Fake task"}


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient]:
    app.dependency_overrides[get_store] = FakeStore
    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(transport=transport, base_url="http://test") as c:
            yield c
    finally:
        app.dependency_overrides.clear()


async def test_list_tasks_uses_fake_store(client: AsyncClient) -> None:
    response = await client.get("/tasks")
    assert response.status_code == 200
    assert response.json() == ["Fake task"]
```

Run it:

```bash
uv run pytest -v
```

```output
test_main.py::test_list_tasks_uses_fake_store PASSED                     [100%]

============================== 1 passed in 0.15s ===============================
```

`ASGITransport` sends requests straight into the app in the same process. No
server starts and no port opens. `base_url` can be any URL; `http://test` is a
common choice. `AsyncClient` is an async context manager, so `async with`
closes it for you.

I override `get_store`, not `get_task_service`. The real service still runs.
Only the data source changes. Override the lowest link you can, so the test
covers as much real code as possible.

The `finally` block clears the overrides. Without it, the fake would leak into
the next test.

> [!WARNING]
> `ASGITransport` does not run the lifespan. Delete the override line and run
> the test again. It fails with
> `AttributeError: 'State' object has no attribute 'store'`, because nothing
> set `app.state.store`. Either override the dependency or open the resource in
> a fixture yourself.

## Find this in the starter

- `api/routers/journal_router.py`, `get_database(request: Request)`: the same
  pattern as `get_store`. It reads the shared database from `app.state`.
- `api/routers/journal_router.py`, `get_entry_service` and
  `EntryServiceDependency`: a chained dependency and its `Annotated` alias,
  used by every route.
- `api/main.py`, `lifespan`: puts the database on `app.state.database` before
  `yield`, so `get_database` has something to return.
- `tests/conftest.py`, `test_client` fixture: overrides `get_database` with a
  test database through `monkeypatch.setitem(app.dependency_overrides, ...)`,
  which undoes the change after each test. Then it builds an `AsyncClient`
  with `ASGITransport`.

Try the warning experiment once if you have not yet: delete the
`dependency_overrides` line, watch `uv run pytest` fail because
`ASGITransport` skips the lifespan, then restore it and watch the test
pass again. Now that routes receive their dependencies cleanly, the next
lesson moves environment-specific settings and secrets out of your code
with `pydantic-settings`.
