"""The East Dunbartonshire integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change

from .bins import BinsCoordinator
from .planning import PlanningCoordinator, planning_store
from .shared import Council

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.CALENDAR,
    Platform.EVENT,
    Platform.GEO_LOCATION,
    Platform.SENSOR,
]


@dataclass(frozen=True, slots=True)
class EastDunbartonshireData:
    """Everything the platforms need for one address."""

    bins: BinsCoordinator
    planning: PlanningCoordinator
    council: Council


type EastDunbartonshireConfigEntry = ConfigEntry[EastDunbartonshireData]


async def async_setup_entry(hass: HomeAssistant, entry: EastDunbartonshireConfigEntry) -> bool:
    """Set up one address."""
    bins = BinsCoordinator(hass, entry)
    await bins.async_config_entry_first_refresh()
    planning = PlanningCoordinator(hass, entry)
    council = Council.async_get(hass)
    entry.runtime_data = EastDunbartonshireData(bins, planning, council)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Everything but the bins is optional, and the planning server is often down, so
    # fetch it in the background. The entities are already listening, and fill in
    # as each source completes.
    for coordinator in (council, planning):
        entry.async_create_background_task(
            hass, coordinator.async_refresh(), f"{entry.domain} {type(coordinator).__name__}"
        )

    # Several states depend on today's date, but the coordinators only refresh
    # daily, at whatever time Home Assistant started. Recalculate at local
    # midnight from the data already held; this does not contact the council.
    @callback
    def _date_changed(_now: datetime) -> None:
        bins.async_update_listeners()
        council.school_holidays.async_update_listeners()

    entry.async_on_unload(async_track_time_change(hass, _date_changed, hour=0, minute=0, second=0))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: EastDunbartonshireConfigEntry) -> bool:
    """Unload one address."""
    if unloaded := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.council.async_release(entry.entry_id)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: EastDunbartonshireConfigEntry) -> None:
    """Forget the planning applications seen for one address."""
    await planning_store(hass, entry.entry_id).async_remove()
