"""Check that Report issue links prefill only safe page context.

Run against a server started with ``uv run poe dev``:

    uv run --with playwright python scripts/dogfood_report_issue_prefill.py

Exit status: 0 when all checks pass, 2 when a check fails, 1 on an error.
"""

from __future__ import annotations

import importlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
ISSUE_URL = "https://github.com/learntocloud/learn-to-cloud-app/issues/new"
AUTOMATIC_FIELDS = {"template", "title", "location", "page-url", "diagnostics"}
REPORT_LINK = "a[data-report-issue]"


def get_base_url() -> str:
    if base_url := os.environ.get("DOGFOOD_BASE_URL"):
        return base_url.rstrip("/")
    state = json.loads((REPO_ROOT / ".dev-server.json").read_text())
    return f"http://127.0.0.1:{state['port']}"


def get_dogfood_cookie() -> dict[str, Any]:
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "dogfood_session.py")],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def decorate_and_extract(page: Any, selector: str) -> str | None:
    page.wait_for_selector(selector, timeout=10000)
    page.evaluate(
        """(sel) => document.querySelector(sel)
            ?.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true }))""",
        selector,
    )
    page.wait_for_timeout(200)
    return page.get_attribute(selector, "href")


def validate_issue_url(href: str | None, expectations: dict[str, Any]) -> list[str]:
    """Return the names of failed checks for one Report issue link."""
    url = urlsplit(href or "")
    params = {key: values[0] for key, values in parse_qs(url.query).items()}
    title = params.get("title", "")
    location = params.get("location", "")
    diagnostics = params.get("diagnostics", "")
    checks = {
        "correct repository": f"{url.scheme}://{url.netloc}{url.path}" == ISSUE_URL,
        "title present": bool(title),
        "correct issue form": params.get("template") == expectations["template"],
        "only context is prefilled": params.keys() <= AUTOMATIC_FIELDS,
        "page url contains only route": params.get("page-url")
        == expectations["page_url"],
        "report time present": bool(
            re.search(r"Reported at: \d{4}-\d{2}-\d{2}T", diagnostics)
        ),
        "browser present": bool(re.search(r"Browser: \S", diagnostics)),
        "title contains expected": any(
            part in title for part in expectations["title_contains"]
        ),
        "location contains expected": all(
            part in location for part in expectations["location_contains"]
        ),
    }
    return [name for name, ok in checks.items() if not ok]


def check_pages(page: Any, base_url: str) -> dict[str, Any]:
    console_errors: list[str] = []
    page.on(
        "console",
        lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
    )
    page.on("pageerror", lambda err: console_errors.append(str(err)))

    page.goto(f"{base_url}/", wait_until="domcontentloaded", timeout=15000)
    home_href = decorate_and_extract(page, REPORT_LINK)
    home_failed = validate_issue_url(
        home_href,
        {
            "title_contains": ["Issue"],
            "template": "app_problem.yml",
            "page_url": f"{base_url}/",
            "location_contains": ["page=home"],
        },
    )

    page.goto(f"{base_url}/phase/1", wait_until="domcontentloaded", timeout=15000)
    lesson_path = page.get_attribute('a[href^="/phase/1/"]', "href")
    if not lesson_path:
        raise RuntimeError("No lesson page links found on /phase/1")
    page.goto(f"{base_url}{lesson_path}", wait_until="domcontentloaded", timeout=15000)
    lesson_href = decorate_and_extract(page, REPORT_LINK)
    lesson_failed = validate_issue_url(
        lesson_href,
        {
            "title_contains": ["Issue with"],
            "template": "content_problem.yml",
            "page_url": f"{base_url}{lesson_path}",
            "location_contains": ["phase=1, lesson="],
        },
    )
    return {
        "ok": not home_failed and not lesson_failed and not console_errors,
        "consoleErrors": console_errors,
        "home": {"href": home_href, "failed": home_failed},
        "lesson": {"path": lesson_path, "href": lesson_href, "failed": lesson_failed},
    }


def main() -> int:
    # Not a project dependency; run with `uv run --with playwright`.
    sync_api = importlib.import_module("playwright.sync_api")

    with sync_api.sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            base_url = get_base_url()
            cookie = get_dogfood_cookie()
            context = browser.new_context(viewport={"width": 1400, "height": 900})
            context.add_cookies(
                [
                    {
                        "name": cookie["cookie_name"],
                        "value": cookie["cookie_value"],
                        "domain": cookie["domain"],
                        "path": cookie["path"],
                    }
                ]
            )
            output = check_pages(context.new_page(), base_url)
        except Exception as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        finally:
            browser.close()
    print(json.dumps(output, indent=2))
    return 0 if output["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
