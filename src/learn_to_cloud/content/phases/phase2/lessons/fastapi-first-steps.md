FastAPI is a Python framework for building HTTP APIs. You write normal Python
functions, and FastAPI turns them into endpoints that answer requests. The
Journal API in the capstone is a FastAPI app, so everything here carries over.

In this lesson you build a small notes API, split it into a router, and call it
with curl. You keep growing the same project through the next three lessons.

## Create the project

Use an Ubuntu terminal, native or in WSL. Create a project with `uv` and add
FastAPI and the Uvicorn server:

```bash
cd ~
uv init --no-package notes-api
cd notes-api
uv add fastapi uvicorn
```

FastAPI defines the app. Uvicorn is the server that listens on a port and hands
each request to the app. The Journal API depends on the same two packages.

## Write your first endpoint

Replace the contents of `main.py` with this:

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def read_root():
    return {"message": "Notes API is running"}
```

| Line | What it does |
| --- | --- |
| `app = FastAPI()` | Creates the application object. Uvicorn looks for it by name. |
| `@app.get("/")` | Registers the function below it for `GET` requests to `/`. |
| `return {...}` | FastAPI converts the dict to JSON and sends it with status `200`. |

The decorator does not change `read_root`. It adds the function to the app's
route table. There is one decorator for each HTTP method: `@app.post`,
`@app.put`, `@app.patch`, and `@app.delete`.

## Run the server

```bash
uv run uvicorn main:app --reload
```

```output
INFO:     Will watch for changes in these directories: ['/home/you/notes-api']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [319274] using StatReload
INFO:     Started server process [319276]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

`main:app` means "the `app` object in `main.py`." `--reload` restarts the
server each time you save a file. Leave it running and open a second terminal:

```bash
curl -i http://127.0.0.1:8000/
```

```output
HTTP/1.1 200 OK
date: Sun, 13 Dec 2026 18:13:48 GMT
server: uvicorn
content-length: 34
content-type: application/json

{"message":"Notes API is running"}
```

You returned a dict. FastAPI sent JSON and set the `content-type` header. Now
try `curl -i http://127.0.0.1:8000/nope`. You get `404 Not Found` with
`{"detail":"Not Found"}`. Try `curl -i -X POST http://127.0.0.1:8000/`. You get
`405 Method Not Allowed`, because `/` only accepts `GET`. FastAPI wrote both
answers for you.

## Move routes into a router

A real API has many routes. Putting them all in `main.py` gets messy fast. An
`APIRouter` is a group of routes in its own file. The app then includes the
group.

Create a `routers` package with a `notes.py` module:

```bash
mkdir routers
touch routers/__init__.py
```

Put this in `routers/notes.py`. The `notes` dict stands in for a database:

```python
from fastapi import APIRouter

router = APIRouter()

notes = {
    1: {"id": 1, "title": "Install uv", "tag": "setup"},
    2: {"id": 2, "title": "Read about routers", "tag": "fastapi"},
    3: {"id": 3, "title": "Debug a 422 error", "tag": "fastapi"},
}


@router.get("/notes")
def list_notes():
    return list(notes.values())
```

Then update `main.py` to include the router:

```python
from fastapi import FastAPI

from routers.notes import router as notes_router

app = FastAPI(title="Notes API")
app.include_router(notes_router)


@app.get("/")
def read_root():
    return {"message": "Notes API is running"}
```

`@router.get` works exactly like `@app.get`. The routes do nothing until
`app.include_router(notes_router)` adds them to the app. Forget that line and
every `/notes` request gets `404`. Run `curl http://127.0.0.1:8000/notes` to
see all three notes.

## Path parameters

Add this route to `routers/notes.py`:

```python
@router.get("/notes/{note_id}")
def read_note(note_id: int):
    return notes[note_id]
```

`{note_id}` in the path is a placeholder. The function parameter has the same
name, so FastAPI passes the value in. Everything in a URL is text, so the
`: int` annotation tells FastAPI to convert `"2"` to `2`. The dict keys are
integers, so that matters.

