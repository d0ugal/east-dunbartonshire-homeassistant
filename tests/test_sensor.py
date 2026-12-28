"""Unit tests for the bin sensors."""

from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import patch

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
