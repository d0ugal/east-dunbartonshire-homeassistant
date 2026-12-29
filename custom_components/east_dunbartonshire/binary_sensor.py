"""Binary sensor platform for the East Dunbartonshire integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import EastDunbartonshireConfigEntry
from .bins import BinCollection, BinsCoordinator
from .entity import GARDEN_WASTE, SCHOOLS, CouncilEntity, PropertyEntity
from .garden_waste import GardenWasteCoordinator
from .school_holidays import SchoolHolidaysCoordinator

# The coordinators do the fetching.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EastDunbartonshireConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the binary sensors."""
    data = entry.runtime_data
    async_add_entities([BinCollectionTodaySensor(data.bins, entry, "bin_collection_today")])
    schools = data.council.school_holidays
    data.council.async_add_entities(
        entry.entry_id,
        lambda: async_add_entities(
            [
                SchoolHolidayTodaySensor(schools, "school_holiday_today"),
                InServiceDayTodaySensor(schools, "in_service_day_today"),
                SchoolDaySensor(schools, "today", 0),
                SchoolDaySensor(schools, "tomorrow", 1),
                PermitsOnSaleSensor(data.council.garden_waste, "garden_waste_permits_on_sale"),
            ]
        ),
    )


class BinCollectionTodaySensor(PropertyEntity[BinsCoordinator], BinarySensorEntity):
    """On all day when at least one bin is due for collection."""

    _attr_translation_key = "bin_collection_today"

    def _known_collections(self) -> list[BinCollection]:
        """Collections from the last successful fetch that have not passed."""
        today = dt_util.now().date()
        return [c for c in self.coordinator.data or [] if c.next_date >= today]

    @property
    def available(self) -> bool:
        """Stay available through a failed fetch while the known dates still apply."""
        return bool(self._known_collections())

    @property
    def is_on(self) -> bool:
        """Return whether any bin is due."""
        return bool(self._bins_today())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return which bins are due."""
        return {"bins": self._bins_today()}

    def _bins_today(self) -> list[str]:
        today = dt_util.now().date()
        return [c.name for c in self._known_collections() if c.next_date == today]


class SchoolBinarySensor(CouncilEntity[SchoolHolidaysCoordinator], BinarySensorEntity):
    """Something about the school calendar, unknown beyond the published dates."""

    _attr_device_info = SCHOOLS


class SchoolHolidayTodaySensor(SchoolBinarySensor):
    """On during a school holiday, including its weekends."""

    _attr_translation_key = "school_holiday_today"

    @property
    def is_on(self) -> bool | None:
        """Return whether today is in a holiday."""
        today = dt_util.now().date()
        if not self.coordinator.data or not self.coordinator.data.covers(today):
            return None
        return any(e.includes(today) for e in self.coordinator.data.holidays)


class InServiceDayTodaySensor(SchoolBinarySensor):
    """On when the schools are open to staff only."""

    _attr_translation_key = "in_service_day_today"

    @property
    def is_on(self) -> bool | None:
        """Return whether today is an in-service day."""
        today = dt_util.now().date()
        if not self.coordinator.data or not self.coordinator.data.covers(today):
            return None
        return any(e.includes(today) for e in self.coordinator.data.in_service_days)


class SchoolDaySensor(SchoolBinarySensor):
    """On when pupils are due in school: not a weekend, holiday or in-service day."""

    def __init__(self, coordinator: SchoolHolidaysCoordinator, when: str, offset_days: int) -> None:
        """Set up the sensor for a day relative to today."""
        super().__init__(coordinator, f"school_day_{when}")
        self._offset = timedelta(days=offset_days)
        self._attr_translation_key = f"school_day_{when}"

    @property
    def is_on(self) -> bool | None:
        """Return whether pupils are due in school."""
        if not self.coordinator.data:
            return None
        return self.coordinator.data.is_school_day(dt_util.now().date() + self._offset)


class PermitsOnSaleSensor(CouncilEntity[GardenWasteCoordinator], BinarySensorEntity):
    """On from when a season's garden waste permits go on sale until it ends."""

    _attr_translation_key = "garden_waste_permits_on_sale"
    _attr_device_info = GARDEN_WASTE

    @property
    def is_on(self) -> bool | None:
        """Return whether a permit can be bought."""
        if not self.coordinator.data:
            return None
        return self.coordinator.data.is_open(dt_util.now().date())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the year of the season that the council last mentioned."""
        return {"season": self.coordinator.data.season} if self.coordinator.data else {}
