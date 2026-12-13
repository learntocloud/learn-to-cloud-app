A dictionary stores values under names you choose, called keys. A list
answers "what is at position 2?" A dictionary answers "what is the
`status` of this task?" Most data that moves between cloud services is
JSON, and in Python, a JSON object becomes a dictionary.

This lesson uses a task as the example all the way through. It also covers
comprehensions with conditions, which build a new list, dictionary, or set
from an old one in one line.

## Create a dictionary

Put key-value pairs in curly braces. A colon separates each key from its
value. A comma separates each pair. Save this as `dicts.py` and run it:

```python
task = {
    "title": "Renew TLS cert",
    "status": "open",
    "priority": 2,
}
print(task)
print(len(task))
print(task["title"])
print(f"Status: {task['status']}")
print(task["owner"])
```

```output
{'title': 'Renew TLS cert', 'status': 'open', 'priority': 2}
3
Renew TLS cert
Status: open
Traceback (most recent call last):
  File "/home/you/python-practice/dicts.py", line 10, in <module>
    print(task["owner"])
          ~~~~^^^^^^^^^
KeyError: 'owner'
```

Keys are usually strings. Values can be any type, including lists and other
dictionaries. Each key appears only once, and a dictionary keeps its pairs
in the order you added them. Put the key in square brackets to read a
value. The last line fails with a `KeyError` because there is no `owner`
key.

I use single quotes for a key inside a double-quoted f-string, as in
`task['status']`. It is easier to read.

When a key might be missing, use `get()`. It returns `None`, or a default
you choose, instead of raising an error:

```python
task = {"title": "Renew TLS cert", "status": "open", "priority": 2}
print(task.get("owner"))
print(task.get("owner", "unassigned"))
print("owner" in task)
```

```output
None
unassigned
False
```

`in` checks keys, not values. Use square brackets when the key must be
there, because a missing key is then a bug you want to hear about. Use
`get()` when a missing key is normal.

## Add, change, and remove

Assign to a key. If the key is new, Python adds it. If it exists, Python
replaces the value. `del` removes a key:

```python
task = {"title": "Renew TLS cert", "status": "open", "priority": 2}
task["id"] = "t1"
task["status"] = "done"
del task["priority"]
print(task)
```

```output
{'title': 'Renew TLS cert', 'status': 'done', 'id': 't1'}
```

`del` raises a `KeyError` when the key is missing. `pop(key, None)` removes
the key and gives back its value, or `None` when the key is not there:

```python
tasks = {"t1": "Renew TLS cert", "t2": "Patch servers"}
print(tasks.pop("t1", None))
print(tasks.pop("t9", None))
print(tasks)
```

```output
Renew TLS cert
None
{'t2': 'Patch servers'}
```

Compare the result with `is not None` to learn whether something was
removed. A delete operation in a data store often works this way.

## Loop over a dictionary

`items()` gives you each key and value as a pair. `keys()` and `values()`
give you one side:

```python
task = {"title": "Renew TLS cert", "status": "open", "priority": 2}

for field, value in task.items():
    print(f"{field}: {value}")

print(list(task.keys()))
print(list(task.values()))
```

```output
title: Renew TLS cert
status: open
priority: 2
['title', 'status', 'priority']
['Renew TLS cert', 'open', 2]
```

`for field, value in task.items()` unpacks each pair into two names, like
the tuple unpacking from the Lists and loops lesson. A plain
`for field in task:` loops over the keys.

## Nesting

A list of dictionaries is the most common shape in API work. It is exactly
what an endpoint returns for "all tasks":

```python
tasks = [
    {"id": "t1", "title": "Renew TLS cert", "tags": ["tls", "urgent"]},
    {"id": "t2", "title": "Patch servers", "tags": ["linux"]},
]

for task in tasks:
    print(f"{task['id']}: {task['title']}")

print(tasks[0]["tags"][-1])
```

```output
t1: Renew TLS cert
t2: Patch servers
urgent
```

Read `tasks[0]["tags"][-1]` from left to right: the first task, then its
`tags` list, then the last tag. When you get lost, print each level.

## Merge dictionaries

`**` inside curly braces unpacks a dictionary's pairs into a new one. When
both have the same key, the one on the right wins:

