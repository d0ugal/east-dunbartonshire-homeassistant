"""Tests for the planning application map pins."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from .conftest import Council, planning_response


def _pins(hass: HomeAssistant) -> set[str]:
    return {s.name for s in hass.states.async_all("geo_location")}


async def test_pins_follow_the_applications(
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
    council.respond("planning", text=planning_response("A", "B"))
    await setup(entry)
    assert _pins(hass) == {"A", "B"}

    async def update(**response) -> None:
        council.respond("planning", **response)
        freezer.tick(timedelta(hours=4, minutes=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    await update(text=planning_response("B", "C"))
    assert _pins(hass) == {"B", "C"}

    # The planning server reports errors with a successful status.
    for failure in (
        {"exc": TimeoutError()},
        {"json": {"error": {"code": 400}}},
        {"json": {"features": [], "exceededTransferLimit": True}},
    ):
        await update(**failure)
        assert _pins(hass) == {"B", "C"}

    registered = {
        e.unique_id
        for e in er.async_entries_for_config_entry(entity_registry, entry.entry_id)
        if e.domain == "geo_location"
    }
    assert registered == {"entry1_geo_B", "entry1_geo_C"}


async def test_an_application_with_empty_fields(
    hass: HomeAssistant, setup, council: Council, entry: MockConfigEntry
) -> None:
    empty = {"REFVAL": None, "KEYVAL": "A", "ADDRESS": None, "DESCRIPTION": None}
    centroid = {"x": -3.1746, "y": 55.9525}
    council.respond("planning", json={"features": [{"attributes": empty, "centroid": centroid}]})

    await setup(entry)

    (pin,) = hass.states.async_all("geo_location")
    assert pin.name == "A"
    assert (pin.attributes["address"], pin.attributes["description"]) == ("", "")


async def test_no_applications(
    hass: HomeAssistant, setup, council: Council, entry: MockConfigEntry
) -> None:
    council.respond("planning", json={"features": []})

    await setup(entry)

    assert _pins(hass) == set()
    assert hass.states.get("sensor.home_nearby_planning_applications").state == "0"
