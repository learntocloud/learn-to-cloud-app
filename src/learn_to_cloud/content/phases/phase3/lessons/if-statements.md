So far your code runs every line, top to bottom. Real programs make
choices. Is the disk almost full? Did the request include a title? Does the
task you asked for exist? An `if` statement runs code only when a condition
is true.

Every API you write uses this. When a client asks for a record that is not
there, your code must notice and answer with an error instead of crashing.
Run each example as a file in your `python-practice` project.

## Booleans and comparisons

A condition is an expression that is either `True` or `False`. These two
values are booleans, type `bool`. Comparison operators produce them:

```python
open_tasks = 3
print(open_tasks == 3)
print(open_tasks != 3)
print(open_tasks > 5)
print(open_tasks <= 3)
print("DNS" == "dns")
print("DNS".lower() == "dns")
```

```output
True
False
False
True
False
True
```

| Operator | Meaning |
| --- | --- |
| `==` | equal to |
| `!=` | not equal to |
| `<`, `<=` | less than, less than or equal to |
| `>`, `>=` | greater than, greater than or equal to |

`=` assigns a value. `==` compares two values. Mixing them up is a classic
mistake. String comparison is case-sensitive, so lowercase both sides when
case does not matter.

## Combine conditions

`and` is true only when both sides are true. `or` is true when at least one
side is true. `not` flips a boolean. `in` checks whether a value is in a
list, a tuple, or a string, and `not in` checks the opposite:

```python
cpu = 92
memory = 40
print(cpu > 90 and memory > 90)
print(cpu > 90 or memory > 90)
print(not cpu > 90)

allowed = ("open", "done")
print("open" in allowed)
print("blocked" in allowed)
print("blocked" not in allowed)
print("cert" in "renew TLS cert")
```

```output
False
True
False
True
False
True
True
```

A tuple of allowed values with `in` is a short, readable way to say "is it
one of these?"

## if, elif, and else

Put a condition after `if` and end the line with a colon. The indented block
runs only when the condition is true. Indentation works the same way as in
loops.

```python
disk_used_percent = 85

if disk_used_percent >= 90:
    print("critical: clean up now")
elif disk_used_percent >= 80:
    print("warning: disk is filling up")
else:
    print("ok")
```

```output
warning: disk is filling up
```

Python checks each condition from the top. It runs the first block that
matches and skips the rest of the chain. That is why order matters. If you
put `>= 80` first, a disk at 95 percent only gets a warning.

`elif` means "else if." You can have as many as you need. `else` is
optional. It runs when nothing above it matched.

## Truthiness

A condition does not have to be a comparison. Every value in Python counts
as true or false. Empty and zero values count as false. Everything else
counts as true:

```python
print(bool(""), bool("   "), bool("   ".strip()))
print(bool(0), bool([]), bool(["x"]), bool(None))
```

```output
False True False
False False True False
```

| Counts as false | Counts as true |
| --- | --- |
| `False` | `True` |
| `0`, `0.0` | `1`, `-5`, `0.1` |
| `""` (empty string) | `"x"`, `" "` |
| `[]` (empty list) | `["x"]` |
| `None` | almost everything else |

Look at `bool("   ")`. A string of spaces is true, because spaces are still
characters. Strip it first if blank text should count as empty.

Truthiness gives you short checks for an empty list and blank text:

```python
tasks = []

if tasks:
    print(f"Latest task: {tasks[-1]}")
else:
    print("No tasks yet.")

title = "   "
if not title.strip():
    print("Title is blank.")
```

```output
No tasks yet.
Title is blank.
```

The first check prevents the `IndexError` you saw in the Lists and loops
lesson. `if tasks:` is the usual Python style. It reads better than
`if len(tasks) > 0:` and does the same thing.

## None and is None

`None` is a special value that means "nothing here." It is not `0`, and it
is not an empty string. Code that looks something up often gives back
`None` when it finds nothing. Check for it with `is None` or `is not None`:

```python
found = None

if found is None:
    print("Not found")
else:
    print(f"Found: {found}")

priority = 0
if not priority:
    print("Looks missing, but 0 is a real priority")
if priority is not None:
    print(f"Priority: {priority}")
```

```output
Not found
Looks missing, but 0 is a real priority
Priority: 0
```

Use `is`, not `==`. There is only one `None` object in a program, and
`is` checks for that exact object. PEP 8, Python's style guide, asks for
it.

Why not always use `if not value:`? Because `0`, `""`, and `[]` are false
too. If `0` is a valid result, `if not value:` treats it as missing.
`is None` matches only `None`. Use truthiness when any empty value means
"nothing," and `is None` when only `None` does.

> [!TIP]
> Handle the problem case first and stop. Then write the normal case
> without extra indentation. Look the thing up, check `is None`, and stop
> early with an error when nothing came back. You use this pattern in every
> API that fetches one record by ID.

## Conditional expressions

When you only need to pick one of two values, put the `if` on one line:

```python
row = None
label = row.upper() if row else "missing"
print(label)

row = "renew cert"
label = row.upper() if row else "missing"
print(label)
```

```output
missing
RENEW CERT
```

Read it as "use `row.upper()` if `row` is true, else use `"missing"`." Keep
these short. If either side needs more than one step, write a full `if`
statement.

## Check a type with isinstance

`isinstance()` asks whether a value is of a type. Pass a tuple to accept
more than one type:

```python
values = ["renew cert", 42, None, 3.5]
for value in values:
    if isinstance(value, str):
        print(f"text: {value}")
    elif isinstance(value, (int, float)):
        print(f"number: {value}")
    else:
        print(f"other: {value}")
```

```output
text: renew cert
number: 42
other: None
number: 3.5
```

You see `isinstance()` most in tests, to check that a function returned
the kind of object you expect, and in error handling, to treat some errors
differently from others.

## Find this in the starter

- `api/routers/journal_router.py` checks `if result is None:` in
  `update_entry` before it raises a "not found" error. This is the
  look-up-then-check pattern.
- `api/repositories/postgres_repository.py` ends `update_entry` with
  `self._entry_from_row(row) if row else None`, a conditional expression
  that relies on truthiness.
- `api/routers/journal_router.py` sets `request_id` with
  `isinstance(error, APIStatusError)` inside a conditional expression in
  `_log_analysis_failure`.
- `api/config.py` rejects a blank key with
  `if not value.get_secret_value().strip():` in `require_api_key`.
- `tests/test_service.py` asserts `isinstance(result, Entry)` to check the
  type a service method returned.

You are done when you can write an `if`/`elif`/`else` chain and explain why
its order matters, combine conditions with `and`, `or`, and `not`, check
membership with `in`, treat a blank string as empty with `strip()`, explain
why `is None` is safer than `if not value:` for a value that can be `0`,
and rewrite a four-line `if`/`else` as a conditional expression.
