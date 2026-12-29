"""Diagnostics for the East Dunbartonshire integration.

These get attached to public bug reports. Only add values that say nothing
about where the user lives: no address, property reference, coordinates, bin
dates, or planning application details.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import EastDunbartonshireConfigEntry
from .coordinator import SourceCoordinator


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: EastDunbartonshireConfigEntry
) -> dict[str, Any]:
    """Return the state of each source."""
    bins = entry.runtime_data.bins
    planning = entry.runtime_data.planning
    council = entry.runtime_data.council
    school = council.school_holidays
    roads = council.road_closures
    return {
        "bins": _status(bins) | {"types": sorted(c.bin_class for c in bins.data or [])},
        "school_holidays": _status(school)
        | {
            "years": school.data.available_years if school.data else [],
            "events": len(school.data.events) if school.data else 0,
        },
        "gritting": _status(council.gritting) | {"has_report": council.gritting.data is not None},
        "garden_waste": _status(council.garden_waste)
        | {
            "season": council.garden_waste.data.season if council.garden_waste.data else None,
            "on_sale": council.garden_waste.data.on_sale if council.garden_waste.data else None,
        },
        "air_quality": _status(council.air_quality)
        | {"sites": sorted(council.air_quality.data or {})},
        "road_closures": _status(roads)
        | {
            "closures": len(roads.data.closures) if roads.data else 0,
            "unreadable": roads.data.unreadable if roads.data else 0,
        },
        "planning": _status(planning)
        | {"applications": len(planning.data.applications) if planning.data else 0},
    }


def _status(coordinator: SourceCoordinator[Any]) -> dict[str, Any]:
    # The coordinators word their own failures, without personal details.
    err = coordinator.last_exception
    return {
        "last_update_success": coordinator.last_update_success,
        "last_error": str(err) if err else None,
        "update_interval": str(coordinator.update_interval),
    }
