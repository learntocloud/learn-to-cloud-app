"""Repository conventions enforced as code instead of contributor prose."""

import ast
import io
import re
import tokenize
from pathlib import Path

import pytest
from fastapi.routing import APIRoute
from sqlalchemy import CheckConstraint, Index, UniqueConstraint

from learn_to_cloud import models
from learn_to_cloud import routes as route_modules
from learn_to_cloud.core.routing import LoginRedirectRoute
from learn_to_cloud.models import SubmissionType
from learn_to_cloud.services.sessions_service import require_authenticated_account

pytestmark = pytest.mark.unit

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src/learn_to_cloud"
_MIGRATION_VERSIONS = _SRC / "migrations/versions"


def _python_files(*roots: Path) -> list[Path]:
    return sorted(
        path
        for root in roots
        for path in root.rglob("*.py")
        if _MIGRATION_VERSIONS not in path.parents
    )


def _rel(path: Path) -> str:
    return str(path.relative_to(_ROOT))


def _imports(tree: ast.AST) -> list[str]:
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def _dotted(node: ast.AST) -> str:
    if isinstance(node, ast.Attribute):
        return f"{_dotted(node.value)}.{node.attr}"
    return node.id if isinstance(node, ast.Name) else ""


_SUPPRESSION = re.compile(
    r"#\s*(noqa\b|type:\s*ignore|ty:\s*ignore|pyright:\s*ignore|pragma:\s*no\s*cover)"
)


@pytest.mark.parametrize(
    "path", _python_files(_SRC, _ROOT / "tests", _ROOT / "scripts"), ids=_rel
)
def test_no_lint_type_or_coverage_suppressions(path):
    """Fix the finding; shared migrations are immutable and exempt."""
    tokens = tokenize.generate_tokens(io.StringIO(path.read_text()).readline)
    assert not [
        f"{path.name}:{tok.start[0]}: {tok.string}"
        for tok in tokens
        if tok.type == tokenize.COMMENT and _SUPPRESSION.search(tok.string)
    ]


@pytest.mark.parametrize("path", _python_files(_ROOT / "tests"), ids=_rel)
def test_tests_are_not_skipped_or_expected_to_fail_unconditionally(path):
    tree = ast.parse(path.read_text())
    assert not [
        f"{path.name}:{node.lineno}"
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute)
        and _dotted(node) in {"pytest.mark.skip", "pytest.mark.xfail", "pytest.xfail"}
    ]


def test_fakes_live_in_test_support():
    fakes_dir = _ROOT / "tests/support/fakes"
    assert not [
        f"{_rel(path)}: {node.name}"
        for path in _python_files(_ROOT / "tests")
        if fakes_dir not in path.parents
        for node in ast.walk(ast.parse(path.read_text()))
        if isinstance(node, ast.ClassDef) and node.name.startswith("Fake")
    ]


@pytest.mark.parametrize("path", _python_files(_SRC / "rendering"), ids=_rel)
def test_rendering_is_synchronous_and_performs_no_io(path):
    tree = ast.parse(path.read_text())
    io_modules = (
        "sqlalchemy",
        "asyncpg",
        "httpx",
        "httpx2",
        "learn_to_cloud.repositories",
    )
    assert not [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.AsyncFunctionDef | ast.Await)
    ]
    assert not [
        name
        for name in _imports(tree)
        if any(name == root or name.startswith(f"{root}.") for root in io_modules)
    ]


_SYNC_IO_IMPORTS = ("requests", "urllib.request", "psycopg", "psycopg2")
_SYNC_IO_CALLS = {"time.sleep", "httpx.Client", "httpx2.Client"}


@pytest.mark.parametrize(
    "path",
    [p for p in _python_files(_SRC) if _SRC / "migrations" not in p.parents],
    ids=_rel,
)
def test_runtime_io_is_asynchronous(path):
    """Request-serving code must not block the event loop on network or DB I/O."""
    tree = ast.parse(path.read_text())
    assert not [
        name
        for name in _imports(tree)
        if any(name == root or name.startswith(f"{root}.") for root in _SYNC_IO_IMPORTS)
    ]
    assert not [
        f"{node.lineno}: {_dotted(node.func)}"
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and _dotted(node.func) in _SYNC_IO_CALLS
    ]


