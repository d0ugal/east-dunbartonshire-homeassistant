"""Daily winter gritting report from the council website."""

from __future__ import annotations

import html
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .errors import describe_error

_LOGGER = logging.getLogger(__name__)

GRITTING_URL = (
    "https://www.eastdunbarton.gov.uk/services/a-z-of-services/roads-pavements-transport/gritting/"
)

# The report is replaced by 3pm each day, so allow for a late one the next day.
_VALID_FOR = timedelta(hours=30)

_REPORT = re.compile(
    r"Report Date:\s*(?:[a-z]+\s+)?(?P<day>\d{1,2})(?:st|nd|rd|th)?\s+(?P<month>[a-z]+)\s+(?P<year>\d{4})"
    r"\s*Report Time:\s*(?P<time>\d{1,2}[:.]\d{2})"
    r".*?General Synopsis:?\s*(?P<forecast>.*?)"
    r"\s*\n\s*Gritting Action:?\s*(?P<action>[^\n]+)",
    re.IGNORECASE | re.DOTALL,
)


@dataclass
class GrittingReport:
    reported: datetime
    forecast: str
    action: str

    def is_current(self) -> bool:
        return dt_util.now() < self.reported + _VALID_FOR


class GrittingCoordinator(DataUpdateCoordinator[GrittingReport | None]):
    """Fetches the report. The data is None outside the winter season."""

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name="east_dunbartonshire_gritting",
            update_interval=timedelta(hours=1),
        )
        self.session = async_get_clientsession(hass)

    async def _async_update_data(self) -> GrittingReport | None:
        try:
            async with self.session.get(GRITTING_URL) as resp:
                resp.raise_for_status()
                return parse_report(await resp.text())
        except Exception as err:
            raise UpdateFailed(f"Error fetching gritting report: {describe_error(err)}") from None


def parse_report(page: str) -> GrittingReport | None:
    """Return the report, or None if the page does not have one."""
    # Each paragraph becomes a line, whatever tags are nested in it.
    text = re.sub(r"</(?:p|h\d|div|li)>|<br[^>]*>", "\n", page, flags=re.IGNORECASE)
    text = html.unescape(re.sub(r"<[^>]+>", "", text)).replace("\xa0", " ")
    match = _REPORT.search(text)
    if not match:
        return None
    when = "{day} {month} {year} ".format(**match.groupdict()) + match["time"].replace(".", ":")
    reported = datetime.strptime(when, "%d %B %Y %H:%M")
    return GrittingReport(
        reported=reported.replace(tzinfo=dt_util.get_default_time_zone()),
        forecast=" ".join(match["forecast"].split()),
        action=" ".join(match["action"].split()),
    )
