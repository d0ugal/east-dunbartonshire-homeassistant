"""Unit tests for the bin collection today sensor."""

from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from custom_components.east_dunbartonshire.binary_sensor import BinCollectionTodaySensor
from custom_components.east_dunbartonshire.coordinator import BinCollection

COLLECTIONS = [
    BinCollection("food-caddy", "Food caddy", date(2025, 4, 22)),
    BinCollection("rubbish-bin", "Grey bin", date(2025, 4, 22)),
    BinCollection("garden-bin", "Green bin", date(2025, 4, 24)),
]


def _sensor(data, last_update_success=True):
    coordinator = SimpleNamespace(data=data, last_update_success=last_update_success)
    return BinCollectionTodaySensor(coordinator, SimpleNamespace(entry_id="entry1", title="Home"))


@pytest.mark.parametrize(
    ("day", "bins"),
    [(21, []), (22, ["Food caddy", "Grey bin"]), (23, []), (24, ["Green bin"])],
)
def test_lists_the_bins_due_today(day, bins):
    sensor = _sensor(COLLECTIONS)
    with patch("custom_components.east_dunbartonshire.binary_sensor.dt_util.now") as now:
        now.return_value = datetime(2025, 4, day, 6, 0)
        assert sensor.available
        assert sensor.is_on is bool(bins)
        assert sensor.extra_state_attributes == {"bins": bins}


def test_failed_fetch_keeps_known_dates_until_they_have_all_passed():
    sensor = _sensor(COLLECTIONS, last_update_success=False)
    with patch("custom_components.east_dunbartonshire.binary_sensor.dt_util.now") as now:
        now.return_value = datetime(2025, 4, 22, 6, 0)
        assert sensor.available
        assert sensor.is_on
        now.return_value = datetime(2025, 4, 25, 6, 0)
        assert not sensor.available


@pytest.mark.parametrize("data", [None, []])
def test_unavailable_without_data(data):
    assert not _sensor(data).available
