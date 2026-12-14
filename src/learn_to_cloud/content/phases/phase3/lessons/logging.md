A deployed API has no screen. When something goes wrong at 2 a.m., the logs
are often the only record of what the app did. `print` is not enough for that.
It has no severity, no source name, and no way to turn it down when the noise
gets too loud.

Python's built-in `logging` module fixes all three. This lesson shows how to
create a logger in each module, choose levels, format the output in one place,
and keep private data out of your logs. The Journal API logs every write
operation this way.

Work in the `~/tasks-di` project from the dependency injection lesson:

```bash
cd ~/tasks-di
```

## Create a logger per module

Make a small package. Create `tasks/__init__.py` as an empty file. Then save
this as `tasks/store.py`:

```python
import logging

logger = logging.getLogger(__name__)


class TaskStore:
    def __init__(self) -> None:
        self.tasks: dict[int, str] = {}
        self.next_id = 1

    def add(self, title: str) -> int:
        task_id = self.next_id
        logger.debug("Saving task %d (%d characters)", task_id, len(title))
        self.tasks[task_id] = title
        self.next_id += 1
        logger.info("Saved task %d", task_id)
        return task_id

    def remove(self, task_id: int) -> bool:
        if self.tasks.pop(task_id, None) is None:
            logger.warning("Task %d does not exist; nothing to remove", task_id)
            return False
        logger.info("Removed task %d", task_id)
        return True
```

`logging.getLogger(__name__)` returns a logger named after the module, here
`tasks.store`. Every module gets its own logger in one line, at the top of the
file. The name tells you where each message came from.

Save this as `run.py` next to the `tasks` folder:

```python
from tasks.store import TaskStore

store = TaskStore()
task_id = store.add("Email the landlord about the leak")
store.remove(task_id)
store.remove(99)
```

```bash
uv run python run.py
```

```output
Task 99 does not exist; nothing to remove
```

Only one of four messages appears, with no level or name. Nothing configured
logging yet. In that case Python prints `WARNING` and above, message only, to
standard error. The `DEBUG` and `INFO` calls are dropped.

## Pick the right level

Each call has a level. A logger drops anything below its level.

| Level | Method | Use it for |
| --- | --- | --- |
| `DEBUG` | `logger.debug` | Step-by-step detail you want only while you investigate. |
| `INFO` | `logger.info` | Normal events worth a record: a task saved, the app started. |
| `WARNING` | `logger.warning` | Something odd that the app handled. |
| `ERROR` | `logger.error` | An operation failed. |
| `CRITICAL` | `logger.critical` | The app itself cannot continue. |

My default is `INFO` in production and `DEBUG` only while I chase a bug. Log a
success at `INFO` after the work is done, not before. A log line that says
"saved" must mean it was saved.

## Configure output once

Configuration belongs in one place, at the entry point, never in library
modules. Replace `run.py` with this:

```python
import logging

from tasks.store import TaskStore

logging.basicConfig(
    level=logging.DEBUG,
    format="%(levelname)-8s %(name)s | %(message)s",
)

store = TaskStore()
task_id = store.add("Email the landlord about the leak")
store.remove(task_id)
store.remove(99)
```

```bash
uv run python run.py
```

```output
DEBUG    tasks.store | Saving task 1 (33 characters)
INFO     tasks.store | Saved task 1
INFO     tasks.store | Removed task 1
WARNING  tasks.store | Task 99 does not exist; nothing to remove
```

