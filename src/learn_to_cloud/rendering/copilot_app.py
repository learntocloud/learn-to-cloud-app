"""Links that open a pre-filled session in the GitHub Copilot app."""

from __future__ import annotations

from urllib.parse import quote, urlencode

# https://docs.github.com/copilot/how-tos/github-copilot-app/open-with-deep-links
_LAUNCHER_URL = "https://github.com/copilot/app/launch"


def copilot_app_session_url(prompt: str) -> str:
    """Return a launcher URL for a new interactive session with an unsent prompt."""
    app_link = "ghapp://session/new?" + urlencode(
        {"mode": "interactive", "prompt": prompt}, quote_via=quote
    )
    return f"{_LAUNCHER_URL}?open={quote(app_link, safe='')}"
