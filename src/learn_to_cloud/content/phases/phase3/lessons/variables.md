A variable is a name for a value. Every program you write for the cloud
stores values in variables: a server name, a port number, a database URL,
a line of text a user sent to your API. This lesson covers names, text, and
numbers, plus the conversions between them that trip up most beginners.

Work inside the `python-practice` project from the last lesson. Create a
file for each example, such as `variables.py`, and run it with
`uv run variables.py`. For one-line checks, use the REPL with
`uv run python`.

## Variables and names

You create a variable with `=`. Python stores the value on the right under
the name on the left:

```python
service = "tasks-api"
port = 8000
print(service)
print(port)

port = 8080
print(port)
```

```output
tasks-api
8000
8080
```

A variable holds its latest value. When you assign `8080`, the old value is
gone.

Follow these rules for names:

| Rule | Good | Bad |
| --- | --- | --- |
| Use letters, digits, and underscores only | `task_count` | `task-count` |
| Do not start with a digit | `task2` | `2task` |
| Use lowercase words joined by `_` | `max_retries` | `MaxRetries` |
| Say what the value is | `database_url` | `x` |

Names are case-sensitive. Do not use Python keywords such as `if` or
`class` as names. A leading underscore, as in `_pool`, tells other people "this is internal,
do not use it from outside." Python does not enforce it.

## Strings

A string is text. Put it in single or double quotes. I use double quotes,
which is what the Ruff formatter in the Journal Starter uses.

A method is an action that belongs to a value. You call it with a dot and
parentheses. These methods clean up and check text a user typed:

```python
raw = "   renew the TLS cert   "
print(raw.strip())
print(raw.strip().capitalize())
print("URGENT".lower())
print(raw.strip().startswith("renew"))
print(len(raw.strip()))
```

```output
renew the TLS cert
Renew the tls cert
urgent
True
18
```

`strip()` removes spaces at the start and end. `capitalize()` makes the
first letter uppercase and every other letter lowercase, so `TLS` became
`tls`. `lower()` makes everything lowercase. `startswith()` answers with
`True` or `False`. `len()` is not a method. It is a built-in function that
returns the number of characters.

Methods do not change the original string. Strings are immutable, which
means they cannot change. A method returns a new string. To keep the
result, assign it: `raw = raw.strip()`.

> [!NOTE]
> APIs strip user text all the time. A title of `"   "` looks filled in,
> but it is empty after `strip()`. Remember that when you validate input
> later in this phase.

## f-strings

An f-string puts values inside text. Put `f` before the opening quote and
an expression in curly braces:

```python
title = "renew the TLS cert"
status = "open"
print(f"{title.capitalize()} [{status}]")
print(f"Title length: {len(title)}")
```

```output
Renew the tls cert [open]
Title length: 18
```

Any expression works inside the braces, including method calls and math.
You will build error messages and combine fields with f-strings all the
time.

## Multi-line strings and repetition

Three quotes start a string that can span many lines. Code that talks to a
database uses them to keep SQL readable:

```python
query = """
SELECT * FROM tasks
WHERE status = 'open'
"""
print(query)
print("-" * 20)
print(len("a" * 300))
```

```output

SELECT * FROM tasks
WHERE status = 'open'

--------------------
300
```

The blank lines in the output are the line breaks right after and before
the triple quotes. They are part of the string. `*` on a string repeats
it. Tests use `"a" * 300` to build a value that is too long, without typing
300 characters.

## Numbers

Python has two main number types. An `int` is a whole number. A `float` has
a decimal point.

```python
print(7 + 2, 7 - 2, 7 * 2, 7**2)
print(7 / 2)
print(7 // 2)
print(7 % 2)
print(8 / 2)
print(0.1 + 0.2)
```

```output
9 5 14 49
3.5
3
1
4.0
0.30000000000000004
```

`**` is a power. `/` always returns a float, even when the result is whole,
as in `4.0`. `//` is integer division. It drops the remainder. `%` returns
only the remainder.

The last line is not a bug. Computers store most decimals as close
approximations, so do not use floats for money. Timeouts in seconds, such
as `60.0`, are a good use for floats.

## Convert between types

Every value has a type. `type()` tells you which one. Text that looks like
a number is still text. Environment variables and URL parts always arrive
as strings, so you convert them yourself:

```python
port = "5432"
print(int(port) + 1)
print(str(42) + " tasks")
print(float("60"))
print(type(port), type(int(port)))
print("Tasks: " + 3)
```

```output
5433
42 tasks
60.0
<class 'str'> <class 'int'>
Traceback (most recent call last):
  File "/home/you/python-practice/variables.py", line 6, in <module>
    print("Tasks: " + 3)
          ~~~~~~~~~~^~~
TypeError: can only concatenate str (not "int") to str
```

`int()`, `float()`, and `str()` convert a value. `+` joins two strings, but
it will not join a string and a number. Use an f-string, or convert first.
`int("abc")` fails with a `ValueError`, because the text is not a number.

## Constants and comments

A constant is a value that should not change while the program runs.
Python has no keyword for it. The convention is a name in all capitals. A
comment starts with `#`. Python ignores the rest of the line:

```python
# Matches the column size in the database.
MAX_TITLE_LENGTH = 256
DEFAULT_TIMEOUT_SECONDS = 60.0
```

Write a comment when the reason for the code is not obvious. Do not repeat
what the code already says.

You will also see names followed by a colon and a type, such as
`port: int = 8000`. That is a type hint. Python runs it the same way as
`port = 8000`. The Type hints lesson explains why FastAPI cares about them.

## Find this in the starter

- `api/routers/journal_router.py` builds `entry_text` with an f-string that
  joins the three text fields with spaces.
- `api/repositories/postgres_repository.py` writes each SQL statement, such
  as the `INSERT INTO entries` query, as a triple-quoted string.
- `api/config.py` calls `value.strip()` in `require_model` so a model name
  of only spaces counts as blank.
- `api/models/entry.py` sets `max_length=256` on `EntryText`, an `int` limit
  on string length.
- `tests/test_models.py` uses `"a" * 257` to build a value one character
  past that limit.

Try fixing `"Tasks: " + 3` two different ways in `variables.py` (with
`str(3)` and with an f-string), and verify that you can explain why
`7 / 2` returns `3.5` while `7 // 2` returns `3`. Next, you will group
multiple values into lists and process them with loops.
