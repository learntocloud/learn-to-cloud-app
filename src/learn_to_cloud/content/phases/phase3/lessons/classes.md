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

## Properties, static methods, and class methods

Three decorators change how a method behaves. Save this as `board.py`:

```python
from typing import Self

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

    @property
    def remaining(self) -> int:
        return len([task for task in self.tasks if not task.done])

    @staticmethod
    def clean_title(text: str) -> str:
        return " ".join(text.split()).capitalize()

    @classmethod
    def from_titles(cls, name: str, titles: list[str]) -> Self:
        board = cls(name)
        board.open()
        for title in titles:
            board.tasks.append(Task(cls.clean_title(title)))
        return board


board = TaskBoard.from_titles("Week 1", ["  write   TESTS", "read the docs"])
board.tasks[0].done = True
print([task.title for task in board.tasks])
print(board.remaining)
print(TaskBoard.clean_title("  ship   it "))

empty = TaskBoard("Week 2")
print(empty.remaining)
```

```output
['Write tests', 'Read the docs']
1
Ship it
Traceback (most recent call last):
  ...
RuntimeError: Call open() before using the board
```

| Decorator | First parameter | Use it for |
| --- | --- | --- |
| `@property` | `self` | A method you read like an attribute: `board.remaining`, with no `()`. |
| `@staticmethod` | none | A helper that belongs with the class but needs no object. |
| `@classmethod` | `cls`, the class itself | Code that works on the class, such as another way to build an instance. |

A leading underscore, as in `_tasks`, means "private: use it only inside this
class". Python does not enforce it. The `tasks` property is the public way in.
It checks that the board is ready and fails with a clear message if not. The
Exceptions lesson covers `raise`.

`Self` in `-> Self` means "an instance of this class". `from_titles` calls
`cls(name)` instead of `TaskBoard(name)`, so it also works for child classes.

## Inheritance and super()

A new class can build on an existing one. The new class is the **child**, and
it gets every attribute and method of the **parent**. Save this as
`recurring.py`:

```python
from task import Task


class RecurringTask(Task):
    """A task that comes back every few days."""

    def __init__(self, title: str, every_days: int, priority: str = "medium") -> None:
        super().__init__(title, priority)
        self.every_days = every_days

    def summary(self) -> str:
        """Return the parent summary plus the schedule."""
        return f"{super().summary()} every {self.every_days} days"


review = RecurringTask("Review notes", 7)
review.add_tag("habit")
print(review.summary())
print(review.tags)
print(isinstance(review, Task))
```

```output
[ ] Review notes (medium) every 7 days
['habit']
True
```

The parent goes in parentheses after the class name. `super()` gives you the
parent's version of a method. The child's `__init__` calls the parent's
`__init__` first, so `title`, `tags`, and the rest get set up. Then it adds
`every_days`.

`add_tag` comes from the parent unchanged. `summary` is **overridden**: the
child defines its own version and reuses the parent's through
`super().summary()`. `isinstance` confirms a `RecurringTask` is also a `Task`.

## Classes you inherit from libraries

Most classes in the starter inherit from a library class. In
`class EntryCreate(BaseModel)`, `EntryCreate` is a child of Pydantic's
`BaseModel`. Its attributes
are declared with type hints, and `BaseModel` supplies `__init__` and the
validation. The Request bodies lesson covers Pydantic models in depth.

## Find this in the starter

- `api/repositories/postgres_repository.py`: `PostgresDB.__init__` stores `self._pool = None`, and the `pool` property raises `RuntimeError` until the pool is open.
- `api/repositories/postgres_repository.py`: `@staticmethod def _entry_from_row(row)` turns a database row into an `Entry` without needing `self`.
- `api/services/entry_service.py`: `EntryService.__init__(self, db)` stores the database on `self.db`, and every method uses it.
- `api/config.py`: each `@field_validator` sits on a `@classmethod`, so its first parameter is `cls`.
- `api/models/entry.py`: `class Entry(BaseModel)` and the other models inherit from `BaseModel`.

Look back at `TaskBoard.tasks` and compare it with `PostgresDB.pool` in
the starter: wrapping a private `_pool` attribute in a `@property` lets
every caller read `self.pool` cleanly while failing fast with a clear
`RuntimeError` if nobody opened it first. Next, use abstract base
classes to define an interface that lets your service layer work with
any store.
