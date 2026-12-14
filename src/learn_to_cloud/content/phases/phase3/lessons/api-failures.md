Model calls fail often. The provider can be slow, busy, or down, and you can
hit a rate limit. An API that hangs or crashes when that happens is broken.

In this lesson, you put `triage()` from the Structured output lesson behind
an API endpoint. You limit every call, and you turn provider errors and
unusable replies into clear status codes. Then you prove it with tests that
never touch a real provider. The Journal Starter's router and LLM tests
follow the same plan.

## What can go wrong

The `openai` package raises a different exception for each failure. All of
them inherit from `OpenAIError`. Errors with an HTTP status inherit from
`APIStatusError`, which has `status_code`, `code`, and `request_id`.

| Status | Exception | Usual cause | Retry? |
| --- | --- | --- | --- |
| 400 | `BadRequestError` | The request is invalid, for example a bad schema. | No. Fix the request. |
| 401 | `AuthenticationError` | The key is wrong or revoked. | No. Fix the key. |
| 404 | `NotFoundError` | The model or deployment name is wrong. | No. Fix the name. |
| 429 | `RateLimitError` | Too many requests, or quota used up. | Yes, after a wait, unless it is billing. |
| 500+ | `InternalServerError` | A problem on the provider's side. | Yes, a few times. |
| none | `APITimeoutError` | No reply before your timeout. | Yes, a few times. |
| none | `APIConnectionError` | DNS, network, proxy, or TLS failure. | Yes, a few times. |

`APITimeoutError` is a subclass of `APIConnectionError`. `RateLimitError` is a
subclass of `APIStatusError`. Python runs the first `except` clause that
matches, so catch the specific class before its parent.

## Set a timeout and a retry count

By default, the client waits up to 600 seconds for a reply and retries twice.
That is far too long when a user is waiting. Set your own limits:

```python
from openai import AsyncOpenAI, Timeout

client = AsyncOpenAI(
    api_key="...",
    base_url="...",
    timeout=Timeout(60.0, connect=5.0),
    max_retries=1,
)
```

`Timeout(60.0, connect=5.0)` allows 5 seconds to connect and 60 seconds for
each other step, such as waiting for the reply.

`max_retries` counts extra tries after the first one. The client retries
connection errors, timeouts, and the statuses `408`, `409`, `429`, and `500`
and above. It waits about half a second, then longer, up to 8 seconds, or
follows a `Retry-After` header of two minutes or less. It does not retry
`400`, `401`, `403`, or `404`. The same request would fail the same way.

## Map failures to status codes

Your API's callers do not care which provider you use. Give each failure a
status that says where the problem is, and a short, fixed message:

| Failure | Your API returns |
| --- | --- |
| `UnusableReplyError`, `json.JSONDecodeError`, or `ValidationError` | `502 Bad Gateway` |
| `APITimeoutError` | `504 Gateway Timeout` |
| `RateLimitError` | `503 Service Unavailable` |
| Any other `OpenAIError` | `502 Bad Gateway` |
| A bug in your code | `500 Internal Server Error` |

The first row covers a reply that arrived but failed the checks from the
Structured output lesson: incomplete, refused, blank, not JSON, or a field
that breaks a rule. The provider gave you bad data, so the problem is
upstream, and `502` says so.

Add the web packages to the `genai-practice` project:

```bash
uv add fastapi uvicorn httpx
uv add --dev pytest pytest-asyncio
```

Save this as `notes_api.py`, next to `triage.py`. It builds one client in the
lifespan, as the Async, context managers, and lifespan lesson showed, and
passes it to `triage()`:

```python
import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from openai import (
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    OpenAIError,
    RateLimitError,
    Timeout,
)
from pydantic import BaseModel, ValidationError

from settings import get_settings
from triage import NoteTriage, UnusableReplyError, triage

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    app.state.openai = AsyncOpenAI(
        api_key=settings.openai_api_key.get_secret_value(),
        base_url=settings.openai_base_url,
        timeout=Timeout(60.0, connect=5.0),
        max_retries=1,
    )
    try:
        yield
    finally:
        await app.state.openai.close()


app = FastAPI(lifespan=lifespan)


def get_client(request: Request) -> AsyncOpenAI:
    return request.app.state.openai


class Note(BaseModel):
    text: str


@app.post("/notes/triage")
async def triage_note(
    note: Note,
    client: Annotated[AsyncOpenAI, Depends(get_client)],
) -> NoteTriage:
    try:
        return await triage(client, note.text)
    except (UnusableReplyError, json.JSONDecodeError, ValidationError) as e:
        logger.warning("Triage reply unusable (%s)", type(e).__name__)
        raise HTTPException(
            status_code=502, detail="Model returned an unusable reply"
        ) from e
    except APITimeoutError as e:
        logger.warning("Triage timed out")
        raise HTTPException(status_code=504, detail="Model provider timed out") from e
    except RateLimitError as e:
        logger.warning("Triage rate limited (request_id=%s)", e.request_id)
        raise HTTPException(status_code=503, detail="Model provider is busy") from e
    except OpenAIError as e:
        request_id = e.request_id if isinstance(e, APIStatusError) else None
        logger.error("Triage failed (%s, request_id=%s)", type(e).__name__, request_id)
        raise HTTPException(
            status_code=502, detail="Model provider request failed"
        ) from e
```

