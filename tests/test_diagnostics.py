"""Unit tests for diagnostics, which end up in public bug reports."""

import asyncio
import json
from datetime import date, timedelta
from types import SimpleNamespace

from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.east_dunbartonshire.const import DOMAIN
from custom_components.east_dunbartonshire.coordinator import BinCollection
from custom_components.east_dunbartonshire.diagnostics import async_get_config_entry_diagnostics
from custom_components.east_dunbartonshire.planning import PlanningApplication, PlanningData
from custom_components.east_dunbartonshire.school_holidays import SchoolHolidaysData


def _coordinator(data, error=None):
    return SimpleNamespace(
        data=data,
        last_exception=error,
        last_update_success=error is None,
        update_interval=timedelta(hours=1),
    )


def _diagnostics(bins, school, planning):
    entry = SimpleNamespace(
        entry_id="entry1",
        title="1 Private Road",
        data={"uprn": "PRIVATE-UPRN", "address": "1 Private Road"},
    )
    data = {
        "entry1": bins,
        "school_holidays": school,
        "gritting": _coordinator(None),
        "air_quality": _coordinator(None),
        "road_closures": _coordinator(None),
        "entry1_planning": planning,
    }
    hass = SimpleNamespace(data={DOMAIN: data})
    return asyncio.run(async_get_config_entry_diagnostics(hass, entry))


def test_reports_each_source_without_personal_details():
    application = PlanningApplication(
        "PRIVATE-REF", "2 Private Road", "Private", None, "PRIVATE-URL", 10, 55.95, -3.17
    )
    result = _diagnostics(
        _coordinator([BinCollection("food-caddy", "Food caddy", date(2025, 4, 22))]),
        _coordinator(SchoolHolidaysData([], ["24-25"]), UpdateFailed("HTTP 500")),
        _coordinator(PlanningData([application]), ValueError("PRIVATE-URL")),
    )

    assert result["bins"]["types"] == ["food-caddy"]
    assert result["school_holidays"]["years"] == ["24-25"]
    assert result["school_holidays"]["last_error"] == "HTTP 500"
    assert result["planning"]["applications"] == 1
    assert result["planning"]["last_error"] == "ValueError"
    dumped = json.dumps(result).lower()
    for private in ("private", "55.95", "3.17", "2025-04-22"):
        assert private not in dumped


def test_works_before_any_data_arrives():
    result = _diagnostics(*(_coordinator(None, UpdateFailed("down")) for _ in range(3)))

    assert result["bins"]["types"] == []
    assert result["planning"]["applications"] == 0
