"""Pipeline player pairing logic exercised with the existing Node runtime."""

import subprocess
from pathlib import Path

import pytest


@pytest.mark.unit
def test_pipeline_pairing() -> None:
    script = (
        Path(__file__).parents[2] / "src/learn_to_cloud/static/js/pipeline-player.js"
    )
    harness = Path(__file__).with_name("pipeline_player_frontend.cjs")
    subprocess.run(
        ["node", str(harness), str(script)],
        check=True,
        capture_output=True,
        text=True,
    )
