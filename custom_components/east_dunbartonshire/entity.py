"""Base entities, which put every entity on the right device."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import EastDunbartonshireConfigEntry
from .const import DOMAIN
from .coordinator import SourceCoordinator

# These identifiers are stored by Home Assistant, so they cannot be tidied up.
SCHOOLS = DeviceInfo(
    identifiers={(DOMAIN, "east_dunbartonshire_school_holidays")},
    name="East Dunbartonshire Schools",
)
ROADS = DeviceInfo(
    identifiers={(DOMAIN, "east_dunbartonshire_gritting")},
    name="East Dunbartonshire Roads",
)
AIR_QUALITY = DeviceInfo(
    identifiers={(DOMAIN, "east_dunbartonshire_air_quality")},
    name="East Dunbartonshire Air Quality",
)


class PropertyEntity[CoordinatorT: SourceCoordinator[Any]](CoordinatorEntity[CoordinatorT]):
    """An entity about one address."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: CoordinatorT, entry: EastDunbartonshireConfigEntry, key: str
    ) -> None:
        """Put the entity on the address's device."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title
        )


class CouncilEntity[CoordinatorT: SourceCoordinator[Any]](CoordinatorEntity[CoordinatorT]):
    """An entity that is the same for every address."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: CoordinatorT, key: str) -> None:
        """Give the entity an ID that does not depend on a config entry."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{DOMAIN}_{key}"