`basicConfig` sets up the root logger, the parent of every other logger. It
adds a handler that writes to standard error, sets a format, and sets a level.
In the format string, `%(levelname)-8s` pads the level to 8 characters,
`%(name)s` is the logger name, and `%(message)s` is your text. The
[LogRecord attributes table](https://docs.python.org/3/library/logging.html#logrecord-attributes)
lists the rest, such as `%(asctime)s` for a timestamp.

Change `level=logging.DEBUG` to `level=logging.INFO` and run it again. The
`DEBUG` line disappears. The code in `tasks/store.py` did not change.

## Understand propagation

Logger names form a tree split on dots. `tasks.store` is a child of `tasks`,
which is a child of the root. A record travels up that tree to the root's
handler. That is called propagation. It is why one `basicConfig` call formats
messages from every module.

A logger with no level of its own uses its nearest parent's level. You can set
one branch louder than the rest. Save this as `tree.py`:

```python
import logging

from tasks.store import TaskStore

logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(name)s | %(message)s")
logging.getLogger("tasks").setLevel(logging.DEBUG)

TaskStore().add("Renew passport")
logging.getLogger("billing").debug("Hidden: billing inherits INFO from the root")
```

```bash
uv run python tree.py
```

```output
DEBUG    tasks.store | Saving task 1 (14 characters)
INFO     tasks.store | Saved task 1
```

> [!WARNING]
> `basicConfig` does nothing if the root logger already has a handler. pytest
> adds handlers before your test code runs, and some server setups do too. A second
> `basicConfig(level=logging.DEBUG)` call leaves the old level in place. Check
> the root level with `logging.getLogger().level` when your messages go
> missing.

Uvicorn configures only its own loggers. Under `uvicorn`, an unconfigured app
shows its `WARNING` lines but drops its `INFO` lines, the same as `run.py` did
at first.

## Pass values as arguments

Write `logger.info("Saved task %d", task_id)`, not
`logger.info(f"Saved task {task_id}")`. With `%`-style arguments, the logger
builds the final text only if the record passes the level check. Skipped
`DEBUG` calls cost almost nothing.

## Keep private data out

Logs get copied, shipped to other services, and read by people who should not
see user data. Log IDs, counts, and outcomes. Do not log user text, settings
objects, tokens, or passwords.

The store logs `len(title)`, never the title. The same rule applies to
exception messages: they often contain the input that caused them. When I log a
failure, I log the exception type, not its full text.

Prove it with pytest's built-in `caplog` fixture. It captures records during a
test. Save this as `test_store.py`:

```python
import logging

from tasks.store import TaskStore


def test_add_logs_id_but_not_title(caplog):
    with caplog.at_level(logging.DEBUG, logger="tasks.store"):
        task_id = TaskStore().add("Call the bank about my overdraft")

    messages = [record.getMessage() for record in caplog.records]
    assert messages == [
        f"Saving task {task_id} (32 characters)",
        f"Saved task {task_id}",
    ]
    assert "overdraft" not in caplog.text
```

```bash
uv run pytest -q test_store.py
```

```output
.                                                                        [100%]
1 passed in 0.00s
```

`record.getMessage()` fills the `%` arguments in. `caplog.text` holds all
captured output, so the last line fails if the title ever leaks.

## Log where a failure happened, not what it said

`logger.exception("...")` logs at `ERROR` and appends the full traceback. That
includes the exception message, and the message often holds the bad input.
Save this as `failure.py`. It compares that call with a safer one:

```python
import logging
import traceback

logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(name)s | %(message)s")
logger = logging.getLogger("tasks.importer")


def parse_priority(raw: str) -> int:
    return int(raw)


def import_task(task_id: int, raw_priority: str) -> None:
    try:
        parse_priority(raw_priority)
    except ValueError as error:
        logger.exception("Unsafe: import failed for task %d", task_id)

        frames = traceback.extract_tb(error.__traceback__)
        locations = " -> ".join(
            f"{frame.filename}:{frame.lineno} in {frame.name}" for frame in frames
        )
        logger.error(
            "Import failed for task %d (error_type=%s, locations=%s)",
            task_id,
            type(error).__name__,
            locations,
        )


import_task(4, "call Dr. Lee at 555-0100")
```

```bash
uv run python failure.py
```

```output
ERROR    tasks.importer | Unsafe: import failed for task 4
Traceback (most recent call last):
  File "/home/you/tasks-di/failure.py", line 14, in import_task
    parse_priority(raw_priority)
    ~~~~~~~~~~~~~~^^^^^^^^^^^^^^
  File "/home/you/tasks-di/failure.py", line 9, in parse_priority
    return int(raw)
ValueError: invalid literal for int() with base 10: 'call Dr. Lee at 555-0100'
ERROR    tasks.importer | Import failed for task 4 (error_type=ValueError, locations=/home/you/tasks-di/failure.py:14 in import_task -> /home/you/tasks-di/failure.py:9 in parse_priority)
```

Your paths will show your own home folder. The first record leaks a name and
a phone number through the `ValueError` message. An error from an outside service can do the same with its response
text.

The second record keeps only what you need to find the bug:

- `error.__traceback__` is the traceback object Python attached to the
  exception when it was raised.
- `traceback.extract_tb(...)` turns it into a list of frames, outermost call
  first.
- Each frame has `filename`, `lineno`, and `name` (the function name). It also
  has `line`, the source text, which I leave out on purpose. Source lines can
  hold literal values too.
- `type(error).__name__` gives the class name, `ValueError`, without its
  message.

You still know the kind of error and the exact line. Reproduce it locally to
see the rest.

## Find this in the starter

- `api/services/entry_service.py`: `logger = logging.getLogger(__name__)` at
  the top, `DEBUG` before each database call, and `INFO` only after a write
  succeeds, such as `"Entry %s created"`.
- `api/routers/journal_router.py`, `_log_analysis_failure`: the same
  `traceback.extract_tb(error.__traceback__)` pattern as `failure.py`. It logs
  the exception type, request ID, and code locations at `ERROR`, but not the
  exception text.
- `api/logging_config.py`, `configure_logging`: the function you complete in
  Task 3. Its docstring names the `basicConfig` behavior from the warning above.
- `api/main.py`, `lifespan`: calls `configure_logging()` once at startup, the
  single configuration point for every module logger.
- `tests/test_logging.py`: uses `caplog` to check exact messages and to assert
  that journal text never appears in the output.

Compare the two records in `failure.py` one more time: `logger.exception`
dumped the phone number into the log, while the `extract_tb` record kept
the error type and exact stack locations without touching the message.
With the FastAPI side covered, the next lessons set up PostgreSQL in a
dev container and teach you to query it from SQL and Python.