`triage.py` runs `main()` only under `if __name__ == "__main__":`, so the
import does not start a request. `from e` keeps the original error attached
for debugging. The `detail` never includes the provider's message or the
note, because either can hold personal data.

## Break it on purpose

A variable set in the shell wins over `.env`. Point the client at a closed
port and start the server:

```bash
OPENAI_BASE_URL=http://127.0.0.1:9/v1 uv run uvicorn notes_api:app --port 8001
```

In a second terminal, send a note:

```bash
curl -sS -i -X POST localhost:8001/notes/triage \
  -H 'Content-Type: application/json' \
  -d '{"text": "Renew the TLS certificate before Friday."}'
```

```output
HTTP/1.1 502 Bad Gateway
...
{"detail":"Model provider request failed"}
```

The server terminal shows your log line, after one silent retry:

```output
Triage failed (APIConnectionError, request_id=None)
```

Press `Ctrl+C` to stop the server.

## Test with a fake provider

You cannot make a real provider time out, refuse, or cut off a reply on
demand. You do not need to. `httpx.MockTransport` takes a function that
receives each outgoing request and returns a response. Pass an
`httpx.AsyncClient` built on it as the SDK's `http_client`, and the real SDK
code runs without any network.

Create `pytest.ini`, as the Testing with pytest lesson showed:

```text
[pytest]
testpaths = tests
asyncio_mode = auto
asyncio_default_fixture_loop_scope = function
```

Create an empty `tests/__init__.py`. Then save this as `tests/test_notes_api.py`:

```python
import json
from collections.abc import AsyncIterator, Awaitable, Callable

import httpx
import pytest
from openai import AsyncOpenAI
from pydantic import SecretStr

import triage
from notes_api import app, get_client
from settings import Settings

Handler = Callable[[httpx.Request], httpx.Response]
GOOD = {"priority": "high", "title": "Renew the TLS certificate", "tags": ["ops"]}
BAD_PRIORITY = GOOD | {"priority": "urgent"}


def fake_settings() -> Settings:
    return Settings(
        openai_api_key=SecretStr("test-key"),
        openai_base_url="https://example.invalid/v1",
        openai_model="test-model",
    )


def reply(*parts: dict, status: str = "completed") -> Handler:
    """Return a handler that answers with a Responses API body."""
    output = []
    if parts:
        output.append(
            {
                "id": "msg_test",
                "type": "message",
                "role": "assistant",
                "status": "completed",
                "content": list(parts),
            }
        )
    body = {
        "id": "resp_test",
        "object": "response",
        "created_at": 0,
        "model": "test-model",
        "status": status,
        "output": output,
        "parallel_tool_calls": False,
        "tool_choice": "auto",
        "tools": [],
    }
    if status == "incomplete":
        body["incomplete_details"] = {"reason": "max_output_tokens"}

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=body)

    return handler


def text(value: str) -> dict:
    return {"type": "output_text", "text": value, "annotations": []}


def rate_limited(request: httpx.Request) -> httpx.Response:
    error = {"message": "Slow down", "code": "rate_limit_exceeded"}
    return httpx.Response(429, json={"error": error})


def timed_out(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("Timed out", request=request)


@pytest.fixture(autouse=True)
def offline_settings(monkeypatch):
    monkeypatch.setattr(triage, "get_settings", fake_settings)


@pytest.fixture
async def post_note(
    monkeypatch,
) -> AsyncIterator[Callable[[Handler], Awaitable[httpx.Response]]]:
    """Return a function that posts a note while a fake provider answers."""
    made: list[AsyncOpenAI] = []

    async def post(handler: Handler) -> httpx.Response:
        openai_client = AsyncOpenAI(
            api_key="test-key",
            base_url="https://example.invalid/v1",
            max_retries=0,
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
        )
        made.append(openai_client)
        monkeypatch.setitem(app.dependency_overrides, get_client, lambda: openai_client)
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            return await client.post(
                "/notes/triage", json={"text": "Renew the TLS cert."}
            )

    yield post
    for openai_client in made:
        await openai_client.close()


async def test_valid_reply_returns_triage(post_note):
    response = await post_note(reply(text(json.dumps(GOOD))))
    assert response.status_code == 200
    assert response.json() == GOOD


@pytest.mark.parametrize(
    ("handler", "status"),
    [
        pytest.param(
            reply(text(json.dumps(GOOD)), status="incomplete"), 502, id="incomplete"
        ),
        pytest.param(
            reply({"type": "refusal", "refusal": "I can't help."}), 502, id="refusal"
        ),
        pytest.param(reply(text("   ")), 502, id="blank"),
        pytest.param(reply(text('{"priority": "high"')), 502, id="malformed-json"),
        pytest.param(reply(text(json.dumps(BAD_PRIORITY))), 502, id="invalid-field"),
        pytest.param(timed_out, 504, id="timeout"),
        pytest.param(rate_limited, 503, id="rate-limit"),
    ],
)
async def test_failures_map_to_gateway_errors(post_note, handler, status):
    response = await post_note(handler)
    assert response.status_code == status
    assert "TLS" not in response.text
```

