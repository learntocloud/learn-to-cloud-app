A function is a named block of code you can run again and again. You give it
inputs, and it can hand back a result. Every FastAPI endpoint is a function,
every database call goes through a function, and every test is a function.
This lesson covers the parts of functions that real API code uses every
day.

Work in your `python-practice` project and run each file with
`uv run FILE.py`.

## Define and call a function

Save this as `greeting.py`:

```python
def greet(name):
    """Print a short greeting."""
    print(f"Hello, {name}.")


greet("Ada")
greet("Grace")
```

```output
Hello, Ada.
Hello, Grace.
```

`def` starts the definition. The indented lines are the body. They run only
when you call the function. The string in triple quotes is a docstring. It
says what the function does in one line, and editors show it when you hover
over the name. Two blank lines around a top-level function is the standard
Python style.

`name` is a parameter: the name the function uses for an input. `"Ada"` is
an argument: the actual value you pass in a call.

## Return values

`print()` shows a value to a person. `return` hands a value back to the code
that called the function, so you can use it:

```python
def minutes(hours):
    """Convert hours to minutes."""
    return hours * 60


total = minutes(2) + minutes(0.5)
print(total)


def log_only(message):
    print(message)


result = log_only("saved")
print(result)
```

```output
150.0
saved
None
```

A function without `return` gives back `None`. If you see `None` where you
expected a value, look for a missing `return`.

`return` also ends the function right away. That lets you stop as soon as
you have the answer:

```python
def find_task(tasks, task_id):
    """Return the task with this ID, or None."""
    for task in tasks:
        if task["id"] == task_id:
            return task
    return None


tasks = [
    {"id": "t1", "title": "Renew TLS cert"},
    {"id": "t2", "title": "Patch servers"},
]
print(find_task(tasks, "t2"))
print(find_task(tasks, "t9"))
```

```output
{'id': 't2', 'title': 'Patch servers'}
None
```

The caller checks the result with `is None`, as in the If statements
lesson. "Return the thing, or `None` when it is not there" is the most
common shape for a lookup function.

## Positional, keyword, and default arguments

Python matches arguments to parameters in two ways. Positional arguments
match by order. Keyword arguments match by name, so order does not matter.
A default value makes a parameter optional:

```python
def describe(title, status="open"):
    """Return one line about a task."""
    return f"{title} [{status}]"


print(describe("Renew TLS cert"))
print(describe("Patch servers", "done"))
print(describe(status="blocked", title="Rotate keys"))
```

```output
Renew TLS cert [open]
Patch servers [done]
Rotate keys [blocked]
```

Parameters with defaults must come after parameters without them. I use
keyword arguments whenever a call has more than two arguments, or when a
bare value would be unclear. In `httpx.Timeout(60.0, connect=5.0)`, the
keyword tells you which number is the connect timeout.

## Type hints on functions

Real code adds a type hint to each parameter and a return type after `->`:

```python
def word_count(text: str) -> int:
    """Count the words in a piece of text."""
    return len(text.split())


def announce(title: str, done: bool = False) -> None:
    """Print a status line."""
    state = "done" if done else "open"
    print(f"{title}: {state}")


print(word_count("Renew the TLS cert before Friday"))
announce("Renew TLS cert")
announce("Patch servers", done=True)
```

```output
6
Renew TLS cert: open
Patch servers: done
```

`-> None` says the function returns nothing useful. Python does not check
hints when the code runs. Your editor does, and FastAPI reads them to
validate requests. The Type hints lesson covers the rest.

## Keyword-only parameters

A bare `*` in the parameter list means "every parameter after this must be
passed by name." Save this as `keyword_only.py`:

```python
def retry(task_id: str, *, attempts: int, delay: float = 1.0) -> str:
    """Describe a retry plan."""
    return f"{task_id}: {attempts} attempts, {delay}s apart"


print(retry("t1", attempts=3))
print(retry("t1", attempts=3, delay=0.5))
print(retry("t1", 3))
```

