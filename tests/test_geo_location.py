"""Tests for the planning application map pins."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from .conftest import A, B, C, Council, planning_response


def _pins(hass: HomeAssistant) -> set[str]:
    return {s.name for s in hass.states.async_all("geo_location")}


async def test_pins_stay_for_90_days(
    hass: HomeAssistant,
    setup,
    council: Council,
    entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    freezer: FrozenDateTimeFactory,
) -> None:
    # Left behind by an application that went while Home Assistant was not running.
    entry.add_to_hass(hass)
    entity_registry.async_get_or_create(
        "geo_location", entry.domain, "entry1_geo_OLD", config_entry=entry
    )
    council.respond("planning", text=planning_response(A, B))
    await setup(entry)
    assert _pins(hass) == {A, B}

    async def update(after: timedelta = timedelta(hours=12, minutes=1), **response) -> None:
        council.respond("planning", **response)
        freezer.tick(after)
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    # Each list only has a week of applications.
    await update(timedelta(days=7), text=planning_response(B, C))
    assert _pins(hass) == {A, B, C}

    for failure in ({"exc": TimeoutError()}, {"text": "<h1>Down for maintenance</h1>"}):
        await update(**failure)
        assert _pins(hass) == {A, B, C}

    # They are remembered while Home Assistant is not running.
    await hass.config_entries.async_unload(entry.entry_id)
    council.respond("planning", text=planning_response())
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _pins(hass) == {A, B, C}

    await update(timedelta(days=83), text=planning_response())
    assert _pins(hass) == {C}
    registered = {
        e.unique_id
        for e in er.async_entries_for_config_entry(entity_registry, entry.entry_id)
        if e.domain == "geo_location"
    }
    assert registered == {f"entry1_geo_{C}"}


async def test_no_applications(
    hass: HomeAssistant, setup, council: Council, entry: MockConfigEntry
) -> None:
    council.respond("planning", text=planning_response())

    await setup(entry)

    assert _pins(hass) == set()
    assert hass.states.get("sensor.home_nearby_planning_applications").state == "0"