```python
current = {"title": "Renew TLS cert", "status": "open"}
changes = {"status": "done"}
merged = {**current, **changes}
print(merged)
print(current)
```

```output
{'title': 'Renew TLS cert', 'status': 'done'}
{'title': 'Renew TLS cert', 'status': 'open'}
```

This is how a partial update works: keep every field, and replace only the
ones the client sent. `current` itself does not change. Tests use the same
trick to copy valid data and break one field.

## Comprehensions with conditions

The Lists and loops lesson showed list comprehensions. Add `if` at the end
to keep only some items. Use curly braces with `key: value` to build a
dictionary, or curly braces with one value to build a set. A set holds each
value once, with no order:

```python
update = {"status": "done", "id": "hacked", "title": "Renew cert"}
allowed = ("title", "status")

changes = {field: value for field, value in update.items() if field in allowed}
print(changes)

titles = ["Renew cert", "patch servers", "renew cert"]
unique = {title.lower() for title in titles}
print(len(unique))
print(sorted(unique))

print([title.upper() for title in titles if "cert" in title])
```

```output
{'status': 'done', 'title': 'Renew cert'}
2
['patch servers', 'renew cert']
['RENEW CERT', 'RENEW CERT']
```

The dictionary comprehension drops `id`. A client should never be able to
change a record's ID through an update, so the code keeps only the fields
it allows. The set comprehension lowercases each title, so the two
spellings of "renew cert" count once. `len()` of a set counts unique
values, which is a quick way to check for duplicates. I print `sorted(unique)` because a set has no order
you can rely on.

## Generator expressions

Leave off the brackets and you get a generator expression. It makes values
one at a time for a function that consumes them, without building a list
first:

```python
tasks = [{"id": "t1", "status": "done"}, {"id": "t2", "status": "open"}]
print(all(task["status"] == "done" for task in tasks))
print(any(task["status"] == "done" for task in tasks))
print(", ".join(task["id"] for task in tasks))
```

```output
False
True
t1, t2
```

`all()` is `True` when every value is true. `any()` is `True` when at least
one is. You see both in test assertions.

## Dictionaries and JSON

The `json` module converts between Python data and JSON text.
`json.dumps()` turns data into a string. `json.loads()` turns a string into
data. The `s` stands for string.

```python
import json

task = {
    "title": "Renew TLS cert",
    "done": False,
    "owner": None,
    "tags": ["tls"],
}
text = json.dumps(task)
print(text)
print(type(text))

row_data = '{"title": "Patch servers", "done": true}'
data = json.loads(row_data)
print(data)
print(data["title"], type(data))
```

```output
{"title": "Renew TLS cert", "done": false, "owner": null, "tags": ["tls"]}
<class 'str'>
{'title': 'Patch servers', 'done': True}
Patch servers <class 'dict'>
```

| JSON | Python |
| --- | --- |
| object `{}` | `dict` |
| array `[]` | `list` |
| string | `str` |
| number | `int` or `float` |
| `true` / `false` | `True` / `False` |
| `null` | `None` |

JSON needs double quotes. Single quotes are not valid JSON. Add `indent=2`
to `json.dumps()` when you want to read nested data.

## Find this in the starter

- `api/services/entry_service.py` builds `changes` in `update_entry` with a
  dictionary comprehension that keeps only `work`, `struggle`, and
  `intention`.
- `api/repositories/postgres_repository.py` calls `json.dumps()` in
  `create_entry` to store the three text fields, and `json.loads(row["data"])`
  in `_entry_from_row` to read them back.
- `tests/conftest.py` loops over `.items()` of a dictionary of environment
  variable names and values in `isolated_no_db_settings`.
- `tests/test_service.py` uses `{**entry_input.model_dump(), field: "a" * 300}`
  to copy valid data and break one field, a set comprehension to check that
  IDs are unique, and `all(...)` with a generator expression.

You are done when you can build a task dictionary, read a missing key
safely with `get()`, remove a key safely with `pop(key, None)`, loop over
`items()`, pull one value out of a list of dictionaries, merge two
dictionaries with `**`, filter a dictionary with a comprehension, check a
list with `all()`, and convert a dictionary to JSON and back.
