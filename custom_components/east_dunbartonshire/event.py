"""Event platform for the East Dunbartonshire integration."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import EastDunbartonshireConfigEntry
from .entity import PropertyEntity
from .planning import PLANNING_URL, PlanningApplication, PlanningCoordinator

# The coordinators do the fetching.
PARALLEL_UPDATES = 0

EVENT_NEW_APPLICATION = "new_application"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EastDunbartonshireConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the event entity."""
    async_add_entities(
        [NewPlanningApplicationEvent(entry.runtime_data.planning, entry, "planning_new")]
    )


class NewPlanningApplicationEvent(PropertyEntity[PlanningCoordinator], EventEntity):
    """Fires once for each application that appears nearby."""

    _attr_translation_key = "new_planning_application"
    _attr_event_types = [EVENT_NEW_APPLICATION]

    @callback
    def _handle_coordinator_update(self) -> None:
        # After a failure, the data is still from the last successful update.
        if self.coordinator.last_update_success:
            for application in self.coordinator.data.applications:
                if application.reference in self.coordinator.data.new:
                    self._async_announce(application)
        super()._handle_coordinator_update()

    @callback
    def _async_announce(self, application: PlanningApplication) -> None:
        self._trigger_event(
            EVENT_NEW_APPLICATION,
            {
                "reference": application.reference,
                "address": application.address,
                "description": application.description,
                "distance_m": application.distance_m,
                "url": PLANNING_URL,
            },
        )
        self.async_write_ha_state()
