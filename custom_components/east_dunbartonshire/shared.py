"""Council-wide data and entities, which exist once however many addresses are set up."""

from __future__ import annotations

from collections.abc import Callable, Iterator

from homeassistant.core import HomeAssistant, callback
from homeassistant.util.hass_dict import HassKey

from .air_quality import AirQualityCoordinator
from .const import DOMAIN
from .garden_waste import GardenWasteCoordinator
from .gritting import GrittingCoordinator
from .road_closures import RoadClosuresCoordinator
from .school_holidays import SchoolHolidaysCoordinator


class Council:
    """The sources that are the same for every address.

    Home Assistant ties each entity to a config entry, so the first entry owns the
    council-wide ones. If it is unloaded, the next entry takes them over.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Create the sources, without fetching them."""
        self._hass = hass
        self.air_quality = AirQualityCoordinator(hass)
        self.garden_waste = GardenWasteCoordinator(hass)
        self.gritting = GrittingCoordinator(hass)
        self.road_closures = RoadClosuresCoordinator(hass)
        self.school_holidays = SchoolHolidaysCoordinator(hass)
        # Callbacks that add an entry's copy of the entities. The first entry is the
        # owner: the only one whose callbacks have been called.
        self._entries: dict[str, list[Callable[[], None]]] = {}

    @classmethod
    @callback
    def async_get(cls, hass: HomeAssistant) -> Council:
        """Return the instance shared by every entry."""
        if _COUNCIL not in hass.data:
            hass.data[_COUNCIL] = cls(hass)
        return hass.data[_COUNCIL]

    async def async_refresh(self) -> None:
        """Fetch any source that has not been fetched yet."""
        for source in self._sources():
            if source.data is None:
                await source.async_refresh()

    @callback
    def async_add_entities(self, entry_id: str, add: Callable[[], None]) -> None:
        """Call add now if this entry owns the entities, or later if it takes over."""
        self._entries.setdefault(entry_id, []).append(add)
        if self._owner == entry_id:
            add()

    async def async_release(self, entry_id: str) -> None:
        """Hand the entities to another entry after this one has unloaded."""
        was_owner = self._owner == entry_id
        self._entries.pop(entry_id, None)
        if self._owner is None:
            self._hass.data.pop(_COUNCIL, None)
            for source in self._sources():
                await source.async_shutdown()
        elif was_owner:
            for add in self._entries[self._owner]:
                add()

    @property
    def _owner(self) -> str | None:
        return next(iter(self._entries), None)

    def _sources(
        self,
    ) -> Iterator[
        SchoolHolidaysCoordinator
        | GrittingCoordinator
        | RoadClosuresCoordinator
        | AirQualityCoordinator
        | GardenWasteCoordinator
    ]:
        yield self.school_holidays
        yield self.gritting
        yield self.road_closures
        yield self.air_quality
        yield self.garden_waste


_COUNCIL: HassKey[Council] = HassKey(DOMAIN)
