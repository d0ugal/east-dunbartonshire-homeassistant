"""Unit tests for the planning application search."""

import asyncio
import json

import pytest

from custom_components.east_dunbartonshire.grid import latlon_to_grid
from custom_components.east_dunbartonshire.planning import _fetch_nearby


# Public landmarks, with grid references from the postcode directory.
@pytest.mark.parametrize(
    ("lat", "lon", "expected"),
    [
        (55.952059, -3.174591, (326751, 673849)),  # Scottish Parliament
        (51.50101, -0.141563, (529090, 179645)),  # Buckingham Palace
        (50.066019, -5.713697, (134340, 25043)),  # Land's End
    ],
)
def test_latlon_to_grid(lat, lon, expected):
    assert latlon_to_grid(lat, lon) == pytest.approx(expected, abs=10)


class _Response:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def raise_for_status(self):
        pass

    async def json(self):
        def feature(keyval, lat):
            return {"attributes": {"KEYVAL": keyval}, "centroid": {"x": -3.1746, "y": lat}}

        return {"features": [feature("near", 55.9525), feature("far", 55.9621)]}


class _Session:
    def get(self, url, params, headers):
        self.params = params
        return _Response()


def _search(easting, northing):
    session = _Session()
    data = asyncio.run(_fetch_nearby(session, easting, northing, 55.952059, -3.174591, 500))
    return json.loads(session.params["geometry"]), data


def test_search_does_not_reveal_the_exact_location():
    box, _ = _search(326751, 673849)

    assert box == {"xmin": 326000, "ymin": 673000, "xmax": 328000, "ymax": 675000}
    # A neighbour a few streets away sends the same search.
    assert _search(326601, 673999)[0] == box


def test_results_are_filtered_to_the_radius_locally():
    _, data = _search(326751, 673849)

    assert [a.reference for a in data.applications] == ["near"]
