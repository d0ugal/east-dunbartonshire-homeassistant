"""Base coordinator for the council's data sources."""

from __future__ import annotations

import logging
from abc import abstractmethod
from datetime import timedelta
from typing import TYPE_CHECKING, ClassVar

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN
from .errors import describe_error

if TYPE_CHECKING:
    from . import EastDunbartonshireConfigEntry

_LOGGER = logging.getLogger(__name__)


class SourceCoordinator[DataT](DataUpdateCoordinator[DataT]):
    """Fetches one source, without letting personal details into the log."""

    source: ClassVar[str]
    interval: ClassVar[timedelta]
    # Used instead after a failure, for sources that are fetched less often.
    retry_interval: ClassVar[timedelta | None] = None

    def __init__(
        self, hass: HomeAssistant, entry: EastDunbartonshireConfigEntry | None = None
    ) -> None:
        """Set up the source, for one property or, without an entry, the whole council."""
        super().__init__(
            hass,
            _LOGGER,
            # Explicitly None if shared. Home Assistant would otherwise link it to the
            # entry being set up, and stop updating it when that entry is unloaded.
            config_entry=entry,
            name=f"{DOMAIN} {self.source}",
            update_interval=self.interval,
        )
        self.session = async_get_clientsession(hass)

    @abstractmethod
    async def _fetch(self) -> DataT:
        """Fetch and parse the source. Any exception counts as a failed update."""

    async def _async_update_data(self) -> DataT:
        try:
            data = await self._fetch()
        except Exception as err:
            if self.retry_interval:
                self.update_interval = self.retry_interval
            # Drop the original error, as its message can contain the request URL.
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"source": self.source, "error": describe_error(err)},
            ) from None
        self.update_interval = self.interval
        return data
