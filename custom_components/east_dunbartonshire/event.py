"""Event platform for the East Dunbartonshire integration."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import EastDunbartonshireConfigEntry
from .entity import PropertyEntity
from .geo_location import registered_pins
from .planning import PlanningApplication, PlanningCoordinator

# The coordinators do the fetching.
PARALLEL_UPDATES = 0

EVENT_NEW_APPLICATION = "new_application"

# Widening the search radius brings in older applications, which are not news.
_NEWS_FOR = timedelta(days=7)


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

    _known: set[str] | None

    async def async_added_to_hass(self) -> None:
        """Pick up from the applications that had map pins before a restart."""
        await super().async_added_to_hass()
        assert self.coordinator.config_entry is not None
        # Without any, this may be the first ever update, when everything is new.
        self._known = set(registered_pins(self.hass, self.coordinator.config_entry)) or None

    @callback
    def _handle_coordinator_update(self) -> None:
        # After a failure, the data is still from the last successful update.
        if self.coordinator.last_update_success:
            applications = {a.reference: a for a in self.coordinator.data.applications}
            if self._known is not None:
                for reference in applications.keys() - self._known:
                    self._async_announce(applications[reference])
            self._known = set(applications)
        super()._handle_coordinator_update()

    @callback
    def _async_announce(self, application: PlanningApplication) -> None:
        changed = application.date_modified
        if changed and changed < dt_util.now().date() - _NEWS_FOR:
            return
        self._trigger_event(
            EVENT_NEW_APPLICATION,
            {
                "reference": application.reference,
                "address": application.address,
                "description": application.description,
                "distance_m": application.distance_m,
                "url": application.url,
            },
        )
        self.async_write_ha_state()
