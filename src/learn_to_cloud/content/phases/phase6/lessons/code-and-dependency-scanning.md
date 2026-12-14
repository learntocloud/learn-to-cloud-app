Firewalls and HTTPS protect the network around your API. They do
not stop a bug inside your Python code or a known vulnerability in
a third-party package you installed.

Two automated checks belong in every repository:

- **Static Application Security Testing (SAST):** Scans your own
  source code for dangerous patterns such as SQL injection,
  command injection, or path traversal. On GitHub, **CodeQL** does
  this by tracing how untrusted user input flows into sensitive
  functions.
- **Dependency scanning:** Checks your `pyproject.toml` and
  `uv.lock` against known vulnerability databases. On GitHub,
  **Dependabot** opens alerts and update pull requests when a
  package you depend on has a published fix.

## See what CodeQL looks for

Save this small script as `~/secure-lab/query_demo.py`:

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE entries (id INTEGER, owner TEXT, title TEXT)")
conn.executemany(
    "INSERT INTO entries VALUES (?, ?, ?)",
    [
        (1, "alice", "Morning notes"),
        (2, "bob", "Private budget"),
    ],
)

user_input = "' OR '1'='1"

# Unsafe: string formatting lets user input change the SQL structure.
unsafe_sql = (
    f"SELECT owner, title FROM entries WHERE owner = 'alice' AND title = '{user_input}'"
)
print("Unsafe query rows:", conn.execute(unsafe_sql).fetchall())

# Safe: bound parameters keep user input strictly as data.
safe_sql = "SELECT owner, title FROM entries WHERE owner = ? AND title = ?"
print("Safe query rows:", conn.execute(safe_sql, ("alice", user_input)).fetchall())
```

Run it from `~/secure-lab`:

```bash
cd ~/secure-lab
uv run python query_demo.py
```

```output
Unsafe query rows: [('alice', 'Morning notes'), ('bob', 'Private budget')]
Safe query rows: []
```

Alice searched her own entries, and the unsafe query handed back
Bob's private row. CodeQL catches this class of bug before the
pull request merges by tracing untrusted input into a SQL execute
call.

## Write a CodeQL advanced setup workflow

GitHub offers two ways to enable CodeQL: **default setup** and
**advanced setup**. Default setup runs dynamically behind the
scenes without committing a file. **Advanced setup** commits
`.github/workflows/codeql.yml` to your repository so you can review
and customize it in Git.

Phase 6 verification checks `.github/workflows/codeql.yml` on
`main`, so use **advanced setup**.

Create `.github/workflows/codeql.yml` in `~/secure-lab`:

```bash
mkdir -p ~/secure-lab/.github/workflows
```

Save this workflow as `~/secure-lab/.github/workflows/codeql.yml`:

```yaml
name: CodeQL

on:
  push:
    branches: ["main"]
  pull_request:
    branches: ["main"]
  schedule:
    - cron: "30 6 * * 1"

jobs:
  analyze:
    name: Analyze (python)
    runs-on: ubuntu-latest
    permissions:
      security-events: write
      contents: read
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Initialize CodeQL
        uses: github/codeql-action/init@v4
        with:
          languages: python
          build-mode: none

      - name: Perform CodeQL Analysis
        uses: github/codeql-action/analyze@v4
        with:
          category: "/language:python"
```

Notice three details:

- `github/codeql-action/*@v4` is the current major version (v3 is
  deprecated in December 2026).
- `build-mode: none` tells CodeQL that Python needs no compile
  step.
- `schedule` re-scans `main` weekly so newly added CodeQL rules
  still catch older code.

Check that your YAML parses cleanly before you ever push it:

```bash
cd ~/secure-lab
uv run --with pyyaml python -c "import pathlib, yaml; doc = yaml.safe_load(pathlib.Path('.github/workflows/codeql.yml').read_text()); print('Jobs:', list(doc['jobs'].keys()))"
```

```output
Jobs: ['analyze']
```

## Triage alerts instead of silencing them

When CodeQL or Dependabot flags an issue, look at two things
first: severity (**Critical** and **High** first) and whether the
flagged code runs in production or only in local tests. Fix the
underlying code or upgrade the package rather than dismissing
alerts just to make the tab look clean.

Also check that GitHub Actions is enabled on your fork. On a new
fork, GitHub disables workflows by default until you turn them on
in the **Actions** tab.

Scanning catches bugs before deployment. Next, we look at how to
spot suspicious changes happening inside your live cloud account.

## Go deeper

- [Configuring advanced setup for code scanning](https://docs.github.com/en/code-security/code-scanning/creating-an-advanced-setup-for-code-scanning/configuring-advanced-setup-for-code-scanning)
- [Customizing your advanced setup for code scanning](https://docs.github.com/en/code-security/code-scanning/creating-an-advanced-setup-for-code-scanning/customizing-your-advanced-setup-for-code-scanning)
- [Managing GitHub Actions settings for a repository](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository)
- [Configuring Dependabot alerts](https://docs.github.com/en/code-security/dependabot/dependabot-alerts/configuring-dependabot-alerts)
- [About code scanning alerts](https://docs.github.com/en/code-security/code-scanning/managing-code-scanning-alerts/about-code-scanning-alerts)
