A test is code that runs your code and checks the result. You run all your
tests with one command, and in a second you know if something broke. That is
what lets you change code with confidence. The Journal Starter uses pytest,
and its tests are how you know each capstone task is done.

Work in the `tasks-app` project. You need the `tasks` package from the
Modules, packages, and imports lesson.

## Set up pytest

pytest is a development tool, so add it to the `dev` group:

```bash
uv add --dev pytest
mkdir tests
touch tests/__init__.py
```

Tests live in their own `tests` package, next to `tasks`. The empty
`tests/__init__.py` lets pytest import your `tasks` package from the project
root, the same way the starter's tests import `api`.

Save this as `pytest.ini` in the project root:

```text
[pytest]
testpaths = tests
```

`testpaths` tells pytest where to look. Save this as
`tasks/text.py`. It has one bug on purpose:

```python
def word_count(text: str) -> int:
    """Count the words in a piece of text."""
    return len(text.split(" "))
```

## Write your first test

pytest finds tests by name. Files must be named `test_*.py`, and test
functions must start with `test_`. Save this as `tests/test_text.py`:

```python
from tasks.text import word_count


def test_word_count_counts_words():
    assert word_count("Write the tests") == 3


def test_word_count_ignores_extra_spaces():
    assert word_count("Write  the tests") == 3
```

`assert` checks that something is true. If it is false, the test fails. Name
each test after the behavior it checks, so a failure tells you what broke.

```bash
uv run pytest
```

## Read a failure

```output
============================= test session starts ==============================
platform linux -- Python 3.14.4, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/you/tasks-app
configfile: pytest.ini
testpaths: tests
collected 2 items

tests/test_text.py .F                                                    [100%]

=================================== FAILURES ===================================
_____________________ test_word_count_ignores_extra_spaces _____________________

    def test_word_count_ignores_extra_spaces():
>       assert word_count("Write  the tests") == 3
E       AssertionError: assert 4 == 3
E        +  where 4 = word_count('Write  the tests')

tests/test_text.py:9: AssertionError
=========================== short test summary info ============================
FAILED tests/test_text.py::test_word_count_ignores_extra_spaces - AssertionError: assert 4 == 3
========================= 1 failed, 1 passed in 0.03s ==========================
```

Each dot is a passing test, and `F` is a failure. In the failure section, the
`>` marker points at the line that failed. The `E` lines show the values:
`word_count` returned `4`, but the test expected `3`. The double space left
an empty string between the spaces, and `split(" ")` counted it as a word.

Fix the bug: change `text.split(" ")` to `text.split()`, which splits on any
run of whitespace. Run `uv run pytest` again, and both tests pass.

## Run one test many ways with parametrize

Replace `tests/test_text.py` with this:

```python
import pytest

from tasks.text import word_count


def test_word_count_counts_words():
    assert word_count("Write the tests") == 3


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", 0),
        ("one", 1),
        ("Write  the tests", 3),
        ("  padded  words  ", 2),
    ],
)
def test_word_count_cases(text, expected):
    assert word_count(text) == expected
```

`@pytest.mark.parametrize` runs the test once per row. Each row is reported as
its own test, so you see exactly which input failed.

## Share setup with fixtures and conftest.py

A **fixture** builds something tests need. A test asks for a fixture by
naming it as a parameter. Fixtures in `tests/conftest.py` are available to
every test file without an import. Save this as `tests/conftest.py`:

```python
from collections.abc import Generator

import pytest

from tasks.models import Task
from tasks.service import TaskService
from tasks.store import MemoryTaskStore


@pytest.fixture
def store() -> Generator[MemoryTaskStore]:
    """A store with one task in it."""
    store = MemoryTaskStore()
    store.add("t0", Task("Existing task"))
    yield store
    print("\nstore fixture: cleaning up")


@pytest.fixture
def service(store: MemoryTaskStore) -> TaskService:
    """A service that uses the store fixture."""
    return TaskService(store)
```

Two ideas are in this file:

- `store` uses `yield` instead of `return`. The test runs at the `yield`.
  The code after it runs when the test ends, pass or fail. Use it to close
  connections or delete test data.
