In Phase 0 you ran a few lines of Python. Now you set up Python the way you
will use it for the rest of Learn to Cloud. By the end of this lesson you
have a Python project, a script that runs, and VS Code connected to the
right interpreter.

I use `uv` for all of this. `uv` is one tool that installs Python versions,
creates projects, manages packages, and runs your code. The Journal Starter
capstone uses it, so the commands you learn here are the ones you type there.

Use an Ubuntu terminal, native or in WSL. On macOS, the commands are the
same.

A virtual environment is a private folder of packages for one project. It
keeps the packages for project A away from project B. `uv` creates it for
you, in a folder named `.venv`, the first time you run code.

## Install uv

Use the official installer from the
[uv documentation](https://docs.astral.sh/uv/getting-started/installation/):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

The installer puts `uv` in `~/.local/bin`. Close the terminal and open a new
one so your shell finds it. If you skip this, you see
`uv: command not found`. Then check it:

```bash
uv --version
```

```output
uv 0.13.6
```

Your version number can be different. Any recent version works.

## Install Python

The Journal Starter needs Python 3.14. Let `uv` install it:

```bash
uv python install 3.14
uv python list --only-installed
```

The second command lists every Python that `uv` can find. Ubuntu already
includes a system Python that the operating system uses. Do not remove it or
install packages into it. `uv` keeps its own copies separate.

## Create a project

A project is a folder with a `pyproject.toml` file. That file holds the
project name, the Python version, and the packages the project needs:

```bash
cd ~
uv init --no-package --python 3.14 python-practice
cd python-practice
ls -A
```

```output
.git  .gitignore  .python-version  README.md  main.py  pyproject.toml
```

`--no-package` gives you a simple layout with a `main.py` file, the same flat
layout the Journal Starter uses. `--python 3.14` pins the version in
`.python-version`. `uv init` also ran `git init`, so this is already a Git
repository. Use this project for every example in the Python lessons.

Run the starter file:

```bash
uv run main.py
```

```output
Using CPython 3.14.4
Creating virtual environment at: .venv
Hello from python-practice!
```

The first run creates `.venv`. Later runs print only the last line. If your
system already has Python 3.14, the first line can say
`interpreter at: /usr/bin/python3.14` instead. That is fine. `uv` installs
packages into `.venv`, never into the system Python.

`uv run` always uses the project's Python and the packages in `.venv`. You
never need to activate the environment by hand.

## Try the REPL

The REPL is an interactive Python prompt. REPL means read, evaluate, print,
loop. Use it to test one line of code:

```bash
uv run python
```

```python
>>> 2 + 3
5
>>> "tasks".upper()
'TASKS'
>>> exit()
```

The REPL prints the value of each expression for you. A script prints
nothing unless you call `print()`.

## Write and run a script

Create `hello.py` in the project folder with `nano hello.py` or your editor:

```python
import sys

print("Hello from my first Python script.")
print(f"Running on Python {sys.version_info.major}.{sys.version_info.minor}")
```

```bash
uv run hello.py
```

```output
Hello from my first Python script.
Running on Python 3.14
```

`import sys` loads a module from the standard library. `sys.version_info`
holds the version of the Python that runs your script. If you see `3.14`,
`uv` used the right one.

## Add packages

`uv add` installs a package and records it in `pyproject.toml`. Add `--dev`
for tools you need only while you develop, such as a test runner:

```bash
uv add httpx
uv add --dev pytest
cat pyproject.toml
```

```output
[project]
name = "python-practice"
version = "0.1.0"
description = "Add your description here"
readme = "README.md"
requires-python = ">=3.14"
dependencies = [
    "httpx>=0.29.0",
]

[dependency-groups]
dev = [
    "pytest>=9.2.0",
]
```

Your version numbers can be different. `uv` also wrote `uv.lock`. The lock
file records the exact version of every package, including the packages
your packages need. Commit it, so everyone who clones the project gets the
same versions. Do not commit `.venv`. The `.gitignore` from `uv init`
already excludes it.

When you clone a project that has a `pyproject.toml`, you do not add
packages one by one. Run one command:

```bash
uv sync
```

`uv sync` creates `.venv` if it is missing and installs everything in the
lock file, including the `dev` group. This is the first command you run in
the Journal Starter.

## Set up VS Code

You installed VS Code in Phase 1. Open the project from your terminal:

```bash
code .
```

On WSL, this needs the WSL extension from Phase 1. The window then shows
**WSL: Ubuntu** in the bottom-left corner. If VS Code asks whether you trust
the authors of the files in this folder, select **Yes**. The Python
extension does not run in an untrusted folder.

Add Python support in that window:

1. Open the Extensions view with `Ctrl+Shift+X`.
2. Search for **Python**.
3. Install the extension published by Microsoft. It also installs Pylance,
   the Python Debugger, and Python Environments.

Open the Command Palette with `Ctrl+Shift+P`. Run **Python: Select
Interpreter**. Pick the entry that points to `./.venv/bin/python`. VS Code
often selects it for you when it finds `.venv`.

Open `hello.py`. Select the **Run Python File** button in the top-right
corner of the editor. The output shows in the terminal panel.

> [!WARNING]
> If VS Code underlines `import` lines in red for packages you added, it
> probably uses the wrong interpreter. Run **Python: Select Interpreter**
> again and pick `.venv`.

On macOS, use `Cmd` instead of `Ctrl` for these shortcuts.

## Find this in the starter

- `pyproject.toml` has `requires-python = ">=3.14"`, a `dependencies` list
  with `fastapi`, `asyncpg`, and `openai`, and a `[dependency-groups]` `dev`
  list with `pytest` and `ruff`. It is the same shape as your file.
- `uv.lock` is committed next to it, so `uv sync` installs the exact versions
  the tests expect.
- `.vscode/settings.json` sets `python.defaultInterpreterPath` to the
  project's `.venv`, the same interpreter you picked by hand.
- `.devcontainer/devcontainer.json` lists `ms-python.python` under
  `extensions`, the Python extension you just installed.

Before you move on, check your setup in a fresh terminal: `uv --version`
works, `uv run hello.py` prints `Running on Python 3.14`, `pyproject.toml`
lists `httpx` and a `dev` group with `pytest`, `uv.lock` sits next to it,
and VS Code points at `./.venv/bin/python`. Next, you will use this
`python-practice` project to work with variables, strings, and numbers.
