"""Air quality at the council's monitoring sites, from Scottish Air Quality."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from homeassistant.util import dt as dt_util

from .coordinator import SourceCoordinator

AIR_QUALITY_URL = "https://www.scottishairquality.scot/latest"
ATTRIBUTION = "© Crown copyright, Scottish Air Quality, licensed under the Open Government Licence"

SITES = {
    "EDB1": "Bishopbriggs",
    "EDB2": "Bearsden",
    "EDB3": "Kirkintilloch",
    "EDB4": "Milngavie",
}

# Readings are hourly, and are sometimes published a few hours late.
_VALID_FOR = timedelta(hours=6)

_PAGE_DATA = re.compile(
    r'<script type="application/json" data-drupal-selector="drupal-settings-json">(.*?)</script>',
    re.DOTALL,
)


@dataclass(frozen=True, slots=True)
class AirQualityReading:
    """The latest reading from one site."""

    index: int  # Daily Air Quality Index, from 1 to 10
    measured: datetime
    pollutants: list[str]

    @property
    def band(self) -> str:
        """Return the official name for this part of the index."""
        if self.index <= 3:
            return "Low"
        if self.index <= 6:
            return "Moderate"
        return "High" if self.index <= 9 else "Very high"

    def is_current(self) -> bool:
        """Return whether the reading is recent enough to show."""
        return dt_util.now() < self.measured + _VALID_FOR


class AirQualityCoordinator(SourceCoordinator[dict[str, AirQualityReading]]):
    """Fetches the latest reading from each site."""

    source = "air quality"
    interval = timedelta(hours=1)

    async def _fetch(self) -> dict[str, AirQualityReading]:
        async with self.session.get(AIR_QUALITY_URL) as resp:
            resp.raise_for_status()
            return parse_readings(await resp.text())


def parse_readings(page: str) -> dict[str, AirQualityReading]:
    """Return the reading for each council site that has one, by site ID."""
    match = _PAGE_DATA.search(page)
    if not match:
        raise ValueError("No data in the air quality page")
    features = json.loads(match[1])["aq_latest_measured_map"]["geojson"]["features"]
    sites = [f["properties"] for f in features if f["properties"]["site_id"] in SITES]
    if not sites:
        raise ValueError("No council sites in the air quality data")
    return {
        site["site_id"]: AirQualityReading(
            index=int(site["overall_index"]),
            measured=datetime.strptime(site["last_updated"], "%d/%m/%Y %H:%M").replace(tzinfo=UTC),
            pollutants=site["pollutant_id"].split(","),
        )
        for site in sites
        if site["overall_index"]  # 0 means there is no index for this hour
    }