def test_github_api_host_is_owned_by_the_github_clients():
    """Verification reads go through ``GitHub``; OAuth identity uses core/auth."""
    allowed = {"verification/github_api.py", "core/auth.py"}
    assert {
        str(path.relative_to(_SRC))
        for path in _python_files(_SRC)
        if re.search(r"api\.github\.com", path.read_text())
    } <= allowed


def _requires_login(route: APIRoute) -> bool:
    pending = [route.dependant]
    while pending:
        dependant = pending.pop()
        if dependant.call is require_authenticated_account:
            return True
        pending.extend(dependant.dependencies)
    return False


def test_only_protected_pages_redirect_to_login():
    """JSON and HTMX endpoints answer 401; page navigation redirects with 303."""
    routes = [
        r
        for name in route_modules.__all__
        for r in getattr(route_modules, name).routes
        if isinstance(r, APIRoute)
    ]
    machine = [r for r in routes if r.path.startswith(("/api/", "/htmx/"))]
    pages = [
        r
        for r in routes
        if r not in machine and not r.path.startswith("/auth/") and _requires_login(r)
    ]
    assert pages
    assert [r.path for r in machine if isinstance(r, LoginRedirectRoute)] == []
    assert [r.path for r in pages if not isinstance(r, LoginRedirectRoute)] == []


def test_indexes_and_constraints_have_explicit_names():
    """Unnamed indexes and checks get server-generated names migrations can't target."""
    unnamed = [
        f"{table.name}: {type(item).__name__}"
        for table in models.Base.metadata.sorted_tables
        for item in [*table.constraints, *table.indexes]
        if isinstance(item, CheckConstraint | UniqueConstraint | Index)
        and not isinstance(item.name, str)
    ]
    assert unnamed == []


_MD_LINK = re.compile(r"\]\(([^)\s]+)\)")
_AGENT_DOCS = sorted(
    [
        *(_ROOT / "docs").rglob("*.md"),
        *(_ROOT / ".github").rglob("*.md"),
        _ROOT / "README.md",
    ]
)


def _anchors(markdown: str) -> set[str]:
    return {
        re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")
        for heading in re.findall(r"^#+\s+(.*)$", markdown, re.MULTILINE)
    }


def _broken_links(source: Path, text: str) -> list[str]:
    broken = []
    for target in _MD_LINK.findall(text):
        if target.startswith(("http://", "https://", "mailto:")):
            prefix = "https://github.com/learntocloud/learn-to-cloud-app/"
            if not target.startswith(prefix):
                continue
            target = re.sub(r"^(blob|tree)/main/", "", target.removeprefix(prefix))
            path_part, _, anchor = target.partition("#")
            resolved = _ROOT / path_part
        else:
            path_part, _, anchor = target.partition("#")
            resolved = (source.parent / path_part) if path_part else source
        if not resolved.exists():
            broken.append(target)
        elif anchor and resolved.suffix == ".md":
            if anchor not in _anchors(resolved.read_text()):
                broken.append(target)
    return broken


@pytest.mark.parametrize("path", _AGENT_DOCS, ids=_rel)
def test_documentation_links_resolve(path):
    assert _broken_links(path, path.read_text()) == []


def test_alert_descriptions_link_to_existing_runbook_sections():
    monitoring = _ROOT / "infra/monitoring.tf"
    links = re.findall(r"(https://github\.com/\S+?\.md#[\w-]+)", monitoring.read_text())
    assert links
    assert _broken_links(monitoring, "".join(f"]({link})" for link in links)) == []


def test_dog_food_reference_covers_every_submission_type():
    reference = (_ROOT / ".github/agents/dog-food/reference.md").read_text()
    assert [t.value for t in SubmissionType if f"`{t.value}`" not in reference] == []
