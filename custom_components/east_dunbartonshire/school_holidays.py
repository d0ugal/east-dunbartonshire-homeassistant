"""School holidays data for East Dunbartonshire."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta

from aiohttp import ClientSession

from .const import RETRY_INTERVAL, UPDATE_INTERVAL
from .coordinator import SourceCoordinator

SCHOOL_HOLIDAYS_PAGE_URL = (
    "https://www.eastdunbarton.gov.uk/services/a-z-of-services/"
    "primary-secondary-and-early-years-education/school-holidays/"
)

_IN_SERVICE_KEYWORDS = ("in-service", "teachers return")
_PUPILS_RETURN = "pupils return"
_LAST_DAY = "last day"


@dataclass(slots=True)
class SchoolHolidayEvent:
    """A holiday or in-service day."""

    summary: str
    start: date
    end: date  # exclusive end per iCal convention
    is_in_service_day: bool
    pupils_return: date | None = None

    def includes(self, day: date) -> bool:
        """Return whether the day is in this entry."""
        return self.start <= day < self.end


@dataclass(frozen=True, slots=True)
class SchoolHolidaysData:
    """The published calendars, with events sorted by start."""

    events: list[SchoolHolidayEvent]
    available_years: list[str]  # e.g. ["25-26", "26-27"]

    @property
    def holidays(self) -> list[SchoolHolidayEvent]:
        """The events when everyone is off."""
        return [e for e in self.events if not e.is_in_service_day]

    @property
    def in_service_days(self) -> list[SchoolHolidayEvent]:
        """The events when only staff are in."""
        return [e for e in self.events if e.is_in_service_day]

    def covers(self, day: date) -> bool:
        """Whether the published calendars say anything about this day."""
        return bool(self.events) and self.events[0].start <= day < max(e.end for e in self.events)

    def is_school_day(self, day: date) -> bool | None:
        """Whether pupils are in school, or None if the calendar is not published."""
        if not self.covers(day):
            return None
        return day.weekday() < 5 and not any(e.includes(day) for e in self.events)

    def next_break(self, day: date) -> SchoolHolidayEvent | None:
        """The first break starting after this day."""
        return next((e for e in self.holidays if e.start > day), None)


class SchoolHolidaysCoordinator(SourceCoordinator[SchoolHolidaysData]):
    """Fetches the school calendars."""

    source = "school holidays"
    interval = UPDATE_INTERVAL
    retry_interval = RETRY_INTERVAL

    async def _fetch(self) -> SchoolHolidaysData:
        return await fetch_school_holidays(self.session)


async def fetch_school_holidays(session: ClientSession) -> SchoolHolidaysData:
    """Fetch every calendar the council has published."""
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
