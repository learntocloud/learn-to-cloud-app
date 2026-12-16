"""Tests for GitHub Copilot app deep links."""

from urllib.parse import parse_qs, urlparse

import pytest

from learn_to_cloud.rendering.copilot_app import copilot_app_session_url


@pytest.mark.unit
def test_session_url_round_trips_prompt_through_launcher():
    prompt = "Quiz me on chmod 755 & ls -l?\nOne question at a time #1."
    url = urlparse(copilot_app_session_url(prompt))

    assert (url.scheme, url.netloc, url.path) == (
        "https",
        "github.com",
        "/copilot/app/launch",
    )
    (app_link,) = parse_qs(url.query)["open"]
    app = urlparse(app_link)
    assert (app.scheme, app.netloc, app.path) == ("ghapp", "session", "/new")
    assert parse_qs(app.query) == {
        "mode": ["interactive"],
        "prompt": [prompt],
    }
