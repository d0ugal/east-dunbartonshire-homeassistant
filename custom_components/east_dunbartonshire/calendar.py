"""Calendar platform for the East Dunbartonshire integration."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import EastDunbartonshireConfigEntry
from .bins import BinCollection, BinsCoordinator
from .entity import ROADS, SCHOOLS, CouncilEntity, PropertyEntity
from .road_closures import RoadClosure, RoadClosuresCoordinator
from .school_holidays import SchoolHolidayEvent, SchoolHolidaysCoordinator

# The coordinators do the fetching.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EastDunbartonshireConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the calendars."""
    data = entry.runtime_data
    council = data.council
    async_add_entities([BinCollectionsCalendar(data.bins, entry, "calendar")])
    council.async_add_entities(
        entry.entry_id,
        lambda: async_add_entities(
            [
                SchoolHolidaysCalendar(council.school_holidays, "school_holidays_calendar"),
                InServiceDaysCalendar(council.school_holidays, "in_service_days_calendar"),
                RoadClosuresCalendar(council.road_closures, "road_closures_calendar"),
            ]
        ),
    )


class BinCollectionsCalendar(PropertyEntity[BinsCoordinator], CalendarEntity):
    """The next collection of each bin."""

    _attr_translation_key = "bin_collections"

    @property
    def available(self) -> bool:
        """Stay available through a failed fetch while a known date is still to come."""
        return super().available or self.event is not None

    @property
    def event(self) -> CalendarEvent | None:
        """Return the next collection."""
        today = dt_util.now().date()
        upcoming = [c for c in self.coordinator.data or [] if c.next_date >= today]
        if not upcoming:
            return None
        return _bin_event(min(upcoming, key=lambda c: c.next_date))

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return the collections between two dates."""
        return [
            _bin_event(c)
            for c in self.coordinator.data or []
            if start_date.date() <= c.next_date < end_date.date()
        ]


class SchoolCalendar(CouncilEntity[SchoolHolidaysCoordinator], CalendarEntity):
    """Some of the entries in the school calendar."""

    _attr_device_info = SCHOOLS

    def _entries(self) -> list[SchoolHolidayEvent]:
        raise NotImplementedError

    @property
    def event(self) -> CalendarEvent | None:
        """Return the current entry, or else the next."""
        today = dt_util.now().date()
        # Sorted by start.
        return next((_school_event(e) for e in self._entries() if e.end > today), None)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return the entries that overlap two dates."""
        return [
            _school_event(e)
            for e in self._entries()
            if e.start < end_date.date() and e.end > start_date.date()
        ]


class SchoolHolidaysCalendar(SchoolCalendar):
    """School holidays, as whole breaks."""

    _attr_translation_key = "school_holidays"

    def _entries(self) -> list[SchoolHolidayEvent]:
        return self.coordinator.data.holidays if self.coordinator.data else []


class InServiceDaysCalendar(SchoolCalendar):
    """Days when the schools are open to staff only."""

    _attr_translation_key = "in_service_days"

    def _entries(self) -> list[SchoolHolidayEvent]:
        return self.coordinator.data.in_service_days if self.coordinator.data else []


class RoadClosuresCalendar(CouncilEntity[RoadClosuresCoordinator], CalendarEntity):
    """Emergency and scheduled road closures."""

    _attr_translation_key = "road_closures"
    _attr_device_info = ROADS

    def _closures(self) -> list[RoadClosure]:
        return self.coordinator.data.closures if self.coordinator.data else []

    @property
    def event(self) -> CalendarEvent | None:
        """Return a closure in progress, or else the next."""
        now = dt_util.now()
        # Sorted by start.
        return next((_closure_event(c) for c in self._closures() if c.end > now), None)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return the closures that overlap two times."""
        return [
            _closure_event(c) for c in self._closures() if c.start < end_date and c.end > start_date
        ]


def _bin_event(collection: BinCollection) -> CalendarEvent:
    return CalendarEvent(
        start=collection.next_date,
        end=collection.next_date + timedelta(days=1),
        summary=f"{collection.name} collection",
    )


def _school_event(event: SchoolHolidayEvent) -> CalendarEvent:
    return CalendarEvent(start=event.start, end=event.end, summary=event.summary)


def _closure_event(closure: RoadClosure) -> CalendarEvent:
    return CalendarEvent(
        start=closure.start,
        end=closure.end,
        summary=closure.title,
        location=closure.location,
        description=closure.description,
    )
