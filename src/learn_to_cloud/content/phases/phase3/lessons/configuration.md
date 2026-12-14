Code is the same in every environment. Configuration is what changes: the
database address, an API key, a model name. Keep configuration out of the code,
and you can run the same code on your laptop, in CI, and in the cloud. Keep
secrets out of Git, and a public repository does not leak your keys.

The standard way to pass configuration to a process is environment variables.
This lesson starts with plain `os.environ`, then moves to `pydantic-settings`,
which the Journal API uses to load, type-check, and validate every setting at
startup.

Work in the `~/tasks-di` project from the dependency injection lesson:

```bash
cd ~/tasks-di
```

## Read environment variables

Every process gets a set of name and value pairs from the shell that started
it. Save this as `env_demo.py`:

```python
import os

print(os.getenv("TASKS_PAGE_SIZE", "20"))
print(os.environ["TASKS_API_KEY"])
```

Run it without setting anything:

```bash
uv run python env_demo.py
```

The last line of the error is:

```output
KeyError: 'TASKS_API_KEY'
```

Now set both values for one command only:

```bash
TASKS_PAGE_SIZE=50 TASKS_API_KEY=abc123 uv run python env_demo.py
```

```output
50
abc123
```

`os.getenv` returns a default when the name is missing. `os.environ[...]`
raises `KeyError`. Use the second form for values the app cannot run without.

Two problems remain. Every value is a string, so `"50"` is not a number until
you convert it. And each check is scattered wherever the code reads a value.
`pydantic-settings` fixes both.

## Keep values in a .env file

Typing variables on every command gets old. A `.env` file holds them in one
place. It is a plain text file of `NAME=value` lines. Create it in the project
folder:

```text
NOTIFY_URL=https://hooks.example.com/tasks
NOTIFY_TOKEN=s3cr3t-token-value
PAGE_SIZE=50
```

Then tell Git to ignore it, and prove that it does:

```bash
echo ".env" >> .gitignore
git check-ignore -v .env
```

```output
.gitignore:11:.env	.env
```

`git check-ignore -v` prints the file, line number, and rule that matched. Your
line number may differ. If it prints nothing, Git will commit the file. Fix
`.gitignore` before you go on.

> [!WARNING]
> Never commit `.env`. Commit a `.env-sample` file instead, with the same names
> and fake values, so others know what to set. If a real key leaks, revoke it
> at the provider first. Deleting the commit is not enough, because someone may
> already have a copy.

## Define typed settings

Add the package:

```bash
uv add pydantic-settings
```

Save this as `settings.py`:

```python
from functools import lru_cache

from pydantic import HttpUrl, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Tasks API"
    page_size: int = 20
    notify_url: str
    notify_token: SecretStr

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        hide_input_in_errors=True,
    )

    @field_validator("notify_url")
    @classmethod
    def check_notify_url(cls, value: str) -> str:
        return str(HttpUrl(value))

    @field_validator("notify_token")
    @classmethod
    def reject_blank_token(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            raise ValueError("token must not be blank")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

`BaseSettings` is a Pydantic model that fills its fields from the environment.
Field names match variable names without regard to case, so `PAGE_SIZE` fills
`page_size`. Fields with a default are optional. Fields without one are
required.

`SettingsConfigDict` controls the loading:

| Option | Effect |
| --- | --- |
| `env_file=".env"` | Also read `.env` from the current working directory. |
| `extra="ignore"` | Skip names in `.env` that are not fields. Without it, a line like `POSTGRES_USER=postgres` fails with `Extra inputs are not permitted`. |
| `hide_input_in_errors=True` | Leave the bad value out of error messages, so a secret never lands in a log. |

The validators work like the ones in the request bodies lesson.
`field_validator` runs after the type check. `HttpUrl(value)` raises if the
text is not an `http` or `https` URL.

## Run it

Save this as `show.py`:

```python
from settings import get_settings

settings = get_settings()
print(settings)
print(settings.page_size + 1)
print(settings.notify_token)
print(len(settings.notify_token.get_secret_value()))
print(get_settings() is settings)
```

```bash
uv run python show.py
```

```output
app_name='Tasks API' page_size=50 notify_url='https://hooks.example.com/tasks' notify_token=SecretStr('**********')
51
**********
18
True
```

`page_size` is a real `int` now. `SecretStr` prints as stars, so printing or
logging the whole settings object does not reveal the token. Call
`get_secret_value()` only at the one place that needs the real value, such as
building an API client.

For a secret stored as a plain `str`, like a database URL with a password
inside, use `Field(repr=False)`. That drops the field from the printout
entirely.

A real environment variable beats `.env`, and `.env` beats the default:

```bash
PAGE_SIZE=5 uv run python show.py
```

The second line prints `6`. That order lets a cloud host override your local
file without editing it.

## Fail fast on bad configuration

Break three values at once:

```bash
PAGE_SIZE=lots NOTIFY_URL=not-a-url NOTIFY_TOKEN="   " uv run python show.py
```

The end of the error lists every problem:

```output
pydantic_core._pydantic_core.ValidationError: 3 validation errors for Settings
page_size
  Input should be a valid integer, unable to parse string as an integer [type=int_parsing]
    For further information visit https://errors.pydantic.dev/2.14/v/int_parsing
notify_url
  Input should be a valid URL, relative URL without a base [type=url_parsing]
    For further information visit https://errors.pydantic.dev/2.14/v/url_parsing
notify_token
  Value error, token must not be blank [type=value_error]
    For further information visit https://errors.pydantic.dev/2.14/v/value_error
```

No `input_value=` appears, because of `hide_input_in_errors=True`. I want this
crash at startup. A wrong value found later, in the middle of a request, is
much harder to trace.

## Cache the settings

`@lru_cache` from `functools` remembers what a function returned. The first
`get_settings()` call reads the environment. Later calls return the same
object, which is why `show.py` printed `True`. The app parses `.env` once, not
on every request.

The cost: changes after the first call are invisible until you clear the cache.
Tests use `get_settings.cache_clear()` after they change a variable. Save this
as `cache.py`:

```python
import os

from settings import get_settings

print(get_settings().page_size)
os.environ["PAGE_SIZE"] = "99"
print(get_settings().page_size)
get_settings.cache_clear()
print(get_settings().page_size)
```

```bash
uv run python cache.py
```

```output
50
50
99
```

For a running server, restart it after you edit `.env`.

## Find this in the starter

- `.env-sample`: the names the app needs, with placeholder values. You copy it
  to `.env`, and `.gitignore` keeps that copy out of Git.
- `api/config.py`, class `Settings`: a `BaseSettings` model with
  `SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True, ...)`,
  a `SecretStr` API key, and `Field(repr=False)` on `database_url`.
- `api/config.py`, the `@field_validator` methods such as `require_model`: the
  same `@classmethod` validator shape that rejects blank or malformed values.
- `api/config.py`, `get_settings`: wrapped in `@lru_cache`, and called from the
  lifespan in `api/main.py`.
- `tests/conftest.py`, `isolated_no_db_settings`: sets fake values with
  `monkeypatch.setenv` and calls `get_settings.cache_clear()` around each test.

Confirm all four safeguards on your copy: `git check-ignore -v .env`
matches `.gitignore`, `show.py` prints stars for `notify_token`, an
exported `PAGE_SIZE` beats `.env`, and bad values fail at startup
without leaking inputs. Remember why tests call
`get_settings.cache_clear()` after changing variables, then move on to
logging so your app records what happens in production without leaking
secrets or user text.