- `service` asks for `store`. Fixtures can depend on other fixtures, and
  pytest builds them in order.

Save this as `tests/test_service.py`:

```python
import pytest

from tasks.service import TaskService
from tasks.store import MemoryTaskStore, TaskStore


class TestStore:
    def test_get_returns_stored_task(self, store: MemoryTaskStore):
        task = store.get("t0")
        assert task is not None
        assert task.title == "Existing task"

    def test_get_unknown_id_returns_none(self, store: MemoryTaskStore):
        assert store.get("nope") is None

    def test_delete_reports_whether_task_existed(self, store: MemoryTaskStore):
        assert store.delete("t0") is True
        assert store.delete("t0") is False

    def test_interface_cannot_be_created(self):
        with pytest.raises(TypeError, match="abstract"):
            TaskStore()


class TestService:
    def test_create_strips_title(self, service: TaskService, store: MemoryTaskStore):
        task_id = service.create("  Ship it  ")
        task = store.get(task_id)
        assert task is not None
        assert task.title == "Ship it"

    def test_each_test_gets_a_fresh_store(self, store: MemoryTaskStore):
        assert store.get("t1") is None
```

| Tool | What it does |
| --- | --- |
| `class TestStore` | Groups related tests. The class name must start with `Test`, and each method takes `self`. |
| `pytest.raises` | Passes only if the code in the `with` block raises that exception. `match` also checks the message. |
| `service` and `store` together | A test gets the *same* `store` object that `service` was built with. |

Every test gets a fresh `store`. `test_create_strips_title` added `t1`, but
`test_each_test_gets_a_fresh_store` does not see it. Tests cannot leak data
into each other.

## Useful commands

| Command | What it does |
| --- | --- |
| `uv run pytest -v` | Lists every test by name with its result. |
| `uv run pytest -k delete` | Runs only tests whose names contain `delete`. |
| `uv run pytest -x` | Stops at the first failure. |
| `uv run pytest -s` | Shows `print` output instead of hiding it. |
| `uv run pytest tests/test_service.py::TestStore` | Runs one class. Add `::test_name` for one test. |

Run `uv run pytest -s -k delete` to see the `store` fixture print its cleanup
line after the test.

The test ID is the text pytest prints after `FAILED`. Copy it from a failure
and rerun just that test while you fix it.

## Async tests

Much of the starter is `async` code. You learn `async` in a later lesson. For
now, know that plain pytest cannot run an `async def` test. The
`pytest-asyncio` plugin can:

```bash
uv add --dev pytest-asyncio
```

Add two lines to `pytest.ini`, the same ones the starter uses:

```text
[pytest]
testpaths = tests
asyncio_mode = auto
asyncio_default_fixture_loop_scope = function
```

With `asyncio_mode = auto`, every `async def` test and fixture runs without
extra markers. Save this as `tests/test_async.py`:

```python
import asyncio


async def fetch_title(task_id: str) -> str:
    await asyncio.sleep(0)
    return f"Task {task_id}"


async def test_fetch_title():
    assert await fetch_title("t1") == "Task t1"
```

Run `uv run pytest`. All 12 tests pass. Without `asyncio_mode = auto`, the
async test fails with `async def functions are not natively supported`.

## Keep tests away from real services

Tests must never send real messages, charge real accounts, or delete real
data. pytest has tools to swap those parts out for one test at a time. Save
this as `tasks/notify.py`:

```python
import os

PREFIXES: dict[str, str] = {"high": "URGENT: "}


def send(message: str) -> None:
    """Post a message to the team chat service."""
    raise RuntimeError("No chat service configured")


def announce(title: str, priority: str = "medium") -> str:
    """Tell the team a task is done and return the message."""
    channel = os.environ.get("TASKS_CHANNEL", "general")
    message = f"#{channel} {PREFIXES.get(priority, '')}{title} is done"
    send(message)
    return message
```

`send` stands in for a real network call. In `tests/conftest.py`, change the
first import to `from collections.abc import Callable, Generator` and add
`from tasks import notify`. Then add these fixtures at the end of the file:

