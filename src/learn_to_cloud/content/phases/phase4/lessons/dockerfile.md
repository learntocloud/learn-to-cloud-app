We already have a perfectly good API from Phase 2. So why are we
building another one?

Say you put the Journal API in a container and it exits immediately.
Did you leave a file out of the image? Can the app reach PostgreSQL?
Did you forget one of the AI settings?

I want to take a few of those questions off the table while we learn
Docker. So our practice API answers one question, "Where is my package?"
It knows about exactly one package. We can keep that in a Python
dictionary.

## Create the practice app

Use a new directory. Keep this project separate from your Journal
Starter fork.

```bash
mkdir ~/parcel-api
cd ~/parcel-api
git init -b main
uv init --bare --python 3.14
uv add fastapi uvicorn
```

Save this as `main.py`:

```python
import os

from fastapi import FastAPI, HTTPException

app = FastAPI()
parcels = {101: "in transit"}


@app.get("/health")
def health():
    return {"depot": os.getenv("DEPOT", "local")}


@app.get("/parcels/{number}")
def track(number: int):
    if number not in parcels:
        raise HTTPException(status_code=404, detail="Parcel not found")
    return {"status": parcels[number]}
```

`/health` tells you which depot answered. Leave `DEPOT` unset for now.
The tracking route returns `200` for package `101` and `404` for a
number it does not know.

## Decide what Docker needs

Create a file named `Dockerfile` next to `main.py`. It has no extension.

```dockerfile
FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.6 /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY main.py ./
USER 10001
EXPOSE 8000
CMD ["/app/.venv/bin/uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

| Instruction | What it does here |
| --- | --- |
| `FROM` | Starts with the Python image from the last lesson. |
| `COPY --from` | Copies the `uv` executable from another image. |
| `WORKDIR` | Sets `/app` as the working directory. |
| `COPY` | Copies selected files from your computer. |
| `RUN` | Installs the locked dependencies while Docker builds the image. |
| `USER` | Runs the app as a non-root user. |
| `EXPOSE` | Documents the port. It does not publish it. |
| `CMD` | Starts Uvicorn when you run a container. |

It would be simpler to copy all three files at once. But think about
how often you edit `main.py` compared to how often you add a dependency.
If we copy `main.py` first, even a typo fix can make Docker run
`uv sync` again. Let's see what happens with the order we chose.

## Build the image twice

Create `.dockerignore` with these lines:

```text
.git
.venv
.env*
**/__pycache__
infra/
k8s/
```

The dot at the end of the next command makes the current directory
the **build context**. Docker can copy files from that directory.
`.dockerignore` excludes your local environment and the infrastructure
files you will create later. Never put credentials in a Dockerfile.

```bash
docker build -t parcel-api:v1 .
```

Add a blank line at the end of `main.py`. Save it. Run the build again.
Look for `CACHED` next to the dependency step. Docker should copy the
changed `main.py` again.

If `docker image ls parcel-api` shows `v1`, go ahead to the next
lesson. We have an image, but we still have no idea if the app starts.

## If Docker cannot download the packages

We ran into this while testing the lesson in WSL. `uv add` worked
in the terminal. The Docker build failed with `HandshakeFailure`
when `uv` tried to download the same packages.

The difference was where `uv` ran. The build runs inside Docker,
which can have different network and proxy settings from your
terminal. Check those settings first. Keep certificate checks on.

On Linux or WSL, you can give Docker a local copy of the locked
packages. Use Python 3.14 on the same processor architecture as
the image. Run these commands from `~/parcel-api`:

```bash
cache=$(mktemp -d)
UV_CACHE_DIR="$cache" uv sync --locked --no-dev --no-install-project --reinstall
```

Make a copy of `Dockerfile` named `Dockerfile.local`. In the copy,
replace the `RUN` line with this one:

```dockerfile
RUN --mount=type=bind,from=uvcache,target=/root/.cache/uv,rw uv sync --locked --no-dev --no-install-project
```

```bash
docker build --build-context uvcache="$cache" -f Dockerfile.local -t parcel-api:v1 .
```

Docker mounts the cache only for that build step. Keep the original
`Dockerfile` for GitHub Actions. Delete the temporary cache directory
and `Dockerfile.local` after the exercise.
