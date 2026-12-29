"""Bin collection dates from the council website."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import NotRequired, TypedDict

from aiohttp import ClientSession

from .const import CONF_UPRN, RETRY_INTERVAL, UPDATE_INTERVAL
from .coordinator import SourceCoordinator

_LOGGER = logging.getLogger(__name__)

BINS_URL = (
    "https://www.eastdunbarton.gov.uk/services/a-z-of-services/"
    "bins-waste-and-recycling/bins-and-recycling/collections/"
)
PROPERTY_SEARCH_URL = "https://www.eastdunbarton.gov.uk/umbraco/api/bincollection/GetUPRNs"


class Property(TypedDict):
    """An address search result."""

    uprn: str
    addressLine1: NotRequired[str]
    town: NotRequired[str]
    postcode: NotRequired[str]


@dataclass(frozen=True, slots=True)
class BinCollection:
    """The next collection of one type of bin."""

    bin_class: str
    name: str
    next_date: date


class NoBinDatesError(Exception):
    """The page did not have the dates it had before."""


class BinsCoordinator(SourceCoordinator[list[BinCollection]]):
    """Fetches the collections for one property."""

    source = "bin collections"
    interval = UPDATE_INTERVAL
    retry_interval = RETRY_INTERVAL

    async def _fetch(self) -> list[BinCollection]:
        assert self.config_entry is not None
        collections = await fetch_collections(self.session, self.config_entry.data[CONF_UPRN])
        if not collections and self.data:
            raise NoBinDatesError  # probably a maintenance page
        return collections

    async def _async_update_data(self) -> list[BinCollection]:
        first_empty = self.data != []
        collections = await super()._async_update_data()
        if not collections and first_empty:
            # Some properties may have no collections of their own, so once a second
            # fetch agrees with the first, go back to checking daily.
            self.update_interval = RETRY_INTERVAL
        return collections


async def fetch_collections(session: ClientSession, uprn: str) -> list[BinCollection]:
    """Fetch the next collections for a property."""
    async with session.get(BINS_URL, params={"uprn": uprn}) as resp:
        resp.raise_for_status()
        return parse_collections(await resp.text())


def parse_collections(page: str) -> list[BinCollection]:
    """Return the collections on the page, leaving out any without a readable date."""
    rows: list[tuple[str, str, str]] = re.findall(
        r'<td class="([^"]+)">([^<]+)</td>\s*<td>.*?<span>([^<]+)</span>', page, re.DOTALL
    )
    collections = []
    for css_class, name, date_str in rows:
        try:
            next_date = datetime.strptime(date_str.strip(), "%A, %d %B %Y").date()
        except ValueError:
            _LOGGER.warning("Could not parse bin collection date: %s", date_str)
            continue
        collections.append(BinCollection(css_class.strip(), name.strip(), next_date))
    return collections


async def search_properties(session: ClientSession, address: str) -> list[Property]:
    """Search for properties by part of their address."""
    async with session.get(PROPERTY_SEARCH_URL, params={"address": address}) as resp:
        resp.raise_for_status()
        results: list[Property] = await resp.json()
        return results


def format_address(item: Property) -> str:
    """Return a search result on one line."""
    parts = (item.get("addressLine1"), item.get("town"), item.get("postcode"))
    return ", ".join(part for part in parts if part)
