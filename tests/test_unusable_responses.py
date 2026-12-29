"""Successful responses without usable data must count as failures."""

import asyncio

import pytest

from custom_components.east_dunbartonshire.planning import _fetch_nearby
from custom_components.east_dunbartonshire.school_holidays import _fetch_school_holidays


class _Session:
    def __init__(self, body):
        self.body = body

    def get(self, *args, **kwargs):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def raise_for_status(self):
        pass

    async def json(self):
        return self.body

    async def text(self):
        return self.body


def _planning(body):
    return asyncio.run(_fetch_nearby(_Session(body), 326751, 673849, 55.952059, -3.174591, 500))


def test_planning_server_error_is_not_read_as_no_applications():
    with pytest.raises(ValueError):
        _planning({"error": {"code": 400, "message": "Failed to execute query."}})


def test_no_planning_applications_nearby():
    assert _planning({"features": []}).applications == []


def test_school_holidays_page_without_calendars():
    with pytest.raises(ValueError):
        asyncio.run(_fetch_school_holidays(_Session("<html>Down for maintenance</html>")))
