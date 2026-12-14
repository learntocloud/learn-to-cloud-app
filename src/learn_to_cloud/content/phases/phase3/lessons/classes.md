A class bundles data and the functions that work on that data into one
thing. You define the class once, then make as many objects from it as you
need. The Journal Starter is built from classes: every request and response
shape, the database code, and the service layer. This lesson covers the class
features the starter uses.

Work in the `tasks-app` project from the Type hints lesson.

## Define a class

Save this as `task.py`:

```python
class Task:
    """One item on a to-do list."""

    def __init__(self, title: str, priority: str = "medium") -> None:
        self.title = title
        self.priority = priority
        self.done = False
        self.tags: list[str] = []

    def add_tag(self, tag: str) -> None:
        """Add a tag if it is not already there."""
        if tag not in self.tags:
            self.tags.append(tag)

    def summary(self) -> str:
        """Return a one-line summary."""
        mark = "x" if self.done else " "
        return f"[{mark}] {self.title} ({self.priority})"
```

Class names use `CapitalWords`. Functions inside a class are **methods**.

| Part | What it does |
| --- | --- |
| `__init__` | Runs automatically when you create an object. It sets up the starting data. |
| `self` | The object the method is working on. Python passes it for you. |
| `self.title = title` | Creates an **attribute**: a value stored on this object. |
| `self.done = False` | An attribute with a starting value that the caller does not supply. |

## Make instances

An object made from a class is an **instance**. Save this as `try_task.py`:

```python
from task import Task

tests = Task("Write tests", "high")
docs = Task("Read the docs")

tests.add_tag("python")
tests.add_tag("python")
docs.done = True

print(tests.summary())
print(docs.summary())
print(tests.tags, docs.tags)
print(type(tests))
```

```output
[ ] Write tests (high)
[x] Read the docs (medium)
['python'] []
<class 'task.Task'>
```

You call the class like a function, and Python runs `__init__`. You do not
pass `self`. Each instance keeps its own attributes, so tagging `tests` does
not touch `docs`. You read and change attributes with a dot.

## Properties and static methods

Two decorators change how a method behaves. Save this as `board.py`:

```python
from task import Task


class TaskBoard:
    """Tasks grouped under one name."""

    def __init__(self, name: str) -> None:
        self.name = name
        self._tasks: list[Task] | None = None

    def open(self) -> None:
        """Load the board's tasks."""
        self._tasks = []

    @property
    def tasks(self) -> list[Task]:
        if self._tasks is None:
            raise RuntimeError("Call open() before using the board")
        return self._tasks

    @staticmethod
    def clean_title(text: str) -> str:
        return " ".join(text.split()).capitalize()


board = TaskBoard("Week 1")
board.open()
board.tasks.append(Task(TaskBoard.clean_title("  write   TESTS")))
print([task.title for task in board.tasks])

TaskBoard("Week 2").tasks
```

```output
['Write tests']
Traceback (most recent call last):
  ...
RuntimeError: Call open() before using the board
```

| Decorator | First parameter | Use it for |
| --- | --- | --- |
| `@property` | `self` | A method you read like an attribute: `board.tasks`, with no `()`. |
| `@staticmethod` | none | A helper that belongs with the class but needs no object. |
| `@classmethod` | `cls`, the class itself | Code that works on the class. You see it under Pydantic's `@field_validator`. |

A leading underscore, as in `_tasks`, means "private: use it only inside this
class". Python does not enforce it. The `tasks` property is the public way in.
It fails with a clear message if the board is not open. The starter's
`PostgresDB.pool` works the same way.

You also see `-> Self` in the starter. `Self` from `typing` means "an instance
of this class".

## Inheritance

A new class can build on an existing one. The new class is the **child**, and
it gets every attribute and method of the **parent**. Save this as
`urgent.py`:

```python
from task import Task


class UrgentTask(Task):
    """A task that must be done first."""

    def summary(self) -> str:
        return f"URGENT {super().summary()}"


fix = UrgentTask("Fix prod", "high")
fix.add_tag("oncall")
print(fix.summary())
print(isinstance(fix, Task))
```

```output
URGENT [ ] Fix prod (high)
True
```

The parent goes in parentheses after the class name. `UrgentTask` gets
`__init__` and `add_tag` from `Task` unchanged. It **overrides** `summary` with
its own version, and `super().summary()` calls the parent's version.
`isinstance` confirms an `UrgentTask` is also a `Task`.

## Classes you inherit from libraries

Most classes in the starter inherit from a library class. In
`class EntryCreate(BaseModel)`, `EntryCreate` is a child of Pydantic's
`BaseModel`. Its attributes are declared with type hints, and `BaseModel`
supplies `__init__` and the validation. One model can also inherit from
another to add fields. The Request bodies lesson covers Pydantic models in
depth.

## Find this in the starter

- `api/repositories/postgres_repository.py`: `PostgresDB.__init__` stores `self._pool = None`, and the `pool` property raises `RuntimeError` until the pool is open.
- `api/repositories/postgres_repository.py`: `@staticmethod def _entry_from_row(row)` turns a database row into an `Entry` without needing `self`.
- `api/services/entry_service.py`: `EntryService.__init__(self, db)` stores the database on `self.db`, and every method uses it.
- `api/config.py`: each `@field_validator` sits on a `@classmethod`, so its first parameter is `cls`.
- `api/models/entry.py`: `class Entry(BaseModel)` and the other models inherit from `BaseModel`.

Next, use abstract base classes to define an interface that lets your service
layer work with any store.
