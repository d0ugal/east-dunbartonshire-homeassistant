"""Air quality at the council's monitoring sites, from Scottish Air Quality."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .errors import describe_error

_LOGGER = logging.getLogger(__name__)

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


@dataclass
class AirQualityReading:
    index: int  # Daily Air Quality Index, from 1 to 10
    measured: datetime
    pollutants: list[str]

    @property
    def band(self) -> str:
        if self.index <= 3:
            return "Low"
        if self.index <= 6:
            return "Moderate"
        return "High" if self.index <= 9 else "Very high"

    def is_current(self) -> bool:
        return dt_util.now() < self.measured + _VALID_FOR


class AirQualityCoordinator(DataUpdateCoordinator[dict[str, AirQualityReading]]):
    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name="east_dunbartonshire_air_quality",
            update_interval=timedelta(hours=1),
        )
        self.session = async_get_clientsession(hass)

    async def _async_update_data(self) -> dict[str, AirQualityReading]:
        try:
            async with self.session.get(AIR_QUALITY_URL) as resp:
                resp.raise_for_status()
                return parse_readings(await resp.text())
        except Exception as err:
            raise UpdateFailed(f"Error fetching air quality: {describe_error(err)}") from None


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
