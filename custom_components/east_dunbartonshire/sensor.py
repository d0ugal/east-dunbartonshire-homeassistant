"""Sensor platform for the East Dunbartonshire integration."""

from __future__ import annotations

import datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .air_quality import ATTRIBUTION, SITES, AirQualityCoordinator, AirQualityReading
from .const import BIN_TYPES, DOMAIN
from .coordinator import EastDunbartonshireCoordinator
from .gritting import GrittingCoordinator
from .planning import PlanningCoordinator
from .school_holidays import SchoolHolidayEvent, SchoolHolidaysCoordinator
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
    coordinator: EastDunbartonshireCoordinator = data[entry.entry_id]
    entities: list[SensorEntity] = [
        BinSensor(coordinator, entry, bin_class, name) for bin_class, name in BIN_TYPES.items()
    ]
    planning_key = f"{entry.entry_id}_planning"
    if planning_key in data:
        entities.append(PlanningApplicationsSensor(data[planning_key], entry))
    async_add_entities(entities)
    add_shared_entities(
        hass,
        entry,
        lambda: async_add_entities(
            [
                SchoolHolidayYearsSensor(data["school_holidays"]),
                NextSchoolBreakSensor(data["school_holidays"]),
                GrittingSensor(data["gritting"]),
                *(AirQualitySensor(data["air_quality"], site) for site in SITES),
            ]
        ),
    )


# ---------------------------------------------------------------------------
# Bin sensors
# ---------------------------------------------------------------------------


class BinSensor(CoordinatorEntity[EastDunbartonshireCoordinator], SensorEntity):
    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.DATE

    def __init__(
        self,
        coordinator: EastDunbartonshireCoordinator,
        entry: ConfigEntry,
        bin_class: str,
        name: str,
    ) -> None:
        super().__init__(coordinator)
        self._bin_class = bin_class
        self._attr_name = name
        self._attr_unique_id = f"{entry.entry_id}_{bin_class}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
        )

    @property
    def available(self) -> bool:
        """Stay available through a failed fetch until the known date has passed."""
        known = self.native_value
        return super().available or (known is not None and known >= dt_util.now().date())

    @property
    def native_value(self) -> datetime.date | None:
        if not self.coordinator.data:
            return None
        for collection in self.coordinator.data:
            if collection.bin_class == self._bin_class:
                return collection.next_date
        return None

    @property
    def extra_state_attributes(self) -> dict:
        if not self.coordinator.data:
            return {}
        for collection in self.coordinator.data:
            if collection.bin_class == self._bin_class:
                days = (collection.next_date - dt_util.now().date()).days
                return {"days_until": days}
        return {}


# ---------------------------------------------------------------------------
# School holiday sensors
# ---------------------------------------------------------------------------


class SchoolHolidayYearsSensor(CoordinatorEntity[SchoolHolidaysCoordinator], SensorEntity):
    """Tracks which academic years' data is available. Automating on state change detects new releases."""

    _attr_has_entity_name = True
    _attr_name = "School holiday years available"
    _attr_unique_id = "east_dunbartonshire_school_holiday_years"
    _attr_device_info = _SCHOOL_DEVICE

    @property
    def native_value(self) -> str | None:
        if not self.coordinator.data:
            return None
        return ", ".join(self.coordinator.data.available_years)


class NextSchoolBreakSensor(CoordinatorEntity[SchoolHolidaysCoordinator], SensorEntity):
    """First day of the next school break."""

    _attr_has_entity_name = True
    _attr_name = "Next school break"
    _attr_unique_id = "east_dunbartonshire_next_school_break"
    _attr_device_class = SensorDeviceClass.DATE
    _attr_device_info = _SCHOOL_DEVICE

    def _next_break(self) -> SchoolHolidayEvent | None:
        if not self.coordinator.data:
            return None
        return self.coordinator.data.next_break(dt_util.now().date())

    @property
    def native_value(self) -> datetime.date | None:
        upcoming = self._next_break()
        return upcoming.start if upcoming else None

    @property
    def extra_state_attributes(self) -> dict:
        upcoming = self._next_break()
        if not upcoming:
            return {}
        return {
            "name": upcoming.summary,
            "days_until": (upcoming.start - dt_util.now().date()).days,
            "pupils_return": (
                upcoming.pupils_return.isoformat() if upcoming.pupils_return else None
            ),
        }


