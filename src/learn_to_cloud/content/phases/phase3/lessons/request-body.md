Path and query parameters carry small values. When a client creates
something, it sends a JSON body instead. Pydantic is the library FastAPI uses
to describe that body. You write a class that lists the fields and their
rules. FastAPI uses it to parse the JSON, reject bad input, and document the
endpoint.

The Journal API's `api/models/entry.py` is all Pydantic models. After this
lesson, you can read every line of it.

## Describe the body with a model

In your notes API from the previous lesson, create `models.py`:

```python
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator

NoteText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]


class NoteCreate(BaseModel):
    title: NoteText = Field(description="A short title for the note")
    content: NoteText
    tag: str = Field(default="general", max_length=20)
    priority: int = Field(default=3, ge=1, le=5, strict=True)

    @field_validator("tag")
    @classmethod
    def lowercase_tag(cls, value: str) -> str:
        return value.lower()


class Note(BaseModel):
    id: int
    title: str
    content: str
    tag: str
    priority: int


class StoredNote(Note):
    owner_email: str
```

A class that inherits from `BaseModel` is a Pydantic model. Each annotated
attribute is a field. A field with no default is required. A field with a
default is optional.

Replace `routers/notes.py` with two routes that use the models:

```python
from fastapi import APIRouter

from models import Note, NoteCreate, StoredNote

router = APIRouter()

notes: dict[int, StoredNote] = {}


@router.post("/notes", status_code=201)
def create_note(note_in: NoteCreate) -> Note:
    note = StoredNote(
        id=len(notes) + 1, owner_email="me@example.com", **note_in.model_dump()
    )
    notes[note.id] = note
    return note


@router.get("/notes/{note_id}")
def read_note(note_id: int) -> Note:
    return notes[note_id]
```

When a parameter's type is a model, FastAPI reads it from the request body.
`note_in` arrives as a `NoteCreate` object that already passed every rule.
`note_in.model_dump()` turns it back into a plain dict.

## Send a body

If the `--reload` server from the previous lesson is still running, reuse it.
It reloaded when you saved. Otherwise, start it with
`uv run uvicorn main:app --reload`. The reload also emptied the in-memory
`notes` dict, so your first note gets `id` 1. In a second terminal:

```bash
curl --json '{"title": "  Pydantic models  ", "content": "Fields with no default are required.", "tag": "FastAPI"}' \
  http://127.0.0.1:8000/notes
```

```output
{"id":1,"title":"Pydantic models","content":"Fields with no default are required.","tag":"fastapi","priority":3}
```

Four details matter:

- The spaces around `Pydantic models` are gone. `strip_whitespace=True` did that.
- `tag` is lowercase. The `lowercase_tag` validator did that.
- `priority` is `3`. You left it out, so the default applied.
- `owner_email` is missing, even though the route returned a `StoredNote`.

## Reusable rules with Annotated

`NoteText` is a type with rules attached. `Annotated[str, ...]` means "a
string, plus this extra information." `StringConstraints` is information
Pydantic reads. It strips the value first, then checks the length. So `"   "`
becomes `""` and fails `min_length=1`.

You write the rules once and reuse the type for every text field. The Journal
API does the same with `EntryText`, shared by its create and update models.

For rules on one field, use `Field()`:

| Argument | What it does |
| --- | --- |
| `default="general"` | Value to use when the client leaves the field out. |
| `default_factory=...` | A function that builds the default each time, such as the current time. |
| `description="..."` | Text shown in `/docs`. |
| `max_length=20` | Length limit for strings and lists. |
| `ge=1, le=5` | Number must be greater than or equal to 1 and less than or equal to 5. |
| `strict=True` | No type conversion. Only the exact type passes. |

## What a validation error looks like

```bash
curl -w '\n%{http_code}\n' --json '{"title": "   "}' http://127.0.0.1:8000/notes
```

```output
{"detail":[{"type":"string_too_short","loc":["body","title"],"msg":"String should have at least 1 character","input":"   ","ctx":{"min_length":1}},{"type":"missing","loc":["body","content"],"msg":"Field required","input":{"title":"   "}}]}
422
```

This is the `422` shape from path parameters. `loc` now starts with `body`.
FastAPI reports every problem at once, which saves the client round trips.

## Strict mode

By default Pydantic runs in lax mode. It converts some values that look right,
such as the string `"5"` to the integer `5`. `strict=True` turns that off:

```bash
curl -s --json '{"title": 42, "content": "x", "priority": "5"}' \
  http://127.0.0.1:8000/notes | python3 -m json.tool
```

```output
{
    "detail": [
        {
            "type": "string_type",
            "loc": [
                "body",
                "title"
            ],
            "msg": "Input should be a valid string",
            "input": 42
        },
        {
            "type": "int_type",
            "loc": [
                "body",
                "priority"
            ],
            "msg": "Input should be a valid integer",
            "input": "5"
        }
    ]
}
```

Pydantic never turns the number `42` into a string, even in lax mode. In
Python code, lax mode does accept `bytes` for a `str` field. The starter keeps
`strict=True` on `EntryText` so only real strings get in.

## Custom rules with field_validator

