An API talks to programs, not people. Programs read the status code first and
the body second. If the code is wrong, every client, test, and monitoring alert
gets the wrong idea. This lesson shows how to send the right code for each kind
of failure, how to turn exceptions into those codes, and how to log a failure
without leaking secrets.

## Why not 200 with an error message?

You could return `{"error": "not found"}` with status `200`. Do not do it.
`curl --fail`, monitoring tools, load balancers, and test suites all check the
code, not your custom JSON. A `200` tells all of them the request worked.

These are the codes the Journal API uses:

| Code | Meaning | Who sends it |
| --- | --- | --- |
| `200 OK` | It worked. Here is the result. | FastAPI, by default |
| `201 Created` | It worked. A new resource exists. | You, with `status_code=201` |
| `404 Not Found` | The thing the client asked for does not exist. | You, or FastAPI for unknown paths |
| `422 Unprocessable Content` | The input failed validation. | FastAPI and Pydantic |
| `500 Internal Server Error` | Your code crashed. | FastAPI, when an exception escapes |
| `501 Not Implemented` | The server does not support this yet. | You |
| `502 Bad Gateway` | A service you called sent a bad answer. | You |
| `503 Service Unavailable` | A service you depend on is busy or down. | You |
| `504 Gateway Timeout` | A service you called did not answer in time. | You |

`4xx` codes mean "the client should change something." `5xx` codes mean "the
server has a problem." A client should not retry a `404` unchanged. A `503`
may work on retry.

## Raise HTTPException for expected failures

So far, `GET /notes/42` for a missing note raises `KeyError`, and the client
gets `500`. That is wrong. A missing note is a normal event, not a server bug.

In your notes API, replace `routers/notes.py` with this version. It keeps
`create_note`, fixes `read_note`, and adds a search route that calls a pretend
external service:

```python
import logging

from fastapi import APIRouter, HTTPException

from models import Note, NoteCreate, StoredNote

router = APIRouter()
logger = logging.getLogger(__name__)

notes: dict[int, StoredNote] = {}


class SearchError(Exception):
    """The search service failed."""


class SearchTimeoutError(SearchError):
    """The search service did not answer in time."""


class SearchRateLimitError(SearchError):
    """The search service rejected us for sending too many requests."""


def run_search(query: str) -> list[int]:
    """Pretend to call an external search service."""
    if query == "slow":
        raise SearchTimeoutError("no reply from search.internal after 10s")
    if query == "busy":
        raise SearchRateLimitError("rate limit hit for api_key=sk-test-123")
    if query == "broken":
        raise SearchError("search.internal returned HTML, expected JSON")
    return [note.id for note in notes.values() if query in note.title.lower()]


@router.post("/notes", status_code=201)
def create_note(note_in: NoteCreate) -> Note:
    note = StoredNote(
        id=len(notes) + 1, owner_email="me@example.com", **note_in.model_dump()
    )
    notes[note.id] = note
    return note


@router.get("/notes/{note_id}")
def read_note(note_id: int) -> Note:
    try:
        return notes[note_id]
    except KeyError as e:
        raise HTTPException(status_code=404, detail="Note not found") from e


@router.get("/search")
def search_notes(q: str) -> list[int]:
    try:
        return run_search(q)
    except SearchTimeoutError as e:
        logger.error("Search failed (error_type=%s)", type(e).__name__)
        raise HTTPException(status_code=504, detail="Search timed out") from e
    except SearchRateLimitError as e:
        logger.error("Search failed (error_type=%s)", type(e).__name__)
        raise HTTPException(status_code=503, detail="Search is busy") from e
    except SearchError as e:
        logger.error("Search failed (error_type=%s)", type(e).__name__)
        raise HTTPException(status_code=502, detail="Search failed") from e
```

If the `--reload` server from the previous lesson is still running, reuse it.
Otherwise, start it with `uv run uvicorn main:app --reload`. Either way, the
reload emptied the in-memory `notes` dict, so no notes exist yet. Ask for one:

```bash
curl -i http://127.0.0.1:8000/notes/42
```

```output
HTTP/1.1 404 Not Found
date: Sun, 13 Dec 2026 18:16:33 GMT
server: uvicorn
content-length: 27
content-type: application/json

{"detail":"Note not found"}
```

