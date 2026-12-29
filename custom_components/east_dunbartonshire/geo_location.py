"""Geo location platform for East Dunbartonshire planning applications."""

from __future__ import annotations

from typing import Any

from homeassistant.components.geo_location import GeolocationEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform, UnitOfLength
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import EastDunbartonshireConfigEntry
from .planning import PlanningApplication

# The coordinators do the fetching.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EastDunbartonshireConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Keep one map pin for each nearby application."""
    coordinator = entry.runtime_data.planning
    registry = er.async_get(hass)
    pins: dict[str, PlanningApplicationPin] = {}

    @callback
    def _update() -> None:
        # The data from before a failed update still stands.
        if not coordinator.data:
            return
        nearby = {a.reference: a for a in coordinator.data.applications}

        # Remove applications no longer nearby, including any that went while Home
        # Assistant was not running. Removing only the entity would leave it behind
        # as unavailable; removing its registry entry removes both.
        for reference, entity_id in registered_pins(hass, entry).items():
            if reference not in nearby:
                registry.async_remove(entity_id)
        for reference in pins.keys() - nearby.keys():
            del pins[reference]

        for reference in pins.keys() & nearby.keys():
            pins[reference].async_set_application(nearby[reference])
            pins[reference].async_write_ha_state()

        added = {
            reference: PlanningApplicationPin(entry, application)
            for reference, application in nearby.items()
            if reference not in pins
        }
        pins.update(added)
        async_add_entities(added.values())

    entry.async_on_unload(coordinator.async_add_listener(_update))
    _update()


def _unique_id_prefix(entry: ConfigEntry) -> str:
    return f"{entry.entry_id}_geo_"


@callback
def registered_pins(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, str]:
    """Return the entity ID of each application with a pin, including before a restart."""
    prefix = _unique_id_prefix(entry)
    return {
        item.unique_id.removeprefix(prefix): item.entity_id
        for item in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if item.domain == Platform.GEO_LOCATION
    }


class PlanningApplicationPin(GeolocationEvent):
    """A single planning application shown as a map pin."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_source = "east_dunbartonshire_planning"
    _attr_unit_of_measurement = UnitOfLength.KILOMETERS

    def __init__(
        self, entry: EastDunbartonshireConfigEntry, application: PlanningApplication
    ) -> None:
        """Name the pin after the application's reference."""
        self._attr_unique_id = f"{_unique_id_prefix(entry)}{application.reference}"
        self._attr_name = application.reference
        self.async_set_application(application)

    @callback
    def async_set_application(self, application: PlanningApplication) -> None:
        """Update the pin from the latest details."""
        self._attr_latitude = application.latitude
        self._attr_longitude = application.longitude
        self._attr_distance = application.distance_m / 1000
        self._attr_extra_state_attributes: dict[str, Any] = {
            "address": application.address,
            "description": application.description,
            "date_modified": (
                application.date_modified.isoformat() if application.date_modified else None
            ),
            "url": application.url,
        }
