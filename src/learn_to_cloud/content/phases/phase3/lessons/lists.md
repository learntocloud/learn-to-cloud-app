A list holds many values in order, under one name. APIs return lists all
the time: a list of servers, a list of log lines, a list of tasks. A loop
lets you do the same thing to every item in a list. This lesson covers
both, plus tuples, which are lists that cannot change.

Run each example as a file in your `python-practice` project with
`uv run FILE.py`. Indentation matters in this lesson, and the REPL makes it
awkward to type.

## Create a list and read items

Put values in square brackets and separate them with commas:

```python
tasks = ["renew cert", "patch servers", "rotate keys", "update DNS"]
print(tasks)
print(len(tasks))
print(tasks[0])
print(tasks[-1])
print(f"Next up: {tasks[1].title()}")
```

```output
['renew cert', 'patch servers', 'rotate keys', 'update DNS']
4
renew cert
update DNS
Next up: Patch Servers
```

`len()` returns the number of items. Each item has a position number called
an index. Indexes start at `0`. A negative index counts from the end, so
`-1` is always the last item. `tasks = []` is an empty list.

## Add and change items

Lists are mutable. You can change them in place:

```python
tasks = ["renew cert", "patch servers"]
tasks.append("rotate keys")
print(tasks)

tasks[0] = "renew TLS cert"
print(tasks)
print("rotate keys" in tasks)
```

```output
['renew cert', 'patch servers', 'rotate keys']
['renew TLS cert', 'patch servers', 'rotate keys']
True
```

`append()` adds one item to the end. Assigning to an index replaces the
item at that position. `in` answers `True` or `False`: is this value in the
list? The If statements lesson uses it in conditions.

## Sort

`sorted()` returns a new sorted list and leaves the original alone:

```python
tags = ["network", "urgent", "dns", "backup"]
print(sorted(tags))
print(sorted(tags, reverse=True))
print(tags)
```

```output
['backup', 'dns', 'network', 'urgent']
['urgent', 'network', 'dns', 'backup']
['network', 'urgent', 'dns', 'backup']
```

`reverse=True` sorts from largest to smallest. APIs often list the newest
items first, which is a reverse sort by creation time.

## IndexError

Ask for an index that does not exist and Python stops. Save this as
`lists.py` and run it:

```python
tasks = ["renew cert", "patch servers", "rotate keys"]
print(tasks[3])
```

```output
Traceback (most recent call last):
  File "/home/you/python-practice/lists.py", line 2, in <module>
    print(tasks[3])
          ~~~~~^^^
IndexError: list index out of range
```

The list has three items, so the valid indexes are `0`, `1`, and `2`. An
empty list fails even on `[-1]`, because there is no last item. The If
statements lesson shows how to check first.

> [!TIP]
> Read a traceback from the bottom up. The last line names the error. The
> line above the `^^^` markers shows the exact code that failed.

## Loop over a list

A `for` loop takes each item in turn and runs the indented block once per
item:

```python
tasks = ["renew cert", "patch servers", "rotate keys"]

for task in tasks:
    print(f"- {task}")

print(f"{len(tasks)} tasks total")
```

```output
- renew cert
- patch servers
- rotate keys
3 tasks total
```

On each pass, `task` holds the next item. Use a singular name for the item
and a plural name for the list.

The colon starts a block. Every line indented under it is inside the loop.
The last `print` is not indented, so it runs once, after the loop. Use four
spaces for each level. VS Code inserts them when you press Tab.

## Indentation errors

In Bash, `do` and `done` mark a loop. In Python, indentation is the only
marker. Forget to indent, and Python refuses to run the file:

```python
for task in ["a", "b"]:
print(task)
```

```output
  File "/home/you/python-practice/loops.py", line 2
    print(task)
    ^^^^^
IndentationError: expected an indented block after 'for' statement on line 1
```

The other mistake gives no error. Indent the total line by accident and it
runs once per item instead of once at the end. When a line runs too many
times or only once, check its indentation first.

