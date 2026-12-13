A type hint says what kind of value a variable, parameter, or return value
should hold. Python itself does not enforce hints, but your editor, type
checkers, FastAPI, and Pydantic all read them. In the Journal Starter, hints
decide which JSON fields an endpoint accepts and which values are rejected.
You need to read them fluently.

The next six lessons share one new practice project, a small task tracker.
Create it next to `python-practice`, not inside it:

```bash
cd ~
uv init --no-package --python 3.14 tasks-app
cd tasks-app
```

Run each file with `uv run FILE.py`.

## Annotate parameters and return values

You met this form in the Functions lesson. The type goes after a colon, and
the return type goes after `->`. Save this as `hints.py`:

```python
def add_task(tasks: list[str], title: str) -> int:
    """Add a task and return the new count."""
    tasks.append(title)
    return len(tasks)


todo: list[str] = []
print(add_task(todo, "Write tests"))
print(add_task(todo, 42))
print(todo)
```

```output
1
2
['Write tests', 42]
```

The second call passes a number where the hint says `str`, and Python runs it
anyway. Hints are notes for tools, not checks at runtime. A function that
returns nothing uses `-> None`.

Collection hints name what is inside:

| Hint | Meaning |
| --- | --- |
| `list[str]` | A list of strings. |
| `dict[str, str]` | A dictionary with string keys and string values. |
| `dict[str, object]` | String keys, values of any type. |
| `tuple[str, str]` | Exactly two strings. |

## Allow None with X | None

Many functions return a value or nothing. Write that as `X | None`. Save this
as `lookup.py`:

```python
def find_task(tasks: dict[str, str], task_id: str) -> str | None:
    """Return the task title, or None if the ID is unknown."""
    return tasks.get(task_id)


tasks = {"t1": "Write tests", "t2": "Read the docs"}

title = find_task(tasks, "t9")
if title is None:
    print("No task t9")
else:
    print(title.upper())
```

```output
No task t9
```

The hint is a warning to the caller: check for `None` before you use the
result. Use `is None`, not `== None`. Inside the `else` branch, tools know
`title` is a `str`.

You see the same shape on parameters with a default of `None`, as in
`client: Client | None = None`. It means "pass one in, or I make my own".

## Limit values with Literal

`Literal` lists the exact values allowed. Save this as `priority.py`:

```python
from typing import Literal

Priority = Literal["low", "medium", "high"]


def label(title: str, priority: Priority = "medium") -> str:
    """Return a task title with its priority."""
    return f"[{priority}] {title}"


print(label("Write tests", "high"))
print(label("Read the docs"))
print(label("Fix bug", "urgent"))
```

```output
[high] Write tests
[medium] Read the docs
[urgent] Fix bug
```

`Priority = ...` is a **type alias**: a short name for a longer hint. Python
again runs the bad call. Pydantic is different. It rejects `"urgent"` for a
`Literal` field, and FastAPI turns that into a `422` response. You see that in
the FastAPI lessons.

## Attach extra rules with Annotated

`Annotated[type, extra]` is a normal type plus metadata. Python ignores the
metadata, but libraries can read it. Save this as `annotated.py`:

```python
from typing import Annotated

Title = Annotated[str, "1 to 100 characters"]


def rename(task_id: str, title: Title) -> str:
    """Return a confirmation message."""
    return f"{task_id} is now {title!r}"


print(rename("t1", ""))
```

```output
t1 is now ''
```

To Python and to a type checker, `Title` is just `str`, so the call with an
empty title runs. The metadata is there for libraries. Pydantic and FastAPI read it:

| Starter code | Who reads the metadata |
| --- | --- |
| `Annotated[str, StringConstraints(min_length=1)]` | Pydantic, to check the text. |
| `Annotated[EntryService, Depends(get_entry_service)]` | FastAPI, to build the value for you. |

The Request bodies and Pydantic validation lesson and the Dependency
injection lesson cover them. For now, read `Annotated[X, ...]` as "an `X`, with extra instructions for a library".

## Check hints with a type checker (optional)

A type checker reads your code without running it and reports mismatches. The
Journal Starter uses Pyright. Add it as a development tool:

```bash
uv add --dev pyright
```

Save this as `careless.py`. It forgets the `None` check:

```python
from lookup import find_task

tasks = {"t1": "Write tests"}
title = find_task(tasks, "t1")
print(title.upper())
```

```bash
uv run pyright careless.py
```

```output
/home/you/tasks-app/careless.py
  /home/you/tasks-app/careless.py:5:13 - error: "upper" is not a known attribute of "None" (reportOptionalMemberAccess)
1 error, 0 warnings, 0 informations
```

The code runs fine today because `t1` exists. Pyright still flags it, because
some other ID returns `None` and crashes. Run `uv run pyright` with no file
name to check the whole project. It also flags `add_task(todo, 42)` and
`label("Fix bug", "urgent")`.

> [!TIP]
> VS Code's Pylance extension runs the same checks as you type. Hover over a
> name to see its type.

## Find this in the starter

- `api/models/entry.py`: `sentiment: Literal["positive", "negative", "neutral"]` limits the analysis to three values, and `AnalysisText = Annotated[str, StringConstraints(...)]` is a type alias with Pydantic rules attached.
- `api/repositories/interface_repository.py`: `async def get_entry(self, entry_id: str) -> Entry | None` tells callers to handle a missing entry.
- `api/services/llm_service.py`: `client: AsyncOpenAI | None = None` lets tests pass a client, and `-> dict[str, object]` describes the return value.
- `api/routers/journal_router.py`: `EntryServiceDependency = Annotated[EntryService, Depends(get_entry_service)]` is an alias that FastAPI reads.
- `pyproject.toml`: the `[tool.pyright]` table configures the type checker for the project.

You are done when you can annotate a function's parameters and return value,
return `X | None` and check the result with `is None`, explain what `Literal`
and `Annotated` add, and read every hint in `interface_repository.py` aloud in
plain words.
