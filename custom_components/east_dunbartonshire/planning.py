"""Planning applications from the council's weekly list."""

from __future__ import annotations

import contextlib
import html
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from math import hypot
from typing import TypedDict

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import CONF_RADIUS, DEFAULT_RADIUS_M, DOMAIN, RETRY_INTERVAL
from .coordinator import SourceCoordinator
from .grid import grid_to_latlon, latlon_to_grid

PLANNING_URL = (
    "https://www.eastdunbarton.gov.uk/services/a-z-of-services/"
    "planning-building-standards/weekly-planning-applications/"
)

# How long to show an application for after it is first listed.
_KEEP_FOR = timedelta(days=90)

_REFERENCE = re.compile(r"\b[A-Z]+/ED/\d{2}/\d{4}\b")
# The markup around the labels varies from week to week, but the labels do not.
_LABEL = re.compile(
    r"\b(Application Type|Proposal|Location|Community Council|Applicant|Agent"
    r"|Grid Reference|Validated On)\s*:",
    re.IGNORECASE,
)
_GRID_REFERENCE = re.compile(r"\b(\d{6})\D{1,3}(\d{6})\b")


class ListedApplication(TypedDict):
    """An application as it was listed. These are saved, so must stay compatible.

    The list also names the applicant and their agent, which must not be kept.
    """

    address: str
    description: str
    validated: str | None
    easting: int
    northing: int


class RememberedApplication(ListedApplication):
    """An application, and the date that it was first seen on the list."""

    listed: str


@dataclass(frozen=True, slots=True)
class PlanningApplication:
    """A planning application, and where it is."""

    reference: str
    address: str
    description: str
    validated: str | None
    distance_m: int
    latitude: float
    longitude: float


@dataclass(frozen=True, slots=True)
class PlanningData:
    """The applications near the home."""

    applications: list[PlanningApplication]
    search_radius_m: int
    # The references that this update added, whether or not they are nearby.
    new: set[str] = field(default_factory=set)
    # How many applications on the current list could not be read.
    unreadable: int = 0


def planning_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, RememberedApplication]]:
    """Return the storage for the applications seen so far."""
    return Store(hass, 1, f"{DOMAIN}.{entry_id}.planning")


class PlanningCoordinator(SourceCoordinator[PlanningData]):
    """Collects the applications near the Home Assistant home location.

    Each list only has a week of applications, so earlier ones are remembered.
    """

    source = "planning applications"
    interval = timedelta(hours=12)
    retry_interval = RETRY_INTERVAL

    async def _fetch(self) -> PlanningData:
        assert self.config_entry is not None
        async with self.session.get(PLANNING_URL) as resp:
            resp.raise_for_status()
            current, unreadable = parse_list(await resp.text())

        store = planning_store(self.hass, self.config_entry.entry_id)
        stored = await store.async_load()
        remembered = stored or {}
        today = dt_util.now().date()
        applications: dict[str, RememberedApplication] = {
            reference: application
            for reference, application in remembered.items()
            if reference in current or date.fromisoformat(application["listed"]) + _KEEP_FOR > today
        }
        for reference, listed in current.items():
            seen = remembered.get(reference)
            first_seen = seen["listed"] if seen else today.isoformat()
            applications[reference] = {**listed, "listed": first_seen}
        if applications != stored:
            await store.async_save(applications)

        radius = int(self.config_entry.options.get(CONF_RADIUS, DEFAULT_RADIUS_M))
        return PlanningData(
            applications=self._nearby(applications, radius),
            search_radius_m=radius,
            # The first time, every application is new, so none of them is news.
            new=set() if stored is None else applications.keys() - stored.keys(),
            unreadable=unreadable,
        )

    def _nearby(
        self, applications: dict[str, RememberedApplication], radius: int
    ) -> list[PlanningApplication]:
        """Return the applications within the radius, most recent first."""
        home = self.hass.config
        easting, northing = latlon_to_grid(home.latitude, home.longitude)
        nearby = []
        for reference, application in sorted(
            applications.items(),
            key=lambda item: (item[1]["validated"] or item[1]["listed"], item[0]),
            reverse=True,
        ):
            distance = hypot(application["easting"] - easting, application["northing"] - northing)
            if distance > radius:
                continue
            latitude, longitude = grid_to_latlon(application["easting"], application["northing"])
            nearby.append(
                PlanningApplication(
                    reference=reference,
                    address=application["address"],
                    description=application["description"],
                    validated=application["validated"],
                    distance_m=round(distance),
                    latitude=latitude,
                    longitude=longitude,
                )
            )
        return nearby


def parse_list(page: str) -> tuple[dict[str, ListedApplication], int]:
    """Return the applications by reference, and how many could not be read."""
    applications: dict[str, ListedApplication] = {}
    unreadable = 0
    sections = re.split(r"\bApplication No\b", _text(page))[1:]
    for section in sections:
        details = _details(section)
        reference = _REFERENCE.match(section.lstrip(" .:"))
        location = _GRID_REFERENCE.search(details.get("grid reference", ""))
        if not reference or not location:
            unreadable += 1
            continue
        validated = _parse_date(details.get("validated on", ""))
        applications[reference[0]] = {
            "address": details.get("location", ""),
            "description": details.get("proposal", ""),
            "validated": validated.isoformat() if validated else None,
            "easting": int(location[1]),
            "northing": int(location[2]),
        }
    # Each ward without any says so. A page with neither is not the list.
    if not applications and (sections or "No applications" not in _text(page)):
        raise ValueError("No planning applications could be read from the page")
    return applications, unreadable


def _details(section: str) -> dict[str, str]:
    """Return the text after each label, such as "Location: 1 High Street"."""
    _, *parts = _LABEL.split(section)
    return {
        label.lower(): value.strip(" :,")
        for label, value in zip(parts[::2], parts[1::2], strict=True)
    }


def _text(markup: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def _parse_date(text: str) -> date | None:
    # The council writes both "21 December 2026" and "21.12.2026". The last label on
    # the page is followed by whatever comes next, so only look at the start.
    if match := re.match(r"\d{1,2}( [A-Za-z]+ |\.\d{1,2}\.)\d{4}", text):
        for date_format in ("%d %B %Y", "%d.%m.%Y"):
            with contextlib.suppress(ValueError):
                return datetime.strptime(match[0], date_format).date()
    return None
