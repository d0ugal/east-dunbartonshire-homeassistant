"""Unit tests for the planning application map pins."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from custom_components.east_dunbartonshire.const import DOMAIN
from custom_components.east_dunbartonshire.geo_location import (
    PlanningApplicationGeoLocation,
    async_setup_entry,
)
from custom_components.east_dunbartonshire.planning import PlanningApplication, PlanningData


def _data(*references):
    return PlanningData(
        applications=[
            PlanningApplication(ref, "", "", None, "", latitude=55.95, longitude=-3.17)
            for ref in references
        ]
    )


def test_an_update_only_changes_the_pins_that_differ():
    coordinator = SimpleNamespace(data=_data("A", "B"), async_add_listener=Mock())
    hass = SimpleNamespace(
        data={DOMAIN: {"entry1_planning": coordinator}}, async_create_task=asyncio.run
    )
    entry = SimpleNamespace(entry_id="entry1", async_on_unload=Mock())
    added = []

    with (
        patch.object(
            PlanningApplicationGeoLocation, "async_remove", AsyncMock(), create=True
        ) as rm,
        patch.object(PlanningApplicationGeoLocation, "async_write_ha_state", Mock(), create=True),
    ):
        asyncio.run(async_setup_entry(hass, entry, added.extend))
        assert [pin._attr_name for pin in added] == ["A", "B"]

        added.clear()
        coordinator.data = _data("B", "C")
        coordinator.async_add_listener.call_args.args[0]()

        assert [pin._attr_name for pin in added] == ["C"]
        rm.assert_called_once()

    entry.async_on_unload.assert_called_once_with(coordinator.async_add_listener.return_value)