When no built-in constraint fits, write a validator. `@field_validator("tag")`
runs `lowercase_tag` after Pydantic checks that `tag` is a string. The method
returns the value to store. To reject a value, raise `ValueError`. Pydantic
turns it into a `422` entry.

`@classmethod` goes under `@field_validator`, because the validator runs before
any instance exists. With `mode="before"`, the validator runs before type
checks and receives the raw input, which can be any type. That is why the
starter's `reject_null` validator annotates its value as `object`.

## Response models

The return annotation `-> Note` is a contract. FastAPI validates your return
value against `Note` and sends only the fields `Note` declares:

```bash
curl http://127.0.0.1:8000/notes/1
```

```output
{"id":1,"title":"Pydantic models","content":"Fields with no default are required.","tag":"fastapi","priority":3}
```

`StoredNote` inherits from `Note` and adds `owner_email`. The response leaves
it out. I use separate input and output models almost every time. `NoteCreate`
says what a client may send. `Note` says what a client gets back, including the
`id` the server assigns. You also see `response_model=Note` on the decorator in
some code. It does the same job.

> [!WARNING]
> A `422` body echoes the client's `input`. The starter sets
> `model_config = ConfigDict(hide_input_in_errors=True)` on `AnalysisResponse`.
> That hides input in Pydantic's exception messages and logs. It does not
> remove `input` from FastAPI's `422` response.

## Partial updates

A `PATCH` request changes only the fields the client sends. With every field
optional, how do you tell "not sent" from "sent as the default"? Pydantic
tracks which fields were set. Save this as `patch_demo.py` and run it with
`uv run python patch_demo.py`:

```python
from pydantic import BaseModel


class NotePatch(BaseModel):
    title: str | None = None
    content: str | None = None
    tag: str | None = None


patch = NotePatch(tag="urgent")
print(patch.model_dump())
print(patch.model_dump(exclude_unset=True))

stored = {"id": 1, "title": "Pydantic models", "content": "Fields...", "tag": "fastapi"}
stored.update(patch.model_dump(exclude_unset=True))
print(stored)
```

```output
{'title': None, 'content': None, 'tag': 'urgent'}
{'tag': 'urgent'}
{'id': 1, 'title': 'Pydantic models', 'content': 'Fields...', 'tag': 'urgent'}
```

A plain `model_dump()` would overwrite `title` and `content` with `None`.
`exclude_unset=True` keeps only what the client sent.

## How the starter's EntryUpdate works

`EntryUpdate` in `api/models/entry.py` solves the same problem as `NotePatch`,
with one more rule. A client may leave a field out, but may not send `null`.
Three supplied pieces work together:

- `Field(default_factory=lambda: None)` gives an omitted field the value
  `None`, so leaving it out is allowed. Pydantic does not validate defaults, so
  that `None` never reaches the type check or the validator. A plain `= None`
  works the same at runtime, but it writes `"default": null` into the `/docs`
  schema. That tells clients `null` is fine. Pydantic does not call a factory
  when it builds the schema, so no default appears.
- The `mode="before"` validator, `reject_null`, handles an explicit
  `"work": null`. Sent input is always validated, so the validator sees the raw
  `None` and raises `ValueError`. The client gets a `422`. Any other value
  passes through to the `EntryText` checks.
- `json_schema_input_type=EntryText` changes only the documented input type.
  The field type is `EntryText | None`, so `/docs` would show "string or null."
  With this argument, `/docs` shows a plain string. It changes nothing at
  runtime. `EntryText` and the validator still do all the checking.

Omitted fields are never set, so `model_dump(exclude_unset=True)` leaves them
out, as it did for `NotePatch`.

If you go straight to the next lesson, leave the `--reload` server running.
Otherwise, stop it with `Ctrl+C`.

## Find this in the starter

- `api/models/entry.py`: `EntryText = Annotated[str, StringConstraints(...)]`
  is a shared text type, like `NoteText`. Completing its rules is a capstone
  task.
- `api/models/entry.py`: `EntryCreate` and `Entry` are separate input and
  output models, and `Field(description=..., json_schema_extra=...)` feeds
  `/docs`.
- `api/models/entry.py`: `EntryUpdate` uses `EntryText | None` fields and a
  `@field_validator(..., mode="before")` with `@classmethod`.
- `api/models/entry.py`: `AnalysisResponse` uses `Literal`, `Field(min_length=2, max_length=4)`
  on a list, and `Field(default_factory=...)` for `created_at`.
- `api/routers/journal_router.py`: the `update_entry` TODO asks for
  `model_dump(exclude_unset=True)`, and now you know why.

Verify all four behaviors against your running server: a valid `POST /notes`
returns `201` with stripped title, lowercased tag, and no `owner_email`;
a blank title returns `422` at `["body","title"]`; and `"priority": "5"`
fails with `int_type`. Right now, though, requesting a missing note ID
like `GET /notes/999` still crashes with an unhandled `KeyError` and a
`500`. Next, fix that by turning missing records and failures into clean
HTTP error responses.

For more detail, see the Pydantic guide to [models](https://pydantic.dev/docs/validation/latest/concepts/models/).