# ---------------------------------------------------------------------------
# Planning applications sensors
# ---------------------------------------------------------------------------


class PlanningApplicationsSensor(CoordinatorEntity[PlanningCoordinator], SensorEntity):
    _attr_has_entity_name = True
    _attr_name = "Nearby planning applications"
    _attr_native_unit_of_measurement = "applications"

    def __init__(self, coordinator: PlanningCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_planning_nearby"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
        )

    @property
    def native_value(self) -> int | None:
        if not self.coordinator.data:
            return None
        return len(self.coordinator.data.applications)

    @property
    def extra_state_attributes(self) -> dict:
        if not self.coordinator.data:
            return {}
        return {
            "search_radius_m": self.coordinator.data.search_radius_m,
            "applications": [
                {
                    "reference": a.reference,
                    "address": a.address,
                    "description": a.description,
                    "date_modified": (a.date_modified.isoformat() if a.date_modified else None),
                    "distance_m": a.distance_m,
                    "url": a.url,
                }
                for a in self.coordinator.data.applications[:10]
            ],
        }


# ---------------------------------------------------------------------------
# Gritting sensor
# ---------------------------------------------------------------------------


class GrittingSensor(CoordinatorEntity[GrittingCoordinator], SensorEntity):
    """The council's gritting action in its own words, unknown without a current report."""

    _attr_has_entity_name = True
    _attr_name = "Gritting action"
    _attr_icon = "mdi:snowflake-alert"
    _attr_unique_id = "east_dunbartonshire_gritting_action"
    _attr_device_info = DeviceInfo(
        identifiers={(DOMAIN, "east_dunbartonshire_gritting")},
        name="East Dunbartonshire Roads",
    )

    @property
    def native_value(self) -> str | None:
        report = self.coordinator.data
        # Home Assistant does not accept states over 255 characters.
        return report.action[:255] if report and report.is_current() else None

    @property
    def extra_state_attributes(self) -> dict:
        report = self.coordinator.data
        if not report:
            return {}
        return {
            "action": report.action,
            "forecast": report.forecast,
            "reported": report.reported.isoformat(),
        }


# ---------------------------------------------------------------------------
# Air quality sensors
# ---------------------------------------------------------------------------


class AirQualitySensor(CoordinatorEntity[AirQualityCoordinator], SensorEntity):
    """Daily Air Quality Index at one monitoring site, unknown without a current reading."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:air-filter"
    _attr_state_class = SensorStateClass.MEASUREMENT
    # The index has no physical unit, so this names the scale.
    _attr_native_unit_of_measurement = "DAQI"
    _attr_attribution = ATTRIBUTION
    _attr_device_info = DeviceInfo(
        identifiers={(DOMAIN, "east_dunbartonshire_air_quality")},
        name="East Dunbartonshire Air Quality",
    )

    def __init__(self, coordinator: AirQualityCoordinator, site: str) -> None:
        super().__init__(coordinator)
        self._site = site
        self._attr_name = SITES[site]
        self._attr_unique_id = f"east_dunbartonshire_air_quality_{site.lower()}"

    def _reading(self) -> AirQualityReading | None:
        reading = (self.coordinator.data or {}).get(self._site)
        return reading if reading and reading.is_current() else None

    @property
    def native_value(self) -> int | None:
        reading = self._reading()
        return reading.index if reading else None

    @property
    def extra_state_attributes(self) -> dict:
        reading = self._reading()
        if not reading:
            return {}
        return {
            "band": reading.band,
            "measured": reading.measured.isoformat(),
            "pollutants": reading.pollutants,
        }
