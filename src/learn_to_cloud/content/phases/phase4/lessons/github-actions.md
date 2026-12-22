There are two things I want to know before I merge a change to the
parcel API. Can I still track package `101`? What happens if I type
in a package number that does not exist?

Let's turn those two questions into tests. Then we will give GitHub
the instructions to run them in a **workflow**.

## Start with a test you can run locally

```bash
cd ~/parcel-api
uv add --dev pytest httpx2
```

Save this as `test_main.py`:

```python
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_known_parcel():
    response = client.get("/parcels/101")
    assert response.status_code == 200
    assert response.json() == {"status": "in transit"}


def test_unknown_parcel():
    assert client.get("/parcels/999").status_code == 404
```

Run `uv run pytest -q`. Both tests should pass. `TestClient` sends
requests to the app in the same Python process. You do not need to
start Uvicorn.

## Give GitHub the same instructions

Create `.github/workflows` in your practice project. Save this as
`.github/workflows/checks.yml`:

```yaml
name: Parcel checks
on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  checks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10.4.2
      - run: uv python install 3.14
      - run: uv sync --locked
      - run: uv run pytest -q
```

`on` lists the events that start the workflow. `checks` is a **job**.
The **runner** is the Ubuntu machine that runs the job. Each **step**
uses an existing action (`uses`) or runs a command (`run`).

Think about what was already on your computer when you ran `pytest`.
You had the code, `uv`, Python, and the packages from `uv.lock`.
On a new runner, we have to account for each of those.

`actions/checkout` gets the code. `setup-uv` installs `uv`. The
last three steps prepare Python, install the dependencies, and run
the same tests you just ran.

## Read the first run

Create an empty GitHub repository named `parcel-api`. Do not add a
README. Add `.venv/`, `.env*`, `__pycache__/`, and `.pytest_cache/` to
your local `.gitignore`. Use one line per entry.

Replace `YOUR_USERNAME` below. Check the staged files before you commit.

```bash
git add .gitignore .dockerignore Dockerfile pyproject.toml uv.lock main.py test_main.py .github/workflows/checks.yml
git diff --cached --stat
git commit -m "Run parcel tracking tests on GitHub"
git remote add origin https://github.com/YOUR_USERNAME/parcel-api.git
git push -u origin main
```

Open **Actions** in the repository. Select **Parcel checks**. Open
`checks`. Expand the last step. Compare its output with your local run.

Both tests should pass. I also like to check what happens when one
fails. Otherwise we know GitHub can run the tests, but we have no
idea if a failure stops the release. Let's break one on purpose.

## Go deeper

- [Understand GitHub Actions](https://docs.github.com/actions/get-started/understand-github-actions)
