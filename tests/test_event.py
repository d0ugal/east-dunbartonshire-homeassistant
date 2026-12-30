"""Tests for announcing new planning applications."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
)

from .conftest import A, B, C, Council, D, planning_response

ENTITY = "event.home_new_planning_application"


async def test_each_new_application_is_announced_once(
    hass: HomeAssistant,
    setup,
    council: Council,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    changes = async_capture_events(hass, "state_changed")

    def announced() -> list[str]:
        found = [
            e.data["new_state"].attributes["reference"]
            for e in changes
            if e.data["entity_id"] == ENTITY
            and e.data["new_state"].state not in ("unknown", "unavailable")
            and (e.data["old_state"] is None or e.data["old_state"].state != "unavailable")
        ]
        changes.clear()
        return sorted(found)

    async def update(**response) -> None:
        council.respond("planning", **response)
        freezer.tick(timedelta(hours=12, minutes=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    # Everything is new the first time, so none of it is news.
    council.respond("planning", text=planning_response(A))
    await setup(entry)
    assert announced() == []

    await update(text=planning_response(A, B, C))
    assert announced() == [B, C]
    state = hass.states.get(ENTITY)
    assert state.attributes["address"] == "1 Example Street, Edinburgh"
    assert state.attributes["event_type"] == "new_application"

    await update(exc=TimeoutError())
    await update(text=planning_response(A, B, C))
    assert announced() == []

    # Nor when it leaves the list, or comes back.
    await update(text=planning_response("TP/ED/26/2000"))
    assert announced() == ["TP/ED/26/2000"]
    await update(text=planning_response(A, B, C))
    assert announced() == []

    # One that appears while Home Assistant is not running is announced afterwards.
    await hass.config_entries.async_unload(entry.entry_id)
    council.respond("planning", text=planning_response(A, B, C, D))
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert announced() == [D]


async def test_older_applications_from_a_wider_search_are_not_news(
    hass: HomeAssistant, setup, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await setup(entry)
    freezer.tick(timedelta(days=3))

    hass.config_entries.async_update_entry(entry, options={"radius": 2000})
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)

    assert hass.states.get("sensor.home_nearby_planning_applications").state == "3"
    assert hass.states.get(ENTITY).state == "unknown"
