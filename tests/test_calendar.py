"""Tests for the calendars, through the action automations use."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.east_dunbartonshire.const import DOMAIN


@pytest.mark.parametrize(
    ("entity_id", "end", "expected"),
    [
        (
            "calendar.home_bin_collections",
            "2027-01-10",
            [
                ("Food caddy collection", "2026-12-29", "2026-12-30"),
                ("Grey bin collection", "2026-12-30", "2026-12-31"),
            ],
        ),
        (
            "calendar.east_dunbartonshire_schools_school_holidays",
            "2027-03-01",
            [
                ("Christmas and New Year", "2026-12-24", "2027-01-05"),
                ("January break", "2027-02-15", "2027-02-18"),
            ],
        ),
        (
            "calendar.east_dunbartonshire_schools_in_service_days",
            "2027-03-01",
            [("In-Service Day", "2027-02-17", "2027-02-18")],
        ),
    ],
)
async def test_events(
    hass: HomeAssistant, setup, entry: MockConfigEntry, entity_id: str, end: str, expected: list
) -> None:
    await setup(entry)

    response = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": entity_id,
            "start_date_time": "2026-12-29 00:00:00",
            "end_date_time": f"{end} 00:00:00",
        },
        blocking=True,
        return_response=True,
    )

    events = response[entity_id]["events"]
    assert [(e["summary"], e["start"], e["end"]) for e in events] == expected


async def test_the_removed_road_closures_calendar_is_cleaned_up(
    hass: HomeAssistant, setup, entry: MockConfigEntry, entity_registry: er.EntityRegistry
) -> None:
    entry.add_to_hass(hass)
    old = entity_registry.async_get_or_create(
        "calendar", DOMAIN, "east_dunbartonshire_road_closures_calendar", config_entry=entry
    )

    await setup(entry)

    assert entity_registry.async_get(old.entity_id) is None
