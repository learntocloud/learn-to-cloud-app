A call to a large language model (LLM) is an HTTPS request, like any API call
you made with `curl`. Your code sends JSON with some text. The provider runs
the model and sends JSON back. A secret key proves the call is yours, and you
pay for each call.

In this lesson, you send that request from Python with the official `openai`
package and its async client, `AsyncOpenAI`. The Journal Starter uses the same
client, the same three settings, and the same `responses.create()` call.

## Get three values from your provider

Every call needs three values. Your provider gives you all three.

| Setting | What it is | Example |
| --- | --- | --- |
| `OPENAI_API_KEY` | The secret that identifies and bills you. | A long random string. |
| `OPENAI_BASE_URL` | The address the requests go to. | `https://api.openai.com/v1` |
| `OPENAI_MODEL` | The model that answers. | A model ID or deployment name. |

With OpenAI, create a key on the [API keys page](https://platform.openai.com/api-keys).
With Microsoft Foundry, the base URL looks like
`https://YOUR-RESOURCE.services.ai.azure.com/openai/v1/`, and the model value
is the name of your model deployment. Any provider works if it supports the
Responses API.

> [!NOTE]
> Many providers need a payment method before the key works. Set a spending
> limit in your provider's billing settings before you start.

## Create the project

Run this in a host terminal, not inside the Journal Starter folder:

```bash
mkdir -p ~/python-practice
cd ~/python-practice
uv init --no-package --python 3.14 genai-practice
cd genai-practice
uv add openai pydantic-settings
```

Create a `.env` file with your own three values:

```text
OPENAI_API_KEY=paste-your-key-here
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=your-model-name
```

Tell Git to ignore it, and prove that it does:

```bash
echo ".env" >> .gitignore
git check-ignore -v .env
```

```output
.gitignore:11:.env	.env
```

If `git check-ignore` prints nothing, Git will commit your key. Fix
`.gitignore` before you go on.

> [!WARNING]
> Never commit a key, paste it in chat, or put it in a screenshot. If a key
> leaks, revoke it in your provider's portal first. Then create a new one.
> Deleting the commit is not enough, because someone may already have a copy.

## Load the settings

Use the pattern from the Configuration and secrets lesson. Save this as
`settings.py`:

```python
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: SecretStr
    openai_base_url: str
    openai_model: str


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
```

`SecretStr` hides the key if you print the settings. You call
`get_secret_value()` only at the one place that needs the real key.

## Send the request

Replace `main.py` with this:

```python
import asyncio

from openai import AsyncOpenAI

from settings import get_settings


async def main() -> None:
    settings = get_settings()
    client = AsyncOpenAI(
        api_key=settings.openai_api_key.get_secret_value(),
        base_url=settings.openai_base_url,
    )
    try:
        response = await client.responses.create(
            model=settings.openai_model,
            instructions="You are a patient Python tutor. Answer in two sentences.",
            input="What is the difference between a list and a tuple?",
        )
    finally:
        await client.close()

    print(response.output_text)


asyncio.run(main())
```

`AsyncOpenAI(...)` builds a client that knows where to send requests and
which key to send. It holds open network connections, so `finally` closes it
even when the call fails. `responses.create()` is a coroutine, so you `await`
it.

Run it:

```bash
uv run main.py
```

The model writes new text each time, so your answer will differ:

```output
A list is ordered and you can change it after you create it. A tuple is also ordered, but you cannot change it, so it suits fixed groups of values.
```

## Instructions and input

`instructions` holds your rules: role, tone, format. You write them once.
`input` holds the content to work on. It changes on every call, and it often
comes from a user you do not control. Keep the two apart.

## Read the output safely

`response.output` is a list of items, not one string. A reasoning model often
returns a `reasoning` item first, then the `message`. So never read
`response.output[0].content[0].text`. `response.output_text` walks the list
and joins every text part. If there is no text, it returns an empty string.

`response.status` tells you whether the model finished. Anything other than
`"completed"` means the text may be cut off. The Structured output lesson
uses this check.

## Cost and randomness

Providers charge by the token, a piece of a word, for both the input you send
and the output you get back. A loop that calls the model once per record
multiplies the cost.

The model picks each token with some randomness, so the same request returns
different words. Never compare model output to an exact string in a test.
The Handle API failures lesson shows how to test with a fake provider instead.

Treat model output like a form field a stranger filled in. Never pass it to
`eval()`, a shell, or a SQL string. Validate it before you store it. Input text
can also try to give the model new orders, which is called prompt injection.
Give the model no secrets and no power.

## If it fails

Find the line in the traceback that names the exception:

| The line starts with | Likely cause |
| --- | --- |
| `pydantic_core._pydantic_core.ValidationError: 3 validation errors for Settings` | `.env` is missing or not in the folder where you ran the command. |
| `openai.AuthenticationError: Error code: 401` | The key is wrong, revoked, or for a different provider. |
| `openai.NotFoundError: Error code: 404` | The model or deployment name is wrong. |
| `openai.APIConnectionError: Connection error.` | The base URL is wrong, or your network blocks it. |

## Find this in the starter

- `.env-sample` lists `OPENAI_API_KEY`, `OPENAI_BASE_URL`, and `OPENAI_MODEL` with placeholder values that let the API start before you have a key.
- `api/config.py` declares `openai_api_key: SecretStr` and the other two fields on `Settings`, and `get_settings()` caches them with `@lru_cache`.
- `api/services/llm_service.py` has `_default_client()`, which builds `AsyncOpenAI` with `get_secret_value()` and the base URL, just like `main.py`.
- `api/routers/journal_router.py` builds `entry_text` in `analyze_entry` by joining the work, struggle, and intention fields before it calls the service.

Once `uv run main.py` prints a reply and `git check-ignore -v .env`
confirms your key is ignored, notice the limitation of free-form text:
your API needs predictable JSON fields, not a paragraph. Next, enforce a
strict JSON Schema and validate the model's reply with Pydantic.

Prefer docs? The [text generation guide](https://developers.openai.com/api/docs/guides/text) covers the same ideas.
