"""Real requests to the council's website, run daily by CI.

A failure here means the website has changed and the integration needs updating.

Run with: make test-live
"""

from datetime import date

from custom_components.east_dunbartonshire.bins import (
    fetch_collections,
    search_properties,
)
from custom_components.east_dunbartonshire.garden_waste import (
    GARDEN_WASTE_URL,
    parse_permit_sales,
)


async def test_east_dunbartonshire(session):
    properties = await search_properties(session, "Bearsden")
    assert properties, "No properties found for East Dunbartonshire"
    uprn = properties[0]["uprn"]
    collections = await fetch_collections(session, uprn)
    assert collections, f"No bin collections for East Dunbartonshire UPRN {uprn}"


async def test_garden_waste_permits(session):
    async with session.get(GARDEN_WASTE_URL) as resp:
        resp.raise_for_status()
        sales = parse_permit_sales(await resp.text())
    assert sales, "The garden waste page does not say when permits are on sale"
    assert max(sales).season >= date.today().year
