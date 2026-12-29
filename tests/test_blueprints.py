"""Tests that run each blueprint as a real automation."""

from __future__ import annotations

import re
import shutil
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import probatio
import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import template
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    MockModule,
    async_fire_time_changed,
    async_mock_service,
    mock_integration,
    mock_platform,
)

from .conftest import Council, load, planning_response

ROOT = Path(__file__).parent.parent
FOLDER = "blueprints/automation/east_dunbartonshire"
BLUEPRINTS = sorted((ROOT / FOLDER).glob("*.yaml"))


@pytest.mark.parametrize("path", BLUEPRINTS, ids=lambda p: p.stem)
def test_blueprint_can_be_imported_from_the_readme(path: Path) -> None:
    url = f"https://github.com/d0ugal/east-dunbartonshire-homeassistant/blob/main/{FOLDER}/{path.name}"
    assert f"source_url: {url}\n" in path.read_text()
    assert path.name in (ROOT / "README.md").read_text()


@pytest.fixture
def notifications() -> list[dict]:
    """What has been sent to the phone."""
    return []


@pytest.fixture
def phone(hass: HomeAssistant, notifications: list[dict]) -> str:
    """A device with a stand-in for the companion app's notify action."""

    async def notify(hass, config, variables, context) -> None:
        fields = {k: config[k] for k in ("title", "message", "data") if k in config}
        notifications.append(template.render_complex(fields, variables))

    mock_integration(hass, MockModule("mobile_app"))
    mock_platform(
        hass,
        "mobile_app.device_action",
        SimpleNamespace(
            ACTION_SCHEMA=cv.DEVICE_ACTION_BASE_SCHEMA.extend(
                {
                    probatio.Required("type"): "notify",
                    probatio.Required("message"): cv.template,
                    probatio.Optional("title"): cv.template,
                    probatio.Optional("data"): cv.template_complex,
                }
            ),
            async_call_action_from_config=notify,
        ),
    )
    app = MockConfigEntry(domain="mobile_app", state=ConfigEntryState.LOADED)
    app.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=app.entry_id, identifiers={("mobile_app", "phone")}
    )
    return device.id


@pytest.fixture
async def automate(hass: HomeAssistant, tmp_path: Path):
    """Create an automation from a blueprint."""
    hass.config.config_dir = str(tmp_path)
    shutil.copytree(ROOT / "blueprints", tmp_path / "blueprints")

    async def _automate(name: str, **inputs) -> None:
        blueprint = {"path": f"east_dunbartonshire/{name}.yaml", "input": inputs}
        assert await async_setup_component(
            hass, "automation", {"automation": {"use_blueprint": blueprint}}
        )
        await hass.async_block_till_done()
        assert hass.states.async_entity_ids("automation"), "The blueprint is not valid"

    yield _automate
    await hass.services.async_call("automation", "turn_off", {"entity_id": "all"}, blocking=True)


@pytest.fixture
def advance(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    async def _advance(to: str | timedelta) -> None:
        if isinstance(to, timedelta):
            freezer.tick(to)
        else:
            freezer.move_to(to)
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    return _advance


async def test_bin_day(hass, setup, entry, phone, notifications, automate, advance) -> None:
    await setup(entry)
    await automate("bin_day", bin_sensor="binary_sensor.home_bin_collection_today", phone=phone)

    await advance("2026-12-30 06:00:01+00:00")
    assert notifications[-1]["message"] == "Grey bin"
    assert notifications[-1]["data"]["live_update"] is True

    await advance("2026-12-30 12:00:01+00:00")
    assert notifications[-1]["message"] == "clear_notification"


@pytest.mark.parametrize(("day", "runs"), [("2027-01-04", 0), ("2027-01-05", 1), ("2027-01-09", 0)])
async def test_school_day(hass, setup, entry, automate, advance, day: str, runs: int) -> None:
    routine = async_mock_service(hass, "script", "morning")
    await setup(entry)
    await advance(f"{day} 00:00:01+00:00")
    await automate(
        "school_day",
        school_day_sensor="binary_sensor.east_dunbartonshire_schools_school_day_today",
        routine=[{"action": "script.morning"}],
    )

    await advance(f"{day} 07:00:01+00:00")

    assert len(routine) == runs


@pytest.mark.parametrize("planned", [True, False])
async def test_gritting(
    hass, setup, council: Council, entry, phone, notifications, automate, advance, planned: bool
) -> None:
    await setup(entry)
    await automate(
        "gritting_planned",
        gritting_sensor="sensor.east_dunbartonshire_roads_gritting_action",
        phone=phone,
    )
    page = load("gritting.html").replace("Monday 28th", "Tuesday 29th")
    if planned:
        page = re.sub(r"<span>No Action </span>Required", "Grit primary routes", page)
    council.respond("gritting", text=page)

    await advance(timedelta(hours=1, minutes=1))

    assert [n["title"] for n in notifications] == (
        ["Gritting: Grit primary routes"] if planned else []
    )


@pytest.mark.parametrize(
    ("keywords", "notified"), [([], 1), (["Extension"], 1), (["demolition"], 0)]
)
async def test_planning_application(
    hass,
    setup,
    council: Council,
    entry,
    phone,
    notifications,
    automate,
    advance,
    keywords: list[str],
    notified: int,
) -> None:
    council.respond("planning", text=planning_response("A"))
    await setup(entry)
    await automate(
        "planning_application",
        application_event="event.home_new_planning_application",
        keywords=keywords,
        phone=phone,
    )

    council.respond("planning", text=planning_response("A", "B"))
    await advance(timedelta(hours=4, minutes=1))
    # Reloading must not announce it again.
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)

    assert len(notifications) == notified
    if notified:
        assert notifications[0]["message"] == (
            "1 Example Street, Edinburgh (49 m): Single storey extension"
        )
        assert notifications[0]["data"]["tag"] == "east_dunbartonshire_B"


async def test_garden_waste_permit(
    hass, setup, council: Council, entry, phone, notifications, automate, advance
) -> None:
    await setup(entry)
    await automate(
        "garden_waste_permit",
        permit_sensor="binary_sensor.east_dunbartonshire_garden_waste_permits_on_sale",
        phone=phone,
    )
    await advance("2027-01-21 12:00:00+00:00")
    assert notifications == []

    council.respond("garden_waste", text=load("bins_and_recycling.html").replace("2026", "2027"))
    await advance(timedelta(hours=24, minutes=1))
    assert [n["title"] for n in notifications] == ["Garden waste permits are on sale"]
    assert "2027" in notifications[0]["message"]

    # Reloading must not announce it again.
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    await advance("2027-02-13 10:00:01+00:00")
    assert len(notifications) == 1

    await advance("2027-02-14 10:00:01+00:00")
    assert [n["title"] for n in notifications[1:]] == ["Got your garden waste permit?"]


async def test_garden_waste_permit_without_the_second_reminder(
    hass, setup, entry, phone, notifications, automate, advance
) -> None:
    await setup(entry)
    await automate(
        "garden_waste_permit",
        permit_sensor="binary_sensor.east_dunbartonshire_garden_waste_permits_on_sale",
        phone=phone,
        remind_again=False,
    )

    await advance("2027-02-14 10:00:01+00:00")

    assert notifications == []
