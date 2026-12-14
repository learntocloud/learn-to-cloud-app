A module is one `.py` file. A package is a folder of modules. Imports are how
one file uses code from another. The Journal Starter is a package called
`api` with smaller packages inside it, and every file starts with imports such
as `from api.models.entry import Entry`. When you understand how Python finds
those names, you also understand why you start the API with
`uv run uvicorn api.main:app` from the project folder.

Work in the `tasks-app` project. You need `task.py` from the Classes lesson
and `store.py` from the Abstract base classes lesson.

## Turn files into a package

Move the task code into a package folder called `tasks`:

```bash
mkdir tasks
touch tasks/__init__.py
mv task.py tasks/models.py
mv store.py tasks/store.py
```

`tasks/store.py` still has the old import. Change its `from task import Task`
line to:

```python
from tasks.models import Task
```

The main files now look like this:

```text
tasks-app/
├── main.py
├── pyproject.toml
└── tasks/
    ├── __init__.py
    ├── models.py
    └── store.py
```

`__init__.py` marks the folder as a regular package. It can be empty. In an
import, each dot is a folder level: `tasks.models` is `tasks/models.py`.
Earlier practice files such as `try_task.py` still use the old import, so they
stop working. That is expected.

Always import from the package name at the top, as in
`from tasks.models import Task`. This is an **absolute import**. It works the same from every file
in the project, and it is the style the starter uses.

## Know who is running: __name__

Every module has a `__name__` variable. Save this as `tasks/service.py`:

```python
from tasks.models import Task
from tasks.store import MemoryTaskStore, TaskStore

print(f"Loading {__name__}")


class TaskService:
    """Task rules. Works with any TaskStore."""

    def __init__(self, store: TaskStore) -> None:
        self.store = store
        self._next_id = 1

    def create(self, title: str) -> str:
        task_id = f"t{self._next_id}"
        self._next_id += 1
        self.store.add(task_id, Task(title.strip()))
        return task_id


if __name__ == "__main__":
    service = TaskService(MemoryTaskStore())
    print(service.create("Try the package"))
```

Run it two ways:

```bash
uv run python -m tasks.service
uv run python -c "from tasks.service import TaskService; print(TaskService)"
```

```output
Loading __main__
t1
Loading tasks.service
<class 'tasks.service.TaskService'>
```

Importing a module runs all of its top-level code once. When you run a module
directly, its `__name__` is `"__main__"`. When another file imports it,
`__name__` is its dotted path, `tasks.service`. The
`if __name__ == "__main__":` block only runs in the first case. Use it for
code that should run as a script but not on import.

The dotted path in `__name__` is also why the starter writes
`logger = logging.getLogger(__name__)`. Each log line then says which module
it came from. The Logging lesson covers that.

## Run from the project root

`python -m tasks.service` runs a module by its dotted name. Compare it with
running the file by path:

```bash
uv run tasks/service.py
```

```output
Traceback (most recent call last):
  File "/home/you/tasks-app/tasks/service.py", line 1, in <module>
    from tasks.models import Task
ModuleNotFoundError: No module named 'tasks'
```

Python searches for imports starting in the folder of the script it runs.
Here that is `tasks/`, which has no `tasks` folder inside it. With `-m`,
Python searches from your current directory, the project root, where `tasks/`
lives.

The rule: run commands from the project root, and refer to modules by their
dotted names.

## What api.main:app means

A server such as Uvicorn takes a `module:attribute` string. It imports the
module, then looks up the attribute. Try it with the `tasks` package. The
`--with` flag adds Uvicorn for this one command without adding it to your
project:

```bash
uv run --with uvicorn uvicorn tasks.service:app
```

```output
Loading tasks.service
ERROR:    Error loading ASGI app. Attribute "app" not found in module "tasks.service".
```

Uvicorn imported `tasks.service`, so the `Loading` line printed. Then it found
no `app` in that module. For the starter, `uv run uvicorn api.main:app` is the
same as `from api.main import app`. It must run from the project root, so the
`api` package is found.

## Re-export names in __init__.py

`__init__.py` runs the first time anything in the package is imported. You
can use it to offer short imports. Replace `tasks/__init__.py` with this:

```python
from tasks.models import Task
from tasks.store import MemoryTaskStore, TaskStore

__all__ = ["MemoryTaskStore", "Task", "TaskStore"]
```

Now replace `main.py` with this:

```python
from tasks import MemoryTaskStore
from tasks.service import TaskService as Service

service = Service(MemoryTaskStore())
print(service.create("Run main.py"))
print(service.create("Run it again"))
```

```bash
uv run main.py
```

```output
Loading tasks.service
t1
t2
```

`from tasks import MemoryTaskStore` works because `__init__.py` imported it.
`__all__` lists the names the package offers. `as` gives an imported name a
local alias. The starter imports a module-level `router` as `journal_router`,
so the name says which router it is.

## pyproject.toml and uv run

`pyproject.toml` lists what your project needs. The starter has two lists:

```text
[project]
dependencies = [
    "fastapi",
    "uvicorn",
    "asyncpg",
    ...
]

[dependency-groups]
dev = [
    "pytest>=9.0.2",
    "pytest-asyncio",
    ...
]
```

`dependencies` are what the API needs to run. The `dev` group holds tools you
use while you build, such as pytest. `uv add NAME` and `uv add --dev NAME`
write to these lists. `uv sync` installs both into `.venv`. `uv run` syncs
first, then runs your command with `.venv`, so `uvicorn` and `pytest` are
found without activating anything.

> [!NOTE]
> Group imports in this order, with a blank line between groups: the standard
> library, third-party packages, then your own package. Ruff's import sorting,
> which the starter runs, enforces that order.

## Find this in the starter

- `api/models/__init__.py`: an empty file that makes `models` a package, so `from api.models.entry import Entry` works.
- `api/__init__.py`: imports `Entry`, `DatabaseInterface`, `PostgresDB`, `EntryService`, and `journal_router`, and lists them in `__all__`.
- `api/main.py`: `from api.routers.journal_router import router as journal_router` uses an alias, and `app = FastAPI(...)` is the attribute that `api.main:app` names.
- `scripts/verify_llm.py`: ends with `if __name__ == "__main__":` so the check runs only when you run the script.
- `pyproject.toml`: `dependencies` and `[dependency-groups] dev` list what `uv sync` installs.

Confirm `uv run python -m tasks.service` prints `t1` and `from tasks import Task`
works from `main.py`, and notice why `uv run tasks/service.py` failed:
Python searches imports from the script's directory unless you run a
module from the project root. Now that your code lives in a proper
package, write automated tests for it with `pytest`.
