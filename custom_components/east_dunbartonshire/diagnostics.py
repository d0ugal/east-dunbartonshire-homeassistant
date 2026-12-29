"""Diagnostics for the East Dunbartonshire integration.

These get attached to public bug reports. Only add values that say nothing
about where the user lives: no address, property reference, coordinates, bin
dates, or planning application details.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN
from .errors import describe_error


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    data = hass.data[DOMAIN]
    bins = data[entry.entry_id]
    school = data["school_holidays"]
    gritting = data["gritting"]
    roads = data["road_closures"]
    planning = data[f"{entry.entry_id}_planning"]
    return {
        "bins": _status(bins) | {"types": sorted(c.bin_class for c in bins.data or [])},
        "school_holidays": _status(school)
        | {
            "years": school.data.available_years if school.data else [],
            "events": len(school.data.events) if school.data else 0,
        },
        "gritting": _status(gritting) | {"has_report": gritting.data is not None},
        "air_quality": _status(data["air_quality"])
        | {"sites": sorted(data["air_quality"].data or {})},
        "road_closures": _status(roads)
        | {
            "closures": len(roads.data.closures) if roads.data else 0,
            "unreadable": roads.data.unreadable if roads.data else 0,
        },
        "planning": _status(planning)
        | {"applications": len(planning.data.applications) if planning.data else 0},
    }


def _status(coordinator: DataUpdateCoordinator) -> dict[str, Any]:
    err = coordinator.last_exception
    if err is not None:
        # The integration words its own failures without personal details.
        err = str(err) if isinstance(err, UpdateFailed) else describe_error(err)
    return {
        "last_update_success": coordinator.last_update_success,
        "last_error": err,
        "update_interval": str(coordinator.update_interval),
    }
