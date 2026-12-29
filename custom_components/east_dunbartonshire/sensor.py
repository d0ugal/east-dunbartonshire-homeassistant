"""Sensor platform for the East Dunbartonshire integration."""

from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import EastDunbartonshireConfigEntry
from .air_quality import ATTRIBUTION, SITES, AirQualityCoordinator, AirQualityReading
from .bins import BinCollection, BinsCoordinator
from .const import BIN_TYPES
from .entity import AIR_QUALITY, ROADS, SCHOOLS, CouncilEntity, PropertyEntity
from .gritting import GrittingCoordinator
from .planning import PlanningCoordinator
from .school_holidays import SchoolHolidayEvent, SchoolHolidaysCoordinator

# The coordinators do the fetching.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EastDunbartonshireConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    data = entry.runtime_data
    council = data.council
    async_add_entities(
        [
            *(BinSensor(data.bins, entry, bin_class) for bin_class in BIN_TYPES),
            PlanningApplicationsSensor(data.planning, entry, "planning_nearby"),
        ]
    )
    council.async_add_entities(
        entry.entry_id,
        lambda: async_add_entities(
            [
                SchoolHolidayYearsSensor(council.school_holidays, "school_holiday_years"),
                NextSchoolBreakSensor(council.school_holidays, "next_school_break"),
                GrittingSensor(council.gritting, "gritting_action"),
                *(AirQualitySensor(council.air_quality, site) for site in SITES),
            ]
        ),
    )


class BinSensor(PropertyEntity[BinsCoordinator], SensorEntity):
    """The next collection date of one type of bin."""

    _attr_device_class = SensorDeviceClass.DATE

    def __init__(
        self, coordinator: BinsCoordinator, entry: EastDunbartonshireConfigEntry, bin_class: str
    ) -> None:
        """Set up the sensor for a type of bin."""
        super().__init__(coordinator, entry, bin_class)
        self._bin_class = bin_class
        self._attr_translation_key = BIN_TYPES[bin_class]

    def _collection(self) -> BinCollection | None:
        collections = self.coordinator.data or []
        return next((c for c in collections if c.bin_class == self._bin_class), None)

    @property
    def available(self) -> bool:
        """Stay available through a failed fetch until the known date has passed."""
        known = self.native_value
        return super().available or (known is not None and known >= dt_util.now().date())

    @property
    def native_value(self) -> date | None:
        """Return the date, or None if the property does not have this bin."""
        collection = self._collection()
        return collection.next_date if collection else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return how far away the date is."""
        collection = self._collection()
        if not collection:
            return {}
        return {"days_until": (collection.next_date - dt_util.now().date()).days}


class SchoolHolidayYearsSensor(CouncilEntity[SchoolHolidaysCoordinator], SensorEntity):
    """The school years with published dates. It changes when a new one comes out."""

    _attr_translation_key = "school_holiday_years"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_info = SCHOOLS

    @property
    def native_value(self) -> str | None:
        """Return the years, such as "26-27, 27-28"."""
        if not self.coordinator.data:
            return None
        return ", ".join(self.coordinator.data.available_years)


class NextSchoolBreakSensor(CouncilEntity[SchoolHolidaysCoordinator], SensorEntity):
    """First day of the next school break."""

    _attr_translation_key = "next_school_break"
    _attr_device_class = SensorDeviceClass.DATE
    _attr_device_info = SCHOOLS

    def _next_break(self) -> SchoolHolidayEvent | None:
        if not self.coordinator.data:
            return None
        return self.coordinator.data.next_break(dt_util.now().date())

    @property
    def native_value(self) -> date | None:
        """Return the first day."""
        upcoming = self._next_break()
        return upcoming.start if upcoming else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the details of the break."""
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


class PlanningApplicationsSensor(PropertyEntity[PlanningCoordinator], SensorEntity):
    """How many planning applications are nearby."""

    _attr_translation_key = "nearby_planning_applications"

    @property
    def native_value(self) -> int | None:
        """Return the number of applications."""
        return len(self.coordinator.data.applications) if self.coordinator.data else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the ten most recent applications."""
        if not self.coordinator.data:
            return {}
        return {
            "search_radius_m": self.coordinator.data.search_radius_m,
            "applications": [
                {
                    "reference": a.reference,
                    "address": a.address,
                    "description": a.description,
                    "date_modified": a.date_modified.isoformat() if a.date_modified else None,
                    "distance_m": a.distance_m,
                    "url": a.url,
                }
                for a in self.coordinator.data.applications[:10]
            ],
        }


class GrittingSensor(CouncilEntity[GrittingCoordinator], SensorEntity):
    """The council's gritting action in its own words, unknown without a current report."""

    _attr_translation_key = "gritting_action"
    _attr_device_info = ROADS

    @property
    def native_value(self) -> str | None:
        """Return the action, as far as fits in a state."""
        report = self.coordinator.data
        # Home Assistant does not accept states over 255 characters.
        return report.action[:255] if report and report.is_current() else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the whole report, and its date."""
        report = self.coordinator.data
        if not report:
            return {}
        return {
            "action": report.action,
            "forecast": report.forecast,
            "reported": report.reported.isoformat(),
        }


class AirQualitySensor(CouncilEntity[AirQualityCoordinator], SensorEntity):
    """Daily Air Quality Index at one monitoring site, unknown without a current reading."""

    _attr_translation_key = "air_quality"
    _attr_state_class = SensorStateClass.MEASUREMENT
    # The index has no physical unit, so this names the scale.
    _attr_native_unit_of_measurement = "DAQI"
    _attr_attribution = ATTRIBUTION
    _attr_device_info = AIR_QUALITY

    def __init__(self, coordinator: AirQualityCoordinator, site: str) -> None:
        """Set up the sensor for a monitoring site."""
        super().__init__(coordinator, f"air_quality_{site.lower()}")
        self._site = site
        self._attr_translation_placeholders = {"site": SITES[site]}

    def _reading(self) -> AirQualityReading | None:
        reading = (self.coordinator.data or {}).get(self._site)
        return reading if reading and reading.is_current() else None

    @property
    def native_value(self) -> int | None:
        """Return the index."""
        reading = self._reading()
        return reading.index if reading else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return what the index is based on."""
        reading = self._reading()
        if not reading:
            return {}
        return {
            "band": reading.band,
            "measured": reading.measured.isoformat(),
            "pollutants": reading.pollutants,
        }
