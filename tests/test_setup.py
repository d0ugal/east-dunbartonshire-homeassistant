"""Unit tests for config entry setup."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest

from custom_components.east_dunbartonshire import DOMAIN, PLATFORMS, async_setup_entry


class _FakeCoordinator:
    """Stands in for a coordinator; records which refresh method setup used."""

    def __init__(self, *args, fail_first_refresh=False, **kwargs):
        self.fail_first_refresh = fail_first_refresh
        self.refreshed = False
        self.listener_updates = 0

    async def async_config_entry_first_refresh(self):
        if self.fail_first_refresh:
            raise RuntimeError("first refresh failed")
        self.refreshed = True

    def async_update_listeners(self):
        self.listener_updates += 1

    async def async_refresh(self):
        # Never raises: a failed update is recorded on the coordinator instead.
        self.refreshed = True


class _FailingFirstRefresh(_FakeCoordinator):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, fail_first_refresh=True, **kwargs)


def _hass():
    return SimpleNamespace(
        data={},
        config=SimpleNamespace(latitude=55.9, longitude=-4.2),
        config_entries=SimpleNamespace(async_forward_entry_setups=AsyncMock()),
    )


def _entry(background_tasks):
    def create_background_task(_hass, coro, _name):
        background_tasks.append(asyncio.ensure_future(coro))

    return SimpleNamespace(
        entry_id="entry1",
        title="Home",
        async_on_unload=Mock(),
        async_create_background_task=create_background_task,
    )


def _setup(hass, *, bins, school, planning, finish_background=True):
    base = "custom_components.east_dunbartonshire"

    async def run():
        background_tasks = []
        result = await asyncio.wait_for(async_setup_entry(hass, _entry(background_tasks)), 1)
        if finish_background:
            await asyncio.gather(*background_tasks)
        return result

    with (
        patch(f"{base}.EastDunbartonshireCoordinator", bins),
        patch(f"{base}.SchoolHolidaysCoordinator", school),
        patch(f"{base}.GrittingCoordinator", school),
        patch(f"{base}.AirQualityCoordinator", school),
        patch(f"{base}.RoadClosuresCoordinator", school),
        patch(f"{base}.PlanningCoordinator", planning),
    ):
        return asyncio.run(run())


def test_setup_succeeds_when_optional_sources_fail():
    """A planning or school holiday outage must not stop the bin sensors loading."""
    hass = _hass()

    assert _setup(
        hass, bins=_FakeCoordinator, school=_FailingFirstRefresh, planning=_FailingFirstRefresh
    )

    domain_data = hass.data[DOMAIN]
    assert domain_data["entry1"].refreshed
    assert domain_data["school_holidays"].refreshed
    assert domain_data["entry1_planning"].refreshed
    hass.config_entries.async_forward_entry_setups.assert_awaited_once()
    assert hass.config_entries.async_forward_entry_setups.await_args.args[1] == PLATFORMS


def test_setup_still_fails_when_bins_source_fails():
    """The bin collections are the integration's core data, so they stay required."""
    hass = _hass()

    with pytest.raises(RuntimeError, match="first refresh failed"):
        _setup(hass, bins=_FailingFirstRefresh, school=_FakeCoordinator, planning=_FakeCoordinator)

    hass.config_entries.async_forward_entry_setups.assert_not_awaited()


def test_date_based_states_are_recalculated_at_midnight():
    """days_until must not wait for the next council fetch to roll over."""
    hass = _hass()

    with patch("custom_components.east_dunbartonshire.async_track_time_change") as track:
        _setup(hass, bins=_FakeCoordinator, school=_FakeCoordinator, planning=_FakeCoordinator)

    assert track.call_args.kwargs == {"hour": 0, "minute": 0, "second": 0}
    track.call_args.args[1](None)

    assert hass.data[DOMAIN]["entry1"].listener_updates == 1
    assert hass.data[DOMAIN]["school_holidays"].listener_updates == 1


def test_setup_does_not_wait_for_the_planning_server():
    """A planning server timeout must not delay the bin sensors."""

    class _HangingRefresh(_FakeCoordinator):
        async def async_refresh(self):
            await asyncio.Event().wait()

    hass = _hass()

    assert _setup(
        hass,
        bins=_FakeCoordinator,
        school=_FakeCoordinator,
        planning=_HangingRefresh,
        finish_background=False,
    )

    hass.config_entries.async_forward_entry_setups.assert_awaited_once()
