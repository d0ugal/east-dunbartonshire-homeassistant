"""Tests for diagnostics, which end up in public bug reports."""

from __future__ import annotations

import json

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.diagnostics import (
    get_diagnostics_for_config_entry,
)
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator
from syrupy.assertion import SnapshotAssertion

from .conftest import Council


@pytest.mark.parametrize("working", [True, False])
async def test_reports_each_source_without_personal_details(
    hass: HomeAssistant,
    setup,
    council: Council,
    entry: MockConfigEntry,
    hass_client: ClientSessionGenerator,
    snapshot: SnapshotAssertion,
    working: bool,
) -> None:
    if not working:
        for source in (
            "school_holidays",
            "gritting",
            "road_closures",
            "air_quality",
            "garden_waste",
            "planning",
        ):
            council.respond(source, status=500)
    await setup(entry)

    result = await get_diagnostics_for_config_entry(hass, hass_client, entry)

    assert result == snapshot
    dumped = json.dumps(result).lower()
    for private in ("private", "1000000001", "55.95", "3.17", "2026-12-29", "example street"):
        assert private not in dumped
