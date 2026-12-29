"""Real requests to the council's website, run daily by CI.

A failure here means the website has changed and the integration needs updating.

Run with: make test-live
"""

from custom_components.east_dunbartonshire.bins import (
    fetch_collections,
    search_properties,
)


async def test_east_dunbartonshire(session):
    properties = await search_properties(session, "Bearsden")
    assert properties, "No properties found for East Dunbartonshire"
    uprn = properties[0]["uprn"]
    collections = await fetch_collections(session, uprn)
    assert collections, f"No bin collections for East Dunbartonshire UPRN {uprn}"
