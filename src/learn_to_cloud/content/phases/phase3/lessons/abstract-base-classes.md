An abstract base class, or ABC, is a class that describes what methods a
family of classes must have, without saying how they work. You cannot make an
object from it directly. You make objects from child classes that fill in
every method. The Journal Starter uses one to describe its database, so the
rest of the code never depends on PostgreSQL directly.

Work in the `tasks-app` project. You need `task.py` from the Classes lesson.

## Define an interface

An **interface** is a list of methods that callers can rely on. In Python you
write one as an ABC. Save this as `store.py`:

```python
from abc import ABC, abstractmethod

from task import Task


class TaskStore(ABC):
    """Where tasks are saved. Each subclass decides how."""

    @abstractmethod
    def add(self, task_id: str, task: Task) -> None:
        """Save a task under an ID."""

    @abstractmethod
    def get(self, task_id: str) -> Task | None:
        """Return the task, or None if the ID is unknown."""

    @abstractmethod
    def delete(self, task_id: str) -> bool:
        """Delete a task and report whether it existed."""


class MemoryTaskStore(TaskStore):
    """Keeps tasks in a dictionary. Everything is lost when the program stops."""

    def __init__(self) -> None:
        self._tasks: dict[str, Task] = {}

    def add(self, task_id: str, task: Task) -> None:
        self._tasks[task_id] = task

    def get(self, task_id: str) -> Task | None:
        return self._tasks.get(task_id)

    def delete(self, task_id: str) -> bool:
        return self._tasks.pop(task_id, None) is not None
```

| Part | What it does |
| --- | --- |
| `class TaskStore(ABC)` | Makes `TaskStore` abstract by inheriting from `ABC`. |
| `@abstractmethod` | Marks a method that every child class must define. |
| Docstring as the body | An abstract method needs a body. A docstring is enough. You also see `pass` used for this. |
| `class MemoryTaskStore(TaskStore)` | A **concrete** class: it defines every abstract method, so you can use it. |

The hints are part of the contract, even though Python does not check them
at runtime. `get` returns `Task | None`, so every
store must return `None` for a missing ID. `delete` returns `bool`, so every
store must report whether something was deleted.

## What Python checks when you create an object

Save this as `try_store.py`:

```python
from store import MemoryTaskStore, TaskStore
from task import Task

store = MemoryTaskStore()
store.add("t1", Task("Write tests"))
found = store.get("t1")
if found is not None:
    print(found.summary())
print(store.delete("t1"), store.delete("t1"))
print(isinstance(store, TaskStore))

TaskStore()
```

```output
[ ] Write tests (medium)
True False
True
Traceback (most recent call last):
  File "/home/you/tasks-app/try_store.py", line 12, in <module>
    TaskStore()
    ~~~~~~~~~^^
TypeError: Can't instantiate abstract class TaskStore without an implementation for abstract methods 'add', 'delete', 'get'
```

The concrete store works. The second `delete` returns `False` because the task
is already gone. The abstract class refuses to be created.

A child that forgets a method fails the same way. Save this as `half_done.py`:

```python
from store import TaskStore
from task import Task


class HalfDoneStore(TaskStore):
    def add(self, task_id: str, task: Task) -> None:
        print(f"Saving {task_id}")


HalfDoneStore()
```

```output
TypeError: Can't instantiate abstract class HalfDoneStore without an implementation for abstract methods 'delete', 'get'
```

The error happens when you create the object, not later when some request
finally calls `get`.

An ABC checks only that each method name exists. It does not compare
parameters, return types, or `async`. A type checker such as Pyright catches a
wrong signature, and tests catch wrong results. The starter's abstract methods
are `async def`, and Pyright reports a child class that drops the `async`.

## Code against the interface

The benefit shows up in code that *uses* the interface. The starter's service
asks for `DatabaseInterface`, not for `PostgresDB`:

```python
class EntryService:
    def __init__(self, db: DatabaseInterface) -> None:
        self.db = db
```

`EntryService` only calls the methods the interface lists. Production passes a
`PostgresDB`. Tests pass a fake that needs no database. The Dependency
injection lesson shows how to pass in that fake.

The standard library has ABCs too. `collections.abc.Mapping` describes any
read-only, dictionary-like object. A parameter hinted `Mapping[str, str]` says
"give me something dict-like; I only read it." A plain `dict` qualifies.

## Find this in the starter

- `api/repositories/interface_repository.py`: `class DatabaseInterface(ABC)` lists six `@abstractmethod` methods, such as `get_entry` returning `Entry | None` and `delete_entry` returning `bool`.
- `api/repositories/postgres_repository.py`: `class PostgresDB(DatabaseInterface)` is the concrete class that implements each method with SQL.
- `api/services/entry_service.py`: `EntryService.__init__(self, db: DatabaseInterface)` asks for the interface, not for `PostgresDB`.
- `api/routers/journal_router.py`: `get_database` is declared to return `DatabaseInterface`.
- `api/repositories/interface_repository.py`: `update_entry` takes `changes: Mapping[str, str]`.

Next, look at exceptions so your classes and services can report failures
cleanly instead of crashing.
