"""School holidays data for East Dunbartonshire."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import RETRY_INTERVAL, UPDATE_INTERVAL
from .errors import describe_error

_LOGGER = logging.getLogger(__name__)

SCHOOL_HOLIDAYS_PAGE_URL = (
    "https://www.eastdunbarton.gov.uk/services/a-z-of-services/"
    "primary-secondary-and-early-years-education/school-holidays/"
)

_IN_SERVICE_KEYWORDS = ("in-service", "teachers return")
_PUPILS_RETURN = "pupils return"
_LAST_DAY = "last day"


@dataclass
class SchoolHolidayEvent:
    summary: str
    start: date
    end: date  # exclusive end per iCal convention
    is_in_service_day: bool
    pupils_return: date | None = None

    @property
    def inclusive_end(self) -> date:
        return self.end - timedelta(days=1)


@dataclass
class SchoolHolidaysData:
    events: list[SchoolHolidayEvent]
    available_years: list[str]  # e.g. ["25-26", "26-27"]

    def covers(self, day: date) -> bool:
        """Whether the published calendars say anything about this day."""
        return bool(self.events) and self.events[0].start <= day < max(e.end for e in self.events)

    def is_school_day(self, day: date) -> bool | None:
        """Whether pupils are in school, or None if the calendar is not published."""
        if not self.covers(day):
            return None
        return day.weekday() < 5 and not any(e.start <= day < e.end for e in self.events)

    def next_break(self, day: date) -> SchoolHolidayEvent | None:
        """The first break starting after this day."""
        return next((e for e in self.events if not e.is_in_service_day and e.start > day), None)


class SchoolHolidaysCoordinator(DataUpdateCoordinator[SchoolHolidaysData]):
    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name="east_dunbartonshire_school_holidays",
            update_interval=UPDATE_INTERVAL,
        )
        self.session = async_get_clientsession(hass)

    async def _async_update_data(self) -> SchoolHolidaysData:
        try:
            holidays = await _fetch_school_holidays(self.session)
        except Exception as err:
            self.update_interval = RETRY_INTERVAL
            raise UpdateFailed(f"Error fetching school holidays: {describe_error(err)}") from None
        self.update_interval = UPDATE_INTERVAL
        return holidays


async def _fetch_school_holidays(session) -> SchoolHolidaysData:
    async with session.get(SCHOOL_HOLIDAYS_PAGE_URL) as resp:
        resp.raise_for_status()
        html = await resp.text()

    ics_urls = re.findall(r'href="([^"]+school-holidays[^"]+\.ics)"', html, re.IGNORECASE)
    if not ics_urls:
        raise ValueError("No calendars found on the school holidays page")
    # Make absolute
    ics_urls = [
        u if u.startswith("http") else f"https://www.eastdunbarton.gov.uk{u}" for u in ics_urls
    ]

    available_years = [_year_from_url(u) for u in ics_urls]

    entries: list[SchoolHolidayEvent] = []
    for url in ics_urls:
        async with session.get(url) as resp:
            resp.raise_for_status()
            ics_text = await resp.text()
        entries.extend(_parse_ics(ics_text))

    return SchoolHolidaysData(events=_build_events(entries), available_years=available_years)


def _build_events(entries: list[SchoolHolidayEvent]) -> list[SchoolHolidayEvent]:
    """Turn the council's entries into in-service days and whole breaks.

    The council lists a break as one entry per weekday, the summer as only its
    first day, and marks school days such as "Pupils return". A break therefore
    runs from its first entry until pupils return, including weekends. If no
    return date is published, it ends after its last listed day.
    """
    events: list[SchoolHolidayEvent] = []
    current: SchoolHolidayEvent | None = None
    for entry in sorted(entries, key=lambda e: e.start):
        summary = entry.summary.lower()
        if entry.is_in_service_day:
            events.append(entry)
        elif _PUPILS_RETURN in summary:
            if current:
                current.end = current.pupils_return = entry.start
            current = None
        elif _LAST_DAY in summary:
            current = None
        elif current and current.summary == entry.summary:
            current.end = max(current.end, entry.end)
        else:
            current = replace(entry)
            events.append(current)
    return sorted(events, key=lambda e: e.start)


def _year_from_url(url: str) -> str:
    m = re.search(r"school-holidays-(\d{2}-\d{2})", url, re.IGNORECASE)
    return m.group(1) if m else url


def _parse_ics(ics_text: str) -> list[SchoolHolidayEvent]:
    events = []
    for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", ics_text, re.DOTALL):
        summary_m = re.search(r"SUMMARY:(.*)", block)
        start_m = re.search(r"DTSTART(?:;VALUE=DATE)?:(\d{8})", block)
        end_m = re.search(r"DTEND(?:;VALUE=DATE)?:(\d{8})", block)

        if not (summary_m and start_m):
            continue

        summary = summary_m.group(1).strip()
        start = _parse_date(start_m.group(1))
        end = _parse_date(end_m.group(1)) if end_m else start + timedelta(days=1)

        is_in_service = any(k in summary.lower() for k in _IN_SERVICE_KEYWORDS)
        events.append(
            SchoolHolidayEvent(
                summary=summary,
                start=start,
                end=end,
                is_in_service_day=is_in_service,
            )
        )
    return events


def _parse_date(s: str) -> date:
    return datetime.strptime(s[:8], "%Y%m%d").date()