## Ranges of numbers

`range()` makes a sequence of whole numbers. It starts at the first value
and stops before the second:

```python
for number in range(1, 4):
    print(number)

print(list(range(3)))

for _ in range(2):
    print("retrying")
```

```output
1
2
3
[0, 1, 2]
retrying
retrying
```

With one value, `range()` starts at `0`. When you need to repeat something
but do not use the number, name the loop variable `_`. Tests do this to
create three records in a row.

## List comprehensions

You often build a new list from an old one. A loop does it in three lines.
A list comprehension does it in one:

```python
raw = ["  Renew Cert ", "PATCH servers", " rotate keys"]
clean = []
for title in raw:
    clean.append(title.strip().lower())
print(clean)

clean = [title.strip().lower() for title in raw]
print(clean)
print([f"Task {n}" for n in range(1, 4)])
```

```output
['renew cert', 'patch servers', 'rotate keys']
['renew cert', 'patch servers', 'rotate keys']
['Task 1', 'Task 2', 'Task 3']
```

Read it from the middle: "for each `title` in `raw`, give me
`title.strip().lower()`." Code that reads rows from a database uses this
shape to turn every row into an object. If one gets hard to read, write
the loop instead.

## Join and split

`join()` glues a list of strings into one string. `split()` does the
opposite:

```python
steps = ["router", "service", "repository"]
print(" -> ".join(steps))

line = "dns,network,urgent"
print(line.split(","))
```

```output
router -> service -> repository
['dns', 'network', 'urgent']
```

The string you call `join()` on goes between the items.

## Aliasing

Assigning a list to a new name does not copy it:

```python
original = ["dns", "network"]
alias = original
alias.append("urgent")
print(original)

copy = original.copy()
copy.append("backup")
print(original)
print(copy)
```

```output
['dns', 'network', 'urgent']
['dns', 'network', 'urgent']
['dns', 'network', 'urgent', 'backup']
```

`alias = original` gives the same list a second name. A change through
either name changes the one list. `copy()` makes a new list with the same
items. The same thing happens when you pass a list to a function: the
function gets your list, not a copy.

## Tuples

A tuple is like a list that cannot change. Use parentheses. Save this as
`tuples.py` and run it:

```python
db_address = ("localhost", 5432)
print(db_address[0])
host, port = db_address
print(f"{host}:{port}")
db_address[1] = 5433
```

```output
localhost
localhost:5432
Traceback (most recent call last):
  File "/home/you/python-practice/tuples.py", line 5, in <module>
    db_address[1] = 5433
    ~~~~~~~~~~^^^
TypeError: 'tuple' object does not support item assignment
```

Use a tuple for a small, fixed group of values, such as a host and port, or
a set of allowed field names. `host, port = db_address` is unpacking. It
assigns each item to its own name in one line.

## Find this in the starter

- `api/repositories/postgres_repository.py` returns
  `[self._entry_from_row(row) for row in rows]` in `get_all_entries`, a list
  comprehension that turns every database row into an `Entry`.
- `api/routers/journal_router.py` counts the list with `count=len(result)`
  in `get_all_entries`.
- `api/routers/journal_router.py` builds `locations` with `" -> ".join(...)`
  in `_log_analysis_failure`.
- `api/services/entry_service.py` checks field names against the tuple
  `("work", "struggle", "intention")` in `update_entry`.
- `tests/test_service.py` creates three entries with a list comprehension
  that ends in `for _ in range(3)`, then uses `sorted(..., reverse=True)` to
  check newest-first order.

Look back at the three habits from this lesson that come up constantly
in API code: `sorted()` leaves the original list alone, `alias = original`
shares the same list unless you call `.copy()`, and a list comprehension
turns raw rows into clean values in one expression. Next, add `if`
statements so your loops and lookups can react to missing or invalid
data instead of crashing with `IndexError`.
