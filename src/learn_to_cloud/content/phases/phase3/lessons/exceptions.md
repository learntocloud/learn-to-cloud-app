Things go wrong in every program: a key is missing, JSON is broken, or a
remote service times out. Exceptions are how Python reports those problems,
and how you handle them without crashing. An API that crashes on bad input is
an API that is down. The Journal API turns each kind of failure into the right
HTTP status code, and it does that with the tools in this lesson.

Work in the `tasks-app` project and run each file with `uv run FILE.py`.

## Read a traceback

When an exception is not handled, Python stops and prints a traceback. Save
this as `crash.py`:

```python
def priority_of(task: dict[str, str]) -> str:
    return task["priority"]


print(priority_of({"title": "Write tests"}))
```

```output
Traceback (most recent call last):
  File "/home/you/tasks-app/crash.py", line 5, in <module>
    print(priority_of({"title": "Write tests"}))
          ~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/you/tasks-app/crash.py", line 2, in priority_of
    return task["priority"]
           ~~~~^^^^^^^^^^^^
KeyError: 'priority'
```

Read a traceback from the bottom up:

1. The last line names the exception type and the message. Start there.
2. The frames above it show the chain of calls, oldest at the top.
3. Find the lowest frame in *your* code. That is usually where to look.

Here, line 2 asked for a `priority` key that the dictionary does not have.

## try, except, else, finally

Put code that might fail in `try`. Add one `except` for each error you expect.
Save this as `parse.py`:

```python
import json


def parse_task(text: str) -> dict[str, str]:
    """Turn JSON text into a task with a title."""
    try:
        data = json.loads(text)
        title = data["title"]
    except json.JSONDecodeError as error:
        print(f"Not JSON: {error}")
        return {}
    except KeyError:
        print("Missing title")
        return {}
    else:
        print(f"Parsed {title!r}")
        return data
    finally:
        print("Done.")


parse_task('{"title": "Write tests"}')
parse_task('{"title": "Write tests",}')
parse_task('{"name": "Write tests"}')
```

```output
Parsed 'Write tests'
Done.
Not JSON: Illegal trailing comma before end of object: line 1 column 24 (char 23)
Done.
Missing title
Done.
```

| Block | Runs when |
| --- | --- |
| `try` | Always. It holds the code that might fail. |
| `except` | That exception type was raised in `try`. |
| `else` | `try` finished with no exception. |
| `finally` | Always, last, even after `return`. Use it for cleanup. |

`as error` gives you the exception object, so you can show its message.

## Make your own exception class

An exception is a class. To make a new kind of error, write a child of an
existing exception class. The docstring is the whole body. Save this as
`loader.py`:

```python
import json


class InvalidTaskError(ValueError):
    """The text is not a usable task."""


def load_task(text: str) -> dict[str, str]:
    """Return a task dictionary, or raise InvalidTaskError."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise InvalidTaskError("Task text is not valid JSON") from error
    if not isinstance(data, dict) or "title" not in data:
        raise InvalidTaskError("Task needs a title")
    return data
```

`raise` stops the function and sends the exception up to the caller. A named
class lets callers catch exactly this problem. Inheriting from `ValueError`
says what kind of problem it is: a bad value.

`raise ... from error` replaces a low-level error with one that makes sense to
the caller, and keeps the original as the **cause**. Callers of `load_task`
need to know about one exception, not every way that JSON parsing can fail.

## Catch the most specific class first

Save this as `try_loader.py`:

```python
from loader import InvalidTaskError, load_task

for text in ['{"title": "Ship it"}', '["Ship it"]', "{oops"]:
    try:
        print(load_task(text))
    except InvalidTaskError as error:
        print(f"Rejected: {error}")

try:
    load_task("{oops")
except ValueError:
    print("The ValueError clause caught it")
except InvalidTaskError:
    print("This line never runs")

load_task("{oops")
```

```output
{'title': 'Ship it'}
Rejected: Task needs a title
Rejected: Task text is not valid JSON
The ValueError clause caught it
Traceback (most recent call last):
  File "/home/you/tasks-app/loader.py", line 11, in load_task
    data = json.loads(text)
  ...
json.decoder.JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "/home/you/tasks-app/try_loader.py", line 16, in <module>
    load_task("{oops")
    ~~~~~~~~~^^^^^^^^^
  File "/home/you/tasks-app/loader.py", line 13, in load_task
    raise InvalidTaskError("Task text is not valid JSON") from error
loader.InvalidTaskError: Task text is not valid JSON
```

I cut the frames from inside the `json` module. Three lessons are in this
output:

- Python checks `except` clauses from top to bottom and runs the first match.
  A parent class matches all its children. `ValueError` caught the
  `InvalidTaskError`, so the second clause never ran. Put the most specific
  class first.
- `json.JSONDecodeError` is itself a child of `ValueError`. Library errors form
  family trees too. The OpenAI SDK has `OpenAIError` at the top and more
  specific errors such as `RateLimitError` below it.
- With `from error`, the traceback shows both exceptions and the words "direct
  cause". You see the real reason even after the error was translated.

## Clean up with finally

`finally` runs whether the `try` block returns or raises. Save this as
`cleanup.py`:

```python
from loader import InvalidTaskError, load_task


def import_tasks(lines: list[str]) -> int:
    """Load every line and return how many tasks there were."""
    print("Lock taken")
    try:
        return len([load_task(line) for line in lines])
    finally:
        print("Lock released")


print(import_tasks(['{"title": "Ship it"}']))

try:
    import_tasks(['{"title": "Ship it"}', "{oops"])
except InvalidTaskError as error:
    print(f"Import failed: {error}")
```

```output
Lock taken
Lock released
1
Lock taken
Lock released
Import failed: Task text is not valid JSON
```

There is no `except` here, so the error still reaches the caller. `finally`
only makes sure the cleanup happens first. Use it to close connections and
clients you opened.

## Do not use a bare except

`except:` with no type catches everything, including Ctrl+C and your own typos.
Your program keeps going in a broken state, and you never see why.

> [!WARNING]
> Catch the specific exceptions you expect and know how to handle. If you need
> a last-resort `except Exception`, put it last, log the error, and report a
> failure. Never hide it.

## Find this in the starter

- `api/services/llm_service.py`: `class InvalidAnalysisResponseError(ValueError)` is a custom exception with only a docstring.
- `api/services/llm_service.py`: the `try`/`finally` in `analyze_journal_entry` closes the client the function created, even when the request fails.
- `api/routers/journal_router.py`: `analyze_entry` catches `APITimeoutError` and `RateLimitError` before their parent `OpenAIError`, and `except Exception` comes last.
- `api/routers/journal_router.py`: each `except` clause inside `analyze_entry` translates a provider error with `raise HTTPException(...) from e`, so the log keeps the original cause.
- `api/repositories/postgres_repository.py`: the `pool` property raises `RuntimeError` with a message that says how to fix the problem.

Keep those three habits when you handle errors: read tracebacks from the
bottom up, put specific subclasses like `InvalidTaskError` above parent
classes like `ValueError`, and use `raise ... from` with `finally`
cleanup so you never lose the real cause or leak an open client. Next,
organize these growing files into Python packages and modules.