You `raise` an `HTTPException`. You do not `return` it. FastAPI catches it and
puts `detail` in the JSON body, the same key it uses for its own errors.

## Why `from e`

You met `raise ... from` in the Exceptions lesson. Here it links the
`HTTPException` to the original `KeyError`. A traceback then says "The above
exception was the direct cause of the following exception." Without `from e`,
Python says "During handling of the above exception, another exception
occurred." That reads like a second bug inside your `except` block. Ruff's
`B904` rule, which the Journal API enables, flags a `raise` inside `except`
without `from`.

## Map exceptions to status codes

`run_search` stands in for a slow network service. It can fail in three ways,
and each deserves a different code. Try them:

```bash
for q in slow busy broken; do
  curl -s -w ' %{http_code}\n' "http://127.0.0.1:8000/search?q=$q"
done
```

```output
{"detail":"Search timed out"} 504
{"detail":"Search is busy"} 503
{"detail":"Search failed"} 502
```

The `except` clauses run top to bottom, and Python uses the first one that
matches. An `except SearchError` clause also matches its subclasses. So the
order must go from most specific to most general. Move the `except SearchError`
block to the top, and `?q=slow` returns `502`. The timeout never reaches its own
clause.

The final `except SearchError` catches any other search failure, but not
unrelated bugs.

## Let crashes be crashes

Do not wrap every route in `try/except Exception` and return `400`. If your
code has a bug, `500` is the honest answer. FastAPI sends a plain
`Internal Server Error` to the client and logs the full traceback on the server.

Catch an exception only when you know what it means and which code fits. A
`KeyError` on a lookup means "not found," so it becomes `404`. An unknown error
stays a `500`.

## Log the type, not the message

Look at the server terminal. Each failure left one line:

```output
Search failed (error_type=SearchTimeoutError)
INFO:     127.0.0.1:40508 - "GET /search?q=slow HTTP/1.1" 504 Gateway Timeout
Search failed (error_type=SearchRateLimitError)
INFO:     127.0.0.1:40514 - "GET /search?q=busy HTTP/1.1" 503 Service Unavailable
Search failed (error_type=SearchError)
INFO:     127.0.0.1:40524 - "GET /search?q=broken HTTP/1.1" 502 Bad Gateway
```

One exception message in `run_search` holds an API key. Real SDKs and
database drivers often put URLs, keys, or user data in their error text, and
logs get copied into tickets.

The route logs the class name with `type(e).__name__`, never `str(e)`. The
class name tells you what failed. The key goes nowhere.

The log lines have no level or timestamp because you have not set up logging
yet. The Logging lesson fixes that.

> [!WARNING]
> `logger.exception(...)` and an unhandled `500` both print the full exception
> message and traceback. Use them only when you know the message holds no
> secrets.

Stop the server with `Ctrl+C` when you finish. The next lesson starts its
servers fresh.

## Find this in the starter

- `api/routers/journal_router.py`: `update_entry` raises
  `HTTPException(status_code=404, detail="Entry not found")` when the service
  returns `None`.
- `api/routers/journal_router.py`: `analyze_entry` has an `except` chain that
  maps `APITimeoutError` to `504`, `RateLimitError` to `503`, and the general
  `OpenAIError` to `502`, in that order.
- `api/routers/journal_router.py`: every `raise HTTPException(...)` inside an
  `except` ends with `from e`.
- `api/routers/journal_router.py`: `_log_analysis_failure` logs
  `type(error).__name__` and code locations, but not the exception message.
- `api/services/llm_service.py`: `InvalidAnalysisResponseError` is a custom
  exception class that the router maps to `502`.

Check your running trace before moving on: `GET /notes/42` returns `404`
with `detail`, `/search?q=slow`, `?q=busy`, and `?q=broken` return
`504`, `503`, and `502`, and the server log records only the exception
type rather than the secret-bearing message. Right now, though, every
route is synchronous and blocks while waiting on external calls. Next,
look at `async`/`await` and FastAPI's `lifespan` so one server can wait
efficiently and manage shared connections cleanly.

For more detail, see the FastAPI guide to [handling errors](https://fastapi.tiangolo.com/tutorial/handling-errors/).
