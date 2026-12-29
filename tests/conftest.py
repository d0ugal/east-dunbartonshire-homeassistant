"""Shared fixtures. The tests run inside a real Home Assistant core."""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from pathlib import Path

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.syrupy import HomeAssistantSnapshotExtension
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
from syrupy.assertion import SnapshotAssertion

from custom_components.east_dunbartonshire.air_quality import AIR_QUALITY_URL
from custom_components.east_dunbartonshire.bins import BINS_URL
from custom_components.east_dunbartonshire.const import DOMAIN
from custom_components.east_dunbartonshire.garden_waste import (
    BINS_AND_RECYCLING_URL,
    GARDEN_WASTE_URL,
)
from custom_components.east_dunbartonshire.gritting import GRITTING_URL
from custom_components.east_dunbartonshire.planning import _ARCGIS_QUERY as PLANNING_URL
from custom_components.east_dunbartonshire.road_closures import ROAD_CLOSURES_URL
from custom_components.east_dunbartonshire.school_holidays import SCHOOL_HOLIDAYS_PAGE_URL

FIXTURES = Path(__file__).parent / "fixtures"

# A Tuesday in the Christmas holidays, when the food caddy is collected.
NOW = "2026-12-29 11:00:00+00:00"

# The Scottish Parliament, not anybody's home.
LATITUDE, LONGITUDE = 55.952059, -3.174591

_MEDIA = "https://www.eastdunbarton.gov.uk/media"
RESPONSES = {
    "bins": (BINS_URL, "bins.html"),
    "school_holidays": (SCHOOL_HOLIDAYS_PAGE_URL, "school_holidays.html"),
    "school_holidays_26": (
        f"{_MEDIA}/abc123/school-holidays-26-27.ics",
        "school-holidays-26-27.ics",
    ),
    "school_holidays_27": (
        f"{_MEDIA}/def456/school-holidays-27-28.ics",
        "school-holidays-27-28.ics",
    ),
    "gritting": (GRITTING_URL, "gritting.html"),
    "road_closures": (ROAD_CLOSURES_URL, "road_closures.html"),
    "air_quality": (AIR_QUALITY_URL, "air_quality.html"),
    "garden_waste": (GARDEN_WASTE_URL, "garden_waste.html"),
    "bins_and_recycling": (BINS_AND_RECYCLING_URL, "bins_and_recycling.html"),
    "planning": (PLANNING_URL, "planning.json"),
}


def load(name: str) -> str:
    return (FIXTURES / name).read_text()


class Council:
    """The council's websites. Each source works until told otherwise."""

    def __init__(self, mocker: AiohttpClientMocker) -> None:
        self._mocker = mocker
        self._overrides: dict[str, dict] = {}
        self._register()

    def _register(self) -> None:
        self._mocker.clear_requests()
        for source, (url, fixture) in RESPONSES.items():
            self._mocker.get(url, **self._overrides.get(source, {"text": load(fixture)}))

    def respond(self, source: str, **response) -> None:
        """Change a response, using the keyword arguments of AiohttpClientMocker."""
        self._overrides[source] = response
        self._register()

    def restore(self, source: str) -> None:
        self._overrides.pop(source, None)
        self._register()

    def requests(self, source: str) -> list:
        """The URLs requested from a source since its responses last changed."""
        url = RESPONSES[source][0]
        return [call[1] for call in self._mocker.mock_calls if str(call[1]).startswith(url)]


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load the integration from this repository."""


@pytest.fixture(autouse=True)
async def home(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    await hass.config.async_update(
        latitude=LATITUDE, longitude=LONGITUDE, time_zone="Europe/London"
    )
    freezer.move_to(NOW)


@pytest.fixture
def snapshot(snapshot: SnapshotAssertion) -> SnapshotAssertion:
    return snapshot.use_extension(HomeAssistantSnapshotExtension)


@pytest.fixture
def council(aioclient_mock: AiohttpClientMocker) -> Council:
    return Council(aioclient_mock)


@pytest.fixture
def entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        entry_id="entry1",
        unique_id="1000000001",
        title="Home",
        data={"uprn": "1000000001", "address": "1 Private Road, Bearsden, G61 1AA"},
    )


@pytest.fixture
def setup(hass: HomeAssistant, council: Council) -> Callable[[MockConfigEntry], Awaitable[None]]:
    """Set up an entry, and wait for the sources fetched in the background."""

    async def _setup(entry: MockConfigEntry) -> None:
        entry.add_to_hass(hass)
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)

    return _setup


def planning_response(*references: str) -> str:
    """A planning response with only these applications."""
    data = json.loads(load("planning.json"))
    template = data["features"][0]
    return json.dumps(
        {
            "features": [
                template | {"attributes": template["attributes"] | {"REFVAL": r, "KEYVAL": r}}
                for r in references
            ]
        }
    )
