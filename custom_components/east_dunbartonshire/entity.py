"""Base entities, which put every entity on the right device."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import EastDunbartonshireConfigEntry
from .air_quality import AIR_QUALITY_URL
from .bins import BINS_URL
from .const import DOMAIN
from .coordinator import SourceCoordinator
from .garden_waste import GARDEN_WASTE_URL
from .road_closures import ROAD_CLOSURES_URL
from .school_holidays import SCHOOL_HOLIDAYS_PAGE_URL

# These identifiers are stored by Home Assistant, so they cannot be tidied up.
SCHOOLS = DeviceInfo(
    identifiers={(DOMAIN, "east_dunbartonshire_school_holidays")},
    translation_key="schools",
    entry_type=DeviceEntryType.SERVICE,
    configuration_url=SCHOOL_HOLIDAYS_PAGE_URL,
)
ROADS = DeviceInfo(
    identifiers={(DOMAIN, "east_dunbartonshire_gritting")},
    translation_key="roads",
    entry_type=DeviceEntryType.SERVICE,
    configuration_url=ROAD_CLOSURES_URL,
)
AIR_QUALITY = DeviceInfo(
    identifiers={(DOMAIN, "east_dunbartonshire_air_quality")},
    translation_key="air_quality",
    entry_type=DeviceEntryType.SERVICE,
    configuration_url=AIR_QUALITY_URL,
)
GARDEN_WASTE = DeviceInfo(
    identifiers={(DOMAIN, "east_dunbartonshire_garden_waste")},
    translation_key="garden_waste",
    entry_type=DeviceEntryType.SERVICE,
    configuration_url=GARDEN_WASTE_URL,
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
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=BINS_URL,
        )


class CouncilEntity[CoordinatorT: SourceCoordinator[Any]](CoordinatorEntity[CoordinatorT]):
    """An entity that is the same for every address."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: CoordinatorT, key: str) -> None:
        """Give the entity an ID that does not depend on a config entry."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{DOMAIN}_{key}"
