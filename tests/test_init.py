"""Tests for setting up, updating and unloading config entries."""

from __future__ import annotations

import asyncio
from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    snapshot_platform,
)
from syrupy.assertion import SnapshotAssertion

from custom_components.east_dunbartonshire import PLATFORMS

from .conftest import Council

BIN = "sensor.home_food_caddy"
SCHOOL_DAY = "binary_sensor.east_dunbartonshire_schools_school_day_today"
OPTIONAL = (
    "school_holidays",
    "gritting",
    "road_closures",
    "air_quality",
    "garden_waste",
    "planning",
)


async def _tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta: timedelta) -> None:
    freezer.tick(delta)
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


@pytest.mark.parametrize("platform", PLATFORMS)
async def test_entities(
    hass: HomeAssistant,
    setup,
    entry: MockConfigEntry,
    platform,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("custom_components.east_dunbartonshire.PLATFORMS", [platform])
    await setup(entry)

    await snapshot_platform(hass, entity_registry, snapshot, entry.entry_id)


async def test_optional_sources_can_all_fail(
    hass: HomeAssistant, setup, council: Council, entry: MockConfigEntry
) -> None:
    """An outage elsewhere must not stop the bin sensors loading."""
    for source in OPTIONAL:
        council.respond(source, exc=TimeoutError())

    await setup(entry)

    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get(BIN).state == "2026-12-29"
    for entity_id in (
        SCHOOL_DAY,
        "sensor.east_dunbartonshire_roads_gritting_action",
        "calendar.east_dunbartonshire_roads_road_closures",
        "sensor.east_dunbartonshire_air_quality_bearsden",
        "binary_sensor.east_dunbartonshire_garden_waste_permits_on_sale",
        "sensor.home_nearby_planning_applications",
    ):
        assert hass.states.get(entity_id).state == "unavailable"


async def test_setup_is_retried_without_the_bin_dates(
    hass: HomeAssistant, setup, council: Council, entry: MockConfigEntry
) -> None:
    council.respond("bins", status=503)

    await setup(entry)

    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_does_not_wait_for_the_planning_server(
    hass: HomeAssistant, council: Council, entry: MockConfigEntry
) -> None:
    async def hang(*args):
        await asyncio.Event().wait()

    council.respond("planning", side_effect=hang)
    entry.add_to_hass(hass)

    await asyncio.wait_for(hass.config_entries.async_setup(entry.entry_id), 5)

    assert entry.state is ConfigEntryState.LOADED


async def test_unloading_and_reloading(hass: HomeAssistant, setup, entry: MockConfigEntry) -> None:
    await setup(entry)

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
    assert hass.states.get(BIN).state == "unavailable"

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(BIN).state == "2026-12-29"
    assert hass.states.get(SCHOOL_DAY).state == "off"


async def test_council_wide_entities_exist_once_and_survive_either_address(
    hass: HomeAssistant, setup, entry: MockConfigEntry, caplog: pytest.LogCaptureFixture
) -> None:
    second = MockConfigEntry(
        domain=entry.domain,
        entry_id="entry2",
        unique_id="1000000002",
        title="Cottage",
        data={"uprn": "1000000002", "address": "2 Private Road"},
    )
    await setup(entry)
    await setup(second)

    assert hass.states.get("sensor.cottage_food_caddy").state == "2026-12-29"
    assert len([s for s in hass.states.async_all() if "school_day_today" in s.entity_id]) == 1
    assert "does not generate unique IDs" not in caplog.text

    # The remaining address takes over the council-wide entities.
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(BIN) is None
    assert hass.states.get(SCHOOL_DAY).state == "off"


async def test_states_roll_over_at_midnight_without_a_request(
    hass: HomeAssistant,
    setup,
    council: Council,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup(entry)
    grey = "sensor.home_grey_bin"
    today = "binary_sensor.home_bin_collection_today"
    assert hass.states.get(grey).attributes["days_until"] == 1
    assert hass.states.get(today).attributes["bins"] == ["Food caddy"]
    requests = len(council.requests("bins"))

    freezer.move_to("2026-12-30 00:00:01+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert hass.states.get(grey).attributes["days_until"] == 0
    assert hass.states.get(today).attributes["bins"] == ["Grey bin"]
    assert len(council.requests("bins")) == requests


@pytest.mark.parametrize(
    "failure",
    [{"status": 503}, {"exc": TimeoutError()}, {"text": "<h1>Down for maintenance</h1>"}],
    ids=["error", "timeout", "maintenance page"],
)
async def test_known_bin_dates_survive_an_outage_until_they_pass(
    hass: HomeAssistant,
    setup,
    council: Council,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    failure: dict,
) -> None:
    await setup(entry)
    council.respond("bins", **failure)

    await _tick(hass, freezer, timedelta(hours=24, minutes=1))
    assert hass.states.get(BIN).state == "unavailable"  # collected yesterday
    assert hass.states.get("sensor.home_green_bin").state == "2027-03-08"
    assert hass.states.get("calendar.home_bin_collections").state == "on"

    # After a failure it tries again within the hour rather than the next day.
    council.restore("bins")
    await _tick(hass, freezer, timedelta(hours=1, minutes=1))
    assert len(council.requests("bins")) == 1
    assert hass.states.get(BIN).state == "2026-12-29"


async def test_a_property_without_collections(
    hass: HomeAssistant,
    setup,
    council: Council,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """It is checked again once, in case it was a bad page, and then daily."""
    council.respond("bins", text="<p>No collections</p>")
    await setup(entry)
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get(BIN).state == "unknown"
    assert len(council.requests("bins")) == 1

    await _tick(hass, freezer, timedelta(hours=1, minutes=1))
    assert len(council.requests("bins")) == 2
    await _tick(hass, freezer, timedelta(hours=1, minutes=1))
    assert len(council.requests("bins")) == 2


async def test_failures_do_not_log_personal_details(
    hass: HomeAssistant,
    setup,
    council: Council,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    secret = ConnectionError("Cannot connect to https://example.com/?uprn=1000000001&at=55.952059")
    council.respond("bins", exc=secret)
    council.respond("planning", exc=secret)
    await setup(entry)
    council.restore("bins")
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)

    ours = "\n".join(r.getMessage() for r in caplog.records if "east_dunbartonshire" in r.name)
    assert "planning applications: ConnectionError" in ours
    for private in ("1000000001", "55.952059", "Private Road"):
        assert private not in ours


async def test_council_wide_sources_keep_updating_without_the_first_address(
    hass: HomeAssistant,
    setup,
    council: Council,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup(entry)
    await setup(MockConfigEntry(domain=entry.domain, unique_id="2", data={"uprn": "2"}))
    await hass.config_entries.async_remove(entry.entry_id)
    council.restore("gritting")  # forget the requests so far

    await _tick(hass, freezer, timedelta(hours=1, minutes=1))

    assert len(council.requests("gritting")) == 1


async def test_nothing_is_fetched_after_the_last_address_is_unloaded(
    hass: HomeAssistant,
    setup,
    council: Council,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup(entry)
    await hass.config_entries.async_unload(entry.entry_id)
    council.restore("gritting")

    await _tick(hass, freezer, timedelta(hours=25))

    assert not any(council.requests(source) for source in ("bins", *OPTIONAL))
