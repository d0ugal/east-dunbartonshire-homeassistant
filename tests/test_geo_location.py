"""Unit tests for the planning application map pins."""

import asyncio
from types import SimpleNamespace
from unittest.mock import Mock, patch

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


def _registered(domain, unique_id):
    return SimpleNamespace(
        domain=domain, unique_id=unique_id, entity_id=f"{domain}.{unique_id.lower()}"
    )


class _Registry:
    def __init__(self, *entries):
        self.entries = list(entries)

    def async_remove(self, entity_id):
        self.entries = [e for e in self.entries if e.entity_id != entity_id]


def test_an_update_only_changes_the_pins_that_differ():
    coordinator = SimpleNamespace(data=_data("A", "B"), async_add_listener=Mock())
    registry = _Registry(
        _registered("geo_location", "entry1_geo_OLD"),  # went while not running
        _registered("sensor", "entry1_food-caddy"),
    )
    hass = SimpleNamespace(
        data={DOMAIN: {"entry1_planning": coordinator}}, entity_registry=registry
    )
    entry = SimpleNamespace(entry_id="entry1", async_on_unload=Mock())
    added = []

    def add_entities(entities):
        for entity in entities:
            added.append(entity._attr_name)
            registry.entries.append(_registered("geo_location", entity.unique_id))

    def registered():
        return [e.unique_id for e in registry.entries]

    with patch.object(PlanningApplicationGeoLocation, "async_write_ha_state", Mock(), create=True):
        asyncio.run(async_setup_entry(hass, entry, add_entities))
        assert added == ["A", "B"]
        assert registered() == ["entry1_food-caddy", "entry1_geo_A", "entry1_geo_B"]

        added.clear()
        coordinator.data = _data("B", "C")
        coordinator.async_add_listener.call_args.args[0]()
        assert added == ["C"]
        assert registered() == ["entry1_food-caddy", "entry1_geo_B", "entry1_geo_C"]

    entry.async_on_unload.assert_called_once_with(coordinator.async_add_listener.return_value)
