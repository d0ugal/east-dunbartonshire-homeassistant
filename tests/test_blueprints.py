"""Checks on the blueprints that do not need Home Assistant."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
FOLDER = "blueprints/automation/east_dunbartonshire"
BLUEPRINTS = sorted((ROOT / FOLDER).glob("*.yaml"))


@pytest.mark.parametrize("path", BLUEPRINTS, ids=lambda p: p.stem)
def test_blueprint_is_importable_and_uses_every_input(path):
    text = path.read_text()
    url = f"https://github.com/d0ugal/east-dunbartonshire-homeassistant/blob/main/{FOLDER}/{path.name}"
    assert f"source_url: {url}\n" in text
    assert path.name in (ROOT / "README.md").read_text()

    header, _, automation = text.partition("\nmode:")
    declared = re.findall(r"^    (\w+):$", header.partition("  input:\n")[2], re.MULTILINE)
    assert declared
    assert set(declared) == set(re.findall(r"!input (\w+)", automation))
