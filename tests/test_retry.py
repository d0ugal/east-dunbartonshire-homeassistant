"""Unit tests for retrying after a failed council website fetch."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.east_dunbartonshire.const import RETRY_INTERVAL, UPDATE_INTERVAL
from custom_components.east_dunbartonshire.coordinator import EastDunbartonshireCoordinator
from custom_components.east_dunbartonshire.school_holidays import SchoolHolidaysCoordinator

BASE = "custom_components.east_dunbartonshire"


@pytest.mark.parametrize(
    ("coordinator", "fetch"),
    [
        (
            EastDunbartonshireCoordinator(None, SimpleNamespace(data={"uprn": "1"})),
            f"{BASE}.coordinator._fetch_collections",
        ),
        (SchoolHolidaysCoordinator(None), f"{BASE}.school_holidays._fetch_school_holidays"),
    ],
    ids=["bins", "school_holidays"],
)
def test_retries_sooner_until_a_fetch_succeeds(coordinator, fetch):
    with patch(fetch, AsyncMock(side_effect=[TimeoutError, "data"])):
        with pytest.raises(UpdateFailed):
            asyncio.run(coordinator._async_update_data())
        assert coordinator.update_interval == RETRY_INTERVAL

        assert asyncio.run(coordinator._async_update_data()) == "data"
        assert coordinator.update_interval == UPDATE_INTERVAL
