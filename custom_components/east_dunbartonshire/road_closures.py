"""Emergency and scheduled road closures from the council website."""

from __future__ import annotations

import html
import logging
import re
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .errors import describe_error

_LOGGER = logging.getLogger(__name__)

ROAD_CLOSURES_URL = (
    "https://www.eastdunbarton.gov.uk/services/a-z-of-services/"
    "roads-pavements-transport/road-closures-and-road-works/"
)

_SECTIONS = ("emergency road works", "scheduled road closures")
_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")

_TIME = r"(\d{1,2}(?:[.:]\d{2})?\s*[ap]m)"
_DATE = rf"(?:({'|'.join(_WEEKDAYS)}),?\s+)?(\d{{1,2}})\s+([a-z]+)(?:\s+(\d{{4}}))?"
# "6am on Monday 4 January 2027 until 6pm on Friday 8 January 2027"
_CONTINUOUS = re.compile(
    rf"{_TIME}\s+(?:on\s+)?{_DATE}\s+until\s+{_TIME}\s+(?:on\s+)?{_DATE}", re.I
)
# "9.30am until 3.30pm on Wednesday 6 January 2027"
_ONE_DAY = re.compile(rf"{_TIME}\s+until\s+{_TIME}\s+on\s+{_DATE}", re.I)
# "10pm until 6am each night/morning from Monday 18 January 2027 until 6am on Saturday 23 January"
_NIGHTLY = re.compile(
    rf"{_TIME}\s+until\s+{_TIME}\s+each\s+night\S*\s+from\s+{_DATE}\s+until\s+{_TIME}\s+on\s+{_DATE}",
    re.I,
)


@dataclass
class RoadClosure:
    title: str
    start: datetime
    end: datetime
    location: str
    description: str


@dataclass
class RoadClosures:
    closures: list[RoadClosure] = field(default_factory=list)
    # How many listed closures had dates that could not be read.
    unreadable: int = 0


class RoadClosuresCoordinator(DataUpdateCoordinator[RoadClosures]):
    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name="east_dunbartonshire_road_closures",
            update_interval=timedelta(hours=3),
        )
        self.session = async_get_clientsession(hass)

    async def _async_update_data(self) -> RoadClosures:
        try:
            async with self.session.get(ROAD_CLOSURES_URL) as resp:
                resp.raise_for_status()
                return parse_closures(await resp.text(), dt_util.now().date())
        except Exception as err:
            raise UpdateFailed(f"Error fetching road closures: {describe_error(err)}") from None


def parse_closures(page: str, today: date) -> RoadClosures:
    result = RoadClosures()
    sections = [
        section
        for section in re.split(r"<h2", page)[1:]
        if _text(section.partition("</h2>")[0].partition(">")[2]).lower() in _SECTIONS
    ]
    if not sections:
        raise ValueError("No closures sections on the page")
    for section in sections:
        for item in re.split(r"<h3", section)[1:]:
            heading, _, body = item.partition("</h3>")
            title = _text(heading.partition(">")[2])
            details = _details(body)
            try:
                periods = _periods(details.get("duration", ""), today)
            except ValueError:  # an impossible date, such as 31 June
                periods = []
            if not periods:
                result.unreadable += 1
            result.closures.extend(
                RoadClosure(
                    title=title,
                    start=start,
                    end=end,
                    location=details.get("road affected", ""),
                    description=details.get("reason", ""),
                )
                for start, end in periods
            )
    result.closures.sort(key=lambda c: c.start)
    return result


def _text(markup: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def _details(body: str) -> dict[str, str]:
    """Return the labelled details, such as "<strong>Duration:</strong> from 6am"."""
    details = {}
    for label, value in re.findall(
        r"<strong>([^<]*?):?\s*</strong>(.*?)(?=<strong>|</ul>|$)", body, re.DOTALL
    ):
        # The council words this as "Reason for closure", "Reason for road closure" and so on.
        key = "reason" if label.lower().startswith("reason") else _text(label).lower()
        details.setdefault(key, _text(value).removeprefix(":").strip())
    return details


def _periods(duration: str, today: date) -> list[tuple[datetime, datetime]]:
    if match := _NIGHTLY.search(duration):
        opens, closes, *first, _, w, d, m, y = match.groups()
        start, end = _date_range(first, [w, d, m, y], today)
        return _valid(
            (_at(start + timedelta(days=n), opens), _at(start + timedelta(days=n + 1), closes))
            for n in range((end - start).days)
        )
    if match := _ONE_DAY.search(duration):
        opens, closes, *day = match.groups()
        when = _resolve(day, today)
        return _valid([(_at(when, opens), _at(when, closes))])
    periods = []
    for match in _CONTINUOUS.finditer(duration):
        opens, *first, closes, w, d, m, y = match.groups()
        start, end = _date_range(first, [w, d, m, y], today)
        periods.append((_at(start, opens), _at(end, closes)))
    return _valid(periods)


def _valid(periods) -> list[tuple[datetime, datetime]]:
    return [(start, end) for start, end in periods if start < end]


def _date_range(first: list, last: list, today: date) -> tuple[date, date]:
    end = _resolve(last, today)
    return _resolve(first, end), end


def _resolve(parts: list, near: date) -> date:
    """Return the date, using the weekday to fill in or correct the year.

    The council sometimes leaves the year out, or gets it wrong around New Year.
    """
    weekday, day, month, year = parts
    number = datetime.strptime(month[:3], "%b").month
    stated = int(year) if year else None
    around = stated or near.year
    options = [
        date(y, number, int(day))
        for y in (around - 1, around, around + 1)
        if not (number == 2 and int(day) == 29 and y % 4)
    ]
    matching = [o for o in options if weekday and o.weekday() == _WEEKDAYS.index(weekday.lower())]
    if stated and (not matching or any(o.year == stated for o in matching)):
        return date(stated, number, int(day))
    return min(matching or options, key=lambda o: abs(o - near))


def _at(day: date, clock: str) -> datetime:
    clock = clock.lower().replace(" ", "").replace(".", ":")
    parsed: time = datetime.strptime(clock, "%I:%M%p" if ":" in clock else "%I%p").time()
    return datetime.combine(day, parsed, dt_util.get_default_time_zone())
