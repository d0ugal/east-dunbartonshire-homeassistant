"""Failed requests must not put personal details in the log."""

import asyncio
import traceback
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.east_dunbartonshire.coordinator import EastDunbartonshireCoordinator
from custom_components.east_dunbartonshire.planning import PlanningCoordinator

BASE = "custom_components.east_dunbartonshire"


class _RequestError(Exception):
    status = 503


@pytest.mark.parametrize(
    ("coordinator", "request_function"),
    [
        (
            EastDunbartonshireCoordinator(None, SimpleNamespace(data={"uprn": "SECRET"})),
            f"{BASE}.coordinator._fetch_collections",
        ),
        (PlanningCoordinator(None, 55.9, -4.2), f"{BASE}.planning._latlon_to_bng"),
    ],
    ids=["bins", "planning"],
)
def test_request_details_are_not_logged(coordinator, request_function):
    error = _RequestError("Cannot connect to https://example.com/?where=SECRET")

    with (
        patch(request_function, AsyncMock(side_effect=error)),
        pytest.raises(UpdateFailed) as raised,
    ):
        asyncio.run(coordinator._async_update_data())

    assert "_RequestError (HTTP 503)" in str(raised.value)
    assert "https://example.com" not in "".join(traceback.format_exception(raised.value))
