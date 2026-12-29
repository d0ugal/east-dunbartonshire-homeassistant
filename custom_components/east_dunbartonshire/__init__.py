"""The East Dunbartonshire integration."""

from __future__ import annotations

from datetime import datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change

from .air_quality import AirQualityCoordinator
from .const import DOMAIN
from .coordinator import EastDunbartonshireCoordinator
from .gritting import GrittingCoordinator
from .planning import PlanningCoordinator
from .road_closures import RoadClosuresCoordinator
from .school_holidays import SchoolHolidaysCoordinator
from .shared import release_shared_entities

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.CALENDAR,
    Platform.GEO_LOCATION,
    Platform.SENSOR,
]

# Coordinators for council-wide data, used by every entry.
_SHARED = {"air_quality", "gritting", "road_closures", "school_holidays"}


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    domain_data = hass.data.setdefault(DOMAIN, {})

    # Bins coordinator — per config entry (per address)
    bins_coordinator = EastDunbartonshireCoordinator(hass, entry)
    await bins_coordinator.async_config_entry_first_refresh()
    domain_data[entry.entry_id] = bins_coordinator

    # School holidays coordinator — shared across all entries, set up once.
    # Optional data: use async_refresh so a failing source leaves its sensors
    # unavailable (and retried on the update interval) instead of failing the
    # whole entry and taking the bin sensors down with it.
    if "school_holidays" not in domain_data:
        school_coordinator = SchoolHolidaysCoordinator(hass)
        await school_coordinator.async_refresh()
        domain_data["school_holidays"] = school_coordinator

    # Shared across all entries, and fetched in the background below.
    if "gritting" not in domain_data:
        domain_data["gritting"] = GrittingCoordinator(hass)
        domain_data["air_quality"] = AirQualityCoordinator(hass)
        domain_data["road_closures"] = RoadClosuresCoordinator(hass)

    # Planning coordinator — proximity is relative to the HA home location.
    planning_coordinator = PlanningCoordinator(hass, hass.config.latitude, hass.config.longitude)
    domain_data[f"{entry.entry_id}_planning"] = planning_coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Optional data, and the council planning server is often down: fetch it in
    # the background so a timeout does not hold up the other sensors. The planning
    # entities are already listening, so they fill in when it completes.
    entry.async_create_background_task(
        hass, planning_coordinator.async_refresh(), "east_dunbartonshire planning refresh"
    )
    for source in ("gritting", "air_quality", "road_closures"):
        entry.async_create_background_task(
            hass, domain_data[source].async_refresh(), f"east_dunbartonshire {source} refresh"
        )

    # Several states depend on today's date, but the coordinators only refresh
    # daily, at whatever time Home Assistant started. Recalculate at local
    # midnight from the data already held; this does not contact the council.
    @callback
    def _date_changed(_now: datetime) -> None:
        bins_coordinator.async_update_listeners()
        domain_data["school_holidays"].async_update_listeners()

    entry.async_on_unload(async_track_time_change(hass, _date_changed, hour=0, minute=0, second=0))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        release_shared_entities(hass, entry)
        domain_data = hass.data[DOMAIN]
        domain_data.pop(entry.entry_id)
        domain_data.pop(f"{entry.entry_id}_planning", None)
        domain_data.pop(f"{entry.entry_id}_planning_geo", None)
        # Remove shared coordinators only when the last entry is removed
        if not domain_data.keys() - _SHARED:
            domain_data.clear()
    return unload_ok
