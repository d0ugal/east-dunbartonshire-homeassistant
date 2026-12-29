"""Binary sensor platform for the East Dunbartonshire integration."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import BinCollection, EastDunbartonshireCoordinator
from .school_holidays import SchoolHolidaysCoordinator
from .shared import add_shared_entities

_SCHOOL_DEVICE = DeviceInfo(
    identifiers={(DOMAIN, "east_dunbartonshire_school_holidays")},
    name="East Dunbartonshire Schools",
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    data = hass.data[DOMAIN]
    async_add_entities([BinCollectionTodaySensor(data[entry.entry_id], entry)])
    sc: SchoolHolidaysCoordinator = data["school_holidays"]
    add_shared_entities(
        hass,
        entry,
        lambda: async_add_entities(
            [
                SchoolHolidayTodaySensor(sc),
                InServiceDayTodaySensor(sc),
                SchoolDaySensor(sc, "today", 0),
                SchoolDaySensor(sc, "tomorrow", 1),
            ]
        ),
    )


class BinCollectionTodaySensor(
    CoordinatorEntity[EastDunbartonshireCoordinator], BinarySensorEntity
):
    """On all day when at least one bin is due for collection."""

    _attr_has_entity_name = True
    _attr_name = "Bin collection today"
    _attr_icon = "mdi:trash-can"

    def __init__(self, coordinator: EastDunbartonshireCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_bin_collection_today"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
        )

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
        return bool(self._bins_today())

    @property
    def extra_state_attributes(self) -> dict:
        return {"bins": self._bins_today()}

    def _bins_today(self) -> list[str]:
        today = dt_util.now().date()
        return [c.name for c in self._known_collections() if c.next_date == today]


class SchoolHolidayTodaySensor(CoordinatorEntity[SchoolHolidaysCoordinator], BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_name = "School holiday today"
    _attr_unique_id = "east_dunbartonshire_school_holiday_today"
    _attr_device_info = _SCHOOL_DEVICE

    @property
    def is_on(self) -> bool | None:
        today = dt_util.now().date()
        if not self.coordinator.data or not self.coordinator.data.covers(today):
            return None
        return any(
            e.start <= today < e.end
            for e in self.coordinator.data.events
            if not e.is_in_service_day
        )


class InServiceDayTodaySensor(CoordinatorEntity[SchoolHolidaysCoordinator], BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_name = "In-service day today"
    _attr_unique_id = "east_dunbartonshire_in_service_day_today"
    _attr_device_info = _SCHOOL_DEVICE

    @property
    def is_on(self) -> bool:
        if not self.coordinator.data:
            return False
        today = dt_util.now().date()
        return any(
            e.start <= today < e.end for e in self.coordinator.data.events if e.is_in_service_day
        )


class SchoolDaySensor(CoordinatorEntity[SchoolHolidaysCoordinator], BinarySensorEntity):
    """On when pupils are due in school: not a weekend, holiday or in-service day."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:school"
    _attr_device_info = _SCHOOL_DEVICE

    def __init__(self, coordinator: SchoolHolidaysCoordinator, when: str, offset_days: int) -> None:
        super().__init__(coordinator)
        self._offset = timedelta(days=offset_days)
        self._attr_name = f"School day {when}"
        self._attr_unique_id = f"east_dunbartonshire_school_day_{when}"

    @property
    def is_on(self) -> bool | None:
        if not self.coordinator.data:
            return None
        return self.coordinator.data.is_school_day(dt_util.now().date() + self._offset)