```python
@pytest.fixture(scope="session")
def channel_name() -> str:
    """Built once and shared by every test in the run."""
    return "test-channel"


@pytest.fixture(autouse=True)
def offline_chat(request, monkeypatch, channel_name: str) -> None:
    """Keep tests marked offline away from the real chat service."""
    if "offline" not in request.keywords:
        return
    monkeypatch.setenv("TASKS_CHANNEL", channel_name)
    monkeypatch.setattr(notify, "send", lambda message: None)


@pytest.fixture
def make_task(store: MemoryTaskStore) -> Callable[..., Task]:
    """Return a function that adds a task to the store."""
    made: list[Task] = []

    def create(title: str, priority: str = "medium") -> Task:
        task = Task(title, priority)
        made.append(task)
        store.add(f"made{len(made)}", task)
        return task

    return create
```

| Tool | What it does |
| --- | --- |
| `scope="session"` | Builds the fixture once for the whole run instead of once per test. Use it for slow, read-only setup. |
| `autouse=True` | Runs the fixture for every test, even tests that do not name it. |
| `request` | A built-in fixture that describes the current test. `request.keywords` holds its markers. |
| `monkeypatch` | A built-in fixture that replaces things for one test and puts them back afterward. |
| A fixture that returns a function | A **factory**. Each test calls it as many times as it needs, with its own arguments. |

`monkeypatch` has one method for each kind of target:

- `setenv(name, value)` sets an environment variable.
- `setattr(module, "name", value)` replaces a function or other attribute.
- `setitem(dictionary, key, value)` replaces one dictionary entry.

Add the marker to `pytest.ini`, so pytest knows the name:

```text
[pytest]
testpaths = tests
asyncio_mode = auto
asyncio_default_fixture_loop_scope = function
markers =
    offline: never contact the real chat service
```

Save this as `tests/test_notify.py`:

```python
import pytest

from tasks import notify
from tasks.store import MemoryTaskStore

pytestmark = pytest.mark.offline


def test_announce_uses_test_channel(make_task):
    task = make_task("Ship it")
    assert notify.announce(task.title) == "#test-channel Ship it is done"


def test_factory_adds_to_store(make_task, store: MemoryTaskStore):
    first = make_task("Write tests")
    second = make_task("Fix bug", "high")
    assert store.get("made1") is first
    assert store.get("made2") is second


def test_custom_prefix(make_task, monkeypatch):
    monkeypatch.setitem(notify.PREFIXES, "high", "!! ")
    task = make_task("Fix prod", "high")
    assert (
        notify.announce(task.title, task.priority)
        == "#test-channel !! Fix prod is done"
    )


def test_prefix_is_back_after_the_test():
    assert notify.PREFIXES["high"] == "URGENT: "
```

`pytestmark` at the top of a module marks every test in the file. The
autouse fixture sees the `offline` marker, so each test gets the test channel
and a `send` that does nothing. A test without the marker that calls
`announce` fails with `RuntimeError: No chat service configured`. It never
reaches a real service by accident.

Run `uv run pytest`. All 16 tests pass. The last test proves that
`monkeypatch` restored `PREFIXES` after `test_custom_prefix`.

## Find this in the starter

- `tests/conftest.py`: `isolated_no_db_settings` is `autouse=True`, checks `"no_db" in request.keywords`, and uses `monkeypatch.setenv` to give offline tests fake database and provider settings.
- `tests/test_llm_service.py`: `pytestmark = pytest.mark.no_db` marks the whole file, and the `provider_client` factory fixture builds OpenAI clients that talk to a fake transport, never the real provider.
- `tests/conftest.py`: `test_database_url` has `scope="session"`, and `test_client` uses `monkeypatch.setitem(app.dependency_overrides, get_database, ...)` so requests use the test database.
- `tests/conftest.py`: `test_db` asks for `cleanup_database`, which empties the test database, yields, and empties it again.
- `pytest.ini`: `asyncio_mode = auto` and the `no_db` and `exercise` markers.

With all 16 tests passing in `tasks-app`, you have every testing pattern
the Journal Starter uses: reading assertion diffs, cleaning up after
`yield` in fixtures, running async tests automatically, and isolating
offline tests with markers and `monkeypatch`. Next, put Python on the
network by building your first FastAPI endpoints.
