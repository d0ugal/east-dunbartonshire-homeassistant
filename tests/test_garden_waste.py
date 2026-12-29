"""Tests for the garden waste permits."""

from __future__ import annotations

from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.east_dunbartonshire.garden_waste import PermitSale, parse_permit_sales

from .conftest import Council, load

SENSOR = "binary_sensor.east_dunbartonshire_garden_waste_permits_on_sale"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Each of these is the council's own wording.
        (
            "Our garden waste permit will become available for 2027 garden waste "
            "collection season early next year.",
            [PermitSale(2027, False)],
        ),
        (
            "There is a charge. The garden waste permit application form is now open for "
            "the 2026 season.",
            [PermitSale(2026, True)],
        ),
        ("Garden Waste permits now available for 2026 collections", [PermitSale(2026, True)]),
        ("You can now apply for garden waste <b>permits</b> for 2026.", [PermitSale(2026, True)]),
        ("You can apply for a garden waste collection permit online.", []),
        ("Until 7 July 2024, the Council has chosen to offer a free service.", []),
        # And some that it might use.
        ("Permits for 2027 are not yet available.", [PermitSale(2027, False)]),
        ("Permit sales for 2027 have now closed.", [PermitSale(2027, False)]),
    ],
)
def test_wording(text: str, expected: list[PermitSale]) -> None:
    assert parse_permit_sales(f"<div><p>{text}</p></div>") == expected


async def test_last_year_is_not_mistaken_for_this_year(
    hass: HomeAssistant, setup, entry: MockConfigEntry
) -> None:
    """One page still says that the 2026 permits are open."""
    await setup(entry)

    state = hass.states.get(SENSOR)
    assert state.state == "off"
    assert state.attributes["season"] == 2027


@pytest.mark.parametrize("page", ["garden_waste", "bins_and_recycling"])
async def test_on_sale_when_either_page_says_so(
    hass: HomeAssistant,
    setup,
    council: Council,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    page: str,
) -> None:
    await setup(entry)

    council.respond(page, text=load("bins_and_recycling.html").replace("2026", "2027"))
    freezer.tick(timedelta(hours=24, minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)

    assert hass.states.get(SENSOR).state == "on"


@pytest.mark.parametrize(("day", "state"), [("2026-11-30", "on"), ("2026-12-01", "off")])
async def test_an_old_announcement_ends_with_its_season(
    hass: HomeAssistant,
    setup,
    council: Council,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    day: str,
    state: str,
) -> None:
    freezer.move_to(f"{day} 12:00:00+00:00")
    council.respond("garden_waste", text="")

    await setup(entry)

    assert hass.states.get(SENSOR).state == state


async def test_unavailable_when_the_council_says_nothing(
    hass: HomeAssistant, setup, council: Council, entry: MockConfigEntry
) -> None:
    council.respond("garden_waste", text="")
    council.respond("bins_and_recycling", text="")

    await setup(entry)

    assert hass.states.get(SENSOR).state == "unavailable"
