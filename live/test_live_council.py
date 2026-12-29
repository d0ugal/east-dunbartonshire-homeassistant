"""Real requests to the council's website, run daily by CI.

A failure here means the website has changed and the integration needs updating.

Run with: make test-live
"""

from custom_components.east_dunbartonshire.coordinator import (
    _fetch_collections,
    fetch_uprns,
)


async def test_east_dunbartonshire(session):
    properties = await fetch_uprns(session, "Bearsden")
    assert properties, "No properties found for East Dunbartonshire"
    uprn = properties[0]["uprn"]
    collections = await _fetch_collections(session, uprn)
    assert collections, f"No bin collections for East Dunbartonshire UPRN {uprn}"
