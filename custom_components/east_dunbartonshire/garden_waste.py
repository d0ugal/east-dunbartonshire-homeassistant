"""When garden waste permits go on sale, from the council website.

The council only says so in a sentence, which it words differently each time,
such as "will become available for 2027 garden waste collection season early
next year" and "application form is now open for the 2026 season". Old ones are
left up on some pages, so the year matters as much as the wording.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from .const import RETRY_INTERVAL, UPDATE_INTERVAL
from .coordinator import SourceCoordinator
from .webpage import page_text

_BINS = "https://www.eastdunbarton.gov.uk/services/a-z-of-services/bins-waste-and-recycling"
GARDEN_WASTE_URL = f"{_BINS}/garden-waste-collection/"
BINS_AND_RECYCLING_URL = f"{_BINS}/bins-and-recycling/"

_YEAR = re.compile(r"\b20\d\d\b")
_NOT_ON_SALE = re.compile(r"\b(?:will|not|soon|closed|ended)\b", re.IGNORECASE)
_ON_SALE = re.compile(r"\b(?:now|open|available|apply|buy|purchase)\b", re.IGNORECASE)


@dataclass(frozen=True, slots=True, order=True)
class PermitSale:
    """Whether the permits for a season are on sale. Later seasons sort last."""

    season: int
    on_sale: bool

    def is_open(self, today: date) -> bool:
        """Return whether a permit can be bought and used. Seasons end in November."""
        return self.on_sale and today < date(self.season, 12, 1)


class GardenWasteCoordinator(SourceCoordinator[PermitSale]):
    """Fetches what the council says about permits."""

    source = "garden waste permits"
    interval = UPDATE_INTERVAL
    retry_interval = RETRY_INTERVAL

    async def _fetch(self) -> PermitSale:
        # The council has announced the sale on either page, but not always on both.
        found = []
        for url in (GARDEN_WASTE_URL, BINS_AND_RECYCLING_URL):
            async with self.session.get(url) as resp:
                resp.raise_for_status()
                found += parse_permit_sales(await resp.text())
        if not found:
            raise ValueError("No mention of garden waste permits")
        return max(found)


def parse_permit_sales(page: str) -> list[PermitSale]:
    """Return what each sentence says about the permits for a season."""
    sales = []
    for sentence in re.split(r"(?<=[.!?])\s+|\n", page_text(page)):
        years = _YEAR.findall(sentence)
        if "permit" not in sentence.lower() or not years:
            continue
        if _NOT_ON_SALE.search(sentence):
            sales.append(PermitSale(int(years[-1]), False))
        elif _ON_SALE.search(sentence):
            sales.append(PermitSale(int(years[-1]), True))
    return sales