| Part | What it does |
| --- | --- |
| `reply()` | Builds a handler that returns a Responses API body with the parts and `status` you give it. |
| `rate_limited`, `timed_out` | Handlers that play a busy provider and a slow network. The SDK turns `httpx.ReadTimeout` into `APITimeoutError`. |
| `offline_settings` | An `autouse` fixture. `monkeypatch.setattr` swaps `get_settings` in `triage.py`, so tests never read `.env`. |
| `post_note` | A factory fixture. Each call builds a client on a new fake transport, puts it in `app.dependency_overrides` with `monkeypatch.setitem`, and posts a note. It closes every client after the test. |
| `example.invalid` | A domain that can never resolve, so a mistake cannot reach a real server. |
| `max_retries=0` | Keeps each test to one fast call. |

`ASGITransport` sends requests into the app without starting the lifespan,
so the real client is never built. The `incomplete` case sends valid JSON
with `status` set to `"incomplete"`. Only the status check can catch it. The
last assert checks that no response repeats the note.

```bash
uv run pytest -q
```

```output
........                                                                 [100%]
8 passed in 0.38s
```

Now prove the tests can fail. Delete the `except RateLimitError` block and
run them again. The `rate-limit` case fails, because the error falls through
to the `OpenAIError` handler and returns `502`. Put the block back. Then
delete the status check from `check_reply()`. The `incomplete` case fails.
Put it back.

## Log without leaking

Log the exception class and `request_id`. The request ID lets the provider's
support team find your call. Never log the key, the prompt, or the exception
message. Notes are personal data, and provider messages can quote them.

> [!NOTE]
> The starter writes `httpx.Timeout(60.0, connect=5.0)`. In the `openai`
> version it locks, that is the same class as `openai.Timeout`. Newer `openai`
> releases have their own `Timeout`, so import it from `openai`.

## Find this in the starter

- `api/services/llm_service.py` has `_default_client()`, which sets `timeout=httpx.Timeout(60.0, connect=5.0)` and `max_retries=1`.
- `api/routers/journal_router.py` has `analyze_entry`, which returns `502` for `ValidationError`, `JSONDecodeError`, and `InvalidAnalysisResponseError`, then catches `APITimeoutError`, `RateLimitError`, and `OpenAIError` for `504`, `503`, and `502`.
- `api/routers/journal_router.py` has `_log_analysis_failure()`, which logs the error type, `request_id`, and code locations, but never the exception text.
- `tests/test_llm_service.py` has the `provider_client` fixture, which builds `AsyncOpenAI` with `max_retries=0` and an `httpx.MockTransport`, and `make_response()`, which builds a fake Responses API body.

Run that final sabotage check once: remove `except RateLimitError` or
the status check, watch the exact parametrized test fail, and put it
back so all eight tests pass. You can now read every file in the Journal
Starter from `pyproject.toml` to `tests/test_llm_service.py`. Next, fork
the starter repository and build the missing parts for Phase 3
verification.

Prefer docs? The [error codes](https://developers.openai.com/api/docs/guides/error-codes) and [rate limits](https://developers.openai.com/api/docs/guides/rate-limits) guides cover the same ideas.
