"""Tests for reading and remembering planning applications."""

import json

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.east_dunbartonshire.grid import grid_to_latlon, latlon_to_grid
from custom_components.east_dunbartonshire.planning import parse_list, planning_store

from .conftest import A, Council, load, planning_response


# Public landmarks, with grid references from the postcode directory.
@pytest.mark.parametrize(
    ("lat", "lon", "expected"),
    [
        (55.952059, -3.174591, (326751, 673849)),  # Scottish Parliament
        (51.50101, -0.141563, (529090, 179645)),  # Buckingham Palace
        (50.066019, -5.713697, (134340, 25043)),  # Land's End
    ],
)
def test_grid_conversion(lat, lon, expected):
    assert latlon_to_grid(lat, lon) == pytest.approx(expected, abs=10)
    assert grid_to_latlon(*latlon_to_grid(lat, lon)) == pytest.approx((lat, lon), abs=0.00002)


def test_reading_the_list() -> None:
    applications, unreadable = parse_list(load("planning.html"))

    assert unreadable == 1
    assert list(applications) == ["TP/ED/26/0001", "TP/ED/26/0002", "TP/ED/26/0003"]
    assert applications["TP/ED/26/0001"] == {
        "address": "1 Example Street, Edinburgh",
        "description": "Single storey extension & raised terrace",
        "validated": "2026-12-21",
        "easting": 326755,
        "northing": 673898,
    }
    assert applications["TP/ED/26/0002"]["validated"] == "2026-12-18"


def test_the_markup_varies() -> None:
    page = """<h3><strong>Application No</strong>: TP/ED/26/1001</h3>
    <p><strong>Application Type</strong>:Full planning permission<br />
    <strong>Proposal</strong>: Porch<br /><strong>Location</strong>:1 Example Street<br />
    <strong>Applicant</strong>: Named Applicant<br />
    <strong>Grid Reference </strong>: 326755 673898<br />
    <strong>Validated On </strong>: 27.03.2026</p>"""

    assert parse_list(page) == (
        {
            A: {
                "address": "1 Example Street",
                "description": "Porch",
                "validated": "2026-03-27",
                "easting": 326755,
                "northing": 673898,
            }
        },
        0,
    )


def test_an_unreadable_date_does_not_lose_the_application() -> None:
    page = planning_response(A).replace("21 December 2026", "Monday")

    assert parse_list(page)[0][A]["validated"] is None


@pytest.mark.parametrize(
    "page", ["<h1>Down for maintenance</h1>", "<h3>Application No: 1</h3> No applications"]
)
def test_a_page_that_cannot_be_read_is_an_error(page: str) -> None:
    with pytest.raises(ValueError, match="No planning applications could be read"):
        parse_list(page)


async def test_applicants_are_not_kept_and_nothing_is_left_after_removal(
    hass: HomeAssistant, setup, council: Council, entry: MockConfigEntry
) -> None:
    await setup(entry)
    saved = await planning_store(hass, entry.entry_id).async_load()
    states = [s.as_dict() for s in hass.states.async_all()]

    assert saved
    for kept in (json.dumps(saved), json.dumps(states, default=str)):
        assert "TP/ED/26/0001" in kept
        assert "Named" not in kept
        assert "Hidden Lane" not in kept

    await hass.config_entries.async_remove(entry.entry_id)
    assert await planning_store(hass, entry.entry_id).async_load() is None
