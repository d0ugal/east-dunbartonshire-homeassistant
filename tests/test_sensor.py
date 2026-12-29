"""Tests for sensors whose source can fall behind."""

from __future__ import annotations

from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from .conftest import Council


@pytest.mark.parametrize(
    ("entity_id", "state", "still_valid", "too_old"),
    [
        # A gritting report from yesterday must not say "No Action Required" today.
        (
            "sensor.east_dunbartonshire_roads_gritting_action",
            "No Action Required",
            timedelta(hours=6),
            timedelta(hours=2),
        ),
        (
            "sensor.east_dunbartonshire_air_quality_bearsden",
            "4",
            timedelta(hours=4),
            timedelta(hours=2),
        ),
    ],
)
async def test_an_old_report_becomes_unknown(
    hass: HomeAssistant,
    setup,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    entity_id: str,
    state: str,
    still_valid: timedelta,
    too_old: timedelta,
) -> None:
    await setup(entry)
    assert hass.states.get(entity_id).state == state

    for delta, expected in ((still_valid, state), (too_old, "unknown")):
        freezer.tick(delta)
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert hass.states.get(entity_id).state == expected


async def test_no_gritting_report_outside_winter(
    hass: HomeAssistant, setup, council: Council, entry: MockConfigEntry
) -> None:
    council.respond("gritting", text="<p>The gritting season has ended.</p>")

    await setup(entry)

    state = hass.states.get("sensor.east_dunbartonshire_roads_gritting_action")
    assert state.state == "unknown"
    assert "forecast" not in state.attributes
