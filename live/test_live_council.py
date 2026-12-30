"""Real requests to the council's website, run daily by CI.

A failure here means the website has changed and the integration needs updating.

Run with: make test-live
"""

from custom_components.east_dunbartonshire.bins import (
    fetch_collections,
    search_properties,
)
from custom_components.east_dunbartonshire.planning import PLANNING_URL, parse_list


async def test_east_dunbartonshire(session):
    properties = await search_properties(session, "Bearsden")
    assert properties, "No properties found for East Dunbartonshire"
    uprn = properties[0]["uprn"]
    collections = await fetch_collections(session, uprn)
    assert collections, f"No bin collections for East Dunbartonshire UPRN {uprn}"


async def test_planning_applications(session):
    async with session.get(PLANNING_URL) as resp:
        resp.raise_for_status()
        applications, unreadable = parse_list(await resp.text())
    # A quiet week can have none, but a page that is not the list raises an error.
    assert not unreadable, f"{unreadable} planning applications could not be read"
    for reference, application in applications.items():
        assert application["address"], f"No address for {reference}"
        assert application["validated"], f"No date for {reference}"