The annotation is also a rule:

```bash
curl -i http://127.0.0.1:8000/notes/two
```

```output
HTTP/1.1 422 Unprocessable Content
date: Sun, 13 Dec 2026 18:13:59 GMT
server: uvicorn
content-length: 152
content-type: application/json

{"detail":[{"type":"int_parsing","loc":["path","note_id"],"msg":"Input should be a valid integer, unable to parse string as an integer","input":"two"}]}
```

Your function never ran. `loc` says where the bad value was, `msg` says why,
and `input` shows what the client sent. `422` means "I understood the request,
but its data is not valid."

> [!NOTE]
> The Journal API uses UUID strings as IDs, so its parameter is
> `entry_id: str`. Any text matches a `str` parameter.

## Return 201 for a create

`200 OK` is the default. A request that creates something should return
`201 Created`. Set it on the decorator. Add this route to `routers/notes.py`:

```python
@router.post("/notes", status_code=201)
def create_note(title: str):
    note_id = len(notes) + 1
    notes[note_id] = {"id": note_id, "title": title, "tag": "general"}
    return notes[note_id]
```

```bash
curl -i -X POST "http://127.0.0.1:8000/notes?title=Learn%20APIRouter"
```

```output
HTTP/1.1 201 Created
date: Sun, 13 Dec 2026 18:14:07 GMT
server: uvicorn
content-length: 50
content-type: application/json

{"id":4,"title":"Learn APIRouter","tag":"general"}
```

`title` is not in the path, so FastAPI reads it from the query string, the
part of the URL after `?`. `%20` is an encoded space. The next lesson moves the
title into a JSON body, which is how the Journal API receives data.

The `notes` dict lives in memory. Each time `--reload` restarts the server, the
dict is built again from the code, and any note you created is gone. Save a
file and `GET /notes` shows the three starting notes again.

## The free documentation

Open `http://127.0.0.1:8000/docs` in your browser. FastAPI built this page from
your routes and type hints. Expand `POST /notes`, select **Try it out**, then
select **Execute**. The page sends a real request. I use `/docs` constantly to
try an endpoint before I write a test for it.

## Run it the way the starter does

Inside a dev container, `127.0.0.1` is the container itself. Your browser
cannot reach it there. The starter's docs start the server like this:

```bash
uv run uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

`--host 0.0.0.0` listens on every network interface, so the forwarded port
works. `api.main:app` is the `app` object in the `api/main.py` module.

> [!WARNING]
> A server on `0.0.0.0` accepts connections from your network, not just your
> machine. Use it in containers. On your laptop, the default is safer.

If you go straight to the next lesson, leave your `uv run uvicorn main:app --reload`
server running. Otherwise, stop it with `Ctrl+C`.

## Find this in the starter

- `api/main.py`: `app = FastAPI(title="Journal API", ...)` creates the app, and
  `app.include_router(journal_router)` adds every journal route.
- `api/routers/journal_router.py`: `router = APIRouter()` near the top, and
  every route uses `@router.get`, `@router.post`, `@router.patch`, or
  `@router.delete`.
- `api/routers/journal_router.py`: `@router.post("/entries", status_code=201)`
  on `create_entry` returns `201 Created`.
- `api/routers/journal_router.py`: `@router.get("/entries/{entry_id}")` reads
  `entry_id: str` from the path.
- `docs/03-run-the-api.md`: the `uv run uvicorn api.main:app --reload --host 0.0.0.0 --port 8000`
  command you now understand.

Before moving on, confirm your `notes-api` server serves `/notes` from
`routers/notes.py`, returns `422` with `"loc":["path","note_id"]` for
`/notes/two`, and returns `201 Created` on `POST /notes?title=...`. Next,
move that note input out of the query string and into a validated JSON
request body with Pydantic.

For more detail, see the FastAPI guide to [bigger applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/).