```output
t1: 3 attempts, 1.0s apart
t1: 3 attempts, 0.5s apart
Traceback (most recent call last):
  File "/home/you/python-practice/keyword_only.py", line 8, in <module>
    print(retry("t1", 3))
          ~~~~~^^^^^^^^^
TypeError: retry() takes 1 positional argument but 2 were given
```

Use this when two arguments have similar types and a caller could swap them
by mistake. The name at the call site removes the doubt.

## Unpack a dictionary into arguments

`**` before a dictionary in a call passes each pair as a keyword argument:

```python
def create_task(title: str, status: str, priority: int) -> dict:
    """Return a new task dictionary."""
    return {"title": title, "status": status, "priority": priority}


data = {"title": "Rotate keys", "status": "open", "priority": 1}
print(create_task(**data))
print(create_task(**{**data, "priority": 5}))
```

```output
{'title': 'Rotate keys', 'status': 'open', 'priority': 1}
{'title': 'Rotate keys', 'status': 'open', 'priority': 5}
```

`create_task(**data)` is the same as
`create_task(title="Rotate keys", status="open", priority=1)`. The second
call merges a change in first, as in the Dictionaries lesson. Tests use this
to build an object from a dictionary of sample data.

## Functions are values

A function name without parentheses is the function itself. You can pass
it to another function, which calls it later:

```python
def shout(text: str) -> str:
    return text.upper()


def apply(func, value):
    """Call func with value and return the result."""
    return func(value)


print(apply(shout, "ok"))
print(apply(lambda text: text.title(), "renew cert"))
print(shout)

tasks = [
    {"title": "Patch servers", "priority": 2},
    {"title": "Renew TLS cert", "priority": 1},
    {"title": "Rotate keys", "priority": 3},
]
by_priority = sorted(tasks, key=lambda task: task["priority"], reverse=True)
print([task["title"] for task in by_priority])
```

```output
OK
Renew Cert
<function shout at 0xffa7869e7060>
['Rotate keys', 'Patch servers', 'Renew TLS cert']
```

Your memory address is different. `apply(shout, "ok")` passes `shout`, not
`shout()`. `apply` decides when to call it.

`lambda` makes a small function with no name, in one expression. The part
before the colon lists the parameters. The part after is the return value.
`key=` tells `sorted()` what to sort by. `lambda: []`, with no parameters,
is a function that returns a new empty list each time it runs. Libraries
ask for functions like this when they need a fresh default value.

Frameworks lean on this idea. You hand FastAPI a function, and FastAPI
calls it when a request arrives. A line that starts with `@` above a `def`
is a decorator. It passes the function to other code as soon as Python
defines it. Later lessons explain the ones the starter uses.

> [!TIP]
> A leading underscore, as in `_build_row`, marks a helper that only this
> file should call. Python does not enforce it, but readers and tools
> respect it.

## Find this in the starter

- `api/logging_config.py` defines
  `configure_logging(level: int = logging.INFO) -> None`, a function with a
  typed default argument and a docstring.
- `api/repositories/postgres_repository.py` puts a bare `*` before
  `updated_at` in `update_entry`, so callers must write `updated_at=` by
  name.
- `api/routers/journal_router.py` passes `get_database` to `Depends()`
  without parentheses, and `_log_analysis_failure` is an underscore helper.
- `api/models/entry.py` uses `default_factory=lambda: datetime.now(UTC)` so
  each analysis gets a fresh timestamp.
- `tests/test_models.py` builds models with `EntryCreate(**data)`, and
  `tests/test_service.py` sorts with `key=lambda e: (e.created_at, e.id)`.

You are done when you can write a typed function with a default value and
a one-line docstring, explain why a function without `return` gives back
`None`, return early from a loop, call a function with keyword arguments,
explain the `TypeError` from a keyword-only parameter, pass a dictionary
with `**`, and sort a list of dictionaries with `key=lambda`.
