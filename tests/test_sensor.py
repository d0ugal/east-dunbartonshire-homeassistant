"""Unit tests for the bin sensors."""

from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from custom_components.east_dunbartonshire.calendar import BinCollectionsCalendar
from custom_components.east_dunbartonshire.coordinator import BinCollection
from custom_components.east_dunbartonshire.sensor import BinSensor


def test_days_until_follows_the_local_date():
    coordinator = SimpleNamespace(
        data=[BinCollection("food-caddy", "Food caddy", date(2025, 4, 22))]
    )
    sensor = BinSensor(
        coordinator, SimpleNamespace(entry_id="entry1", title="Home"), "food-caddy", "Food caddy"
    )

    with patch("custom_components.east_dunbartonshire.sensor.dt_util.now") as now:
        now.return_value = datetime(2025, 4, 21, 23, 59)
        assert sensor.extra_state_attributes == {"days_until": 1}
        now.return_value = datetime(2025, 4, 22, 0, 0)
        assert sensor.extra_state_attributes == {"days_until": 0}


@pytest.mark.parametrize(
    ("last_update_success", "today", "available"),
    [
        (False, 22, True),  # the known date still applies
        (False, 23, False),  # it has passed, and there is nothing newer
        (True, 23, True),
    ],
)
def test_known_dates_survive_a_failed_fetch(last_update_success, today, available):
    coordinator = SimpleNamespace(
        data=[BinCollection("food-caddy", "Food caddy", date(2025, 4, 22))],
        last_update_success=last_update_success,
    )
    entry = SimpleNamespace(entry_id="entry1", title="Home")
    entities = [
        BinSensor(coordinator, entry, "food-caddy", "Food caddy"),
        BinCollectionsCalendar(coordinator, entry),
    ]

    with patch("custom_components.east_dunbartonshire.sensor.dt_util.now") as now:
        now.return_value = datetime(2025, 4, today)
        assert [entity.available for entity in entities] == [available, available]
