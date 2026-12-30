"""Real requests to every website the integration reads, run daily by CI.

A failure here means the website has changed and the integration needs updating.

Run with: make test-live
"""

from datetime import timedelta

from homeassistant.util import dt as dt_util

from custom_components.east_dunbartonshire.air_quality import AIR_QUALITY_URL, parse_readings
from custom_components.east_dunbartonshire.bins import (
    fetch_collections,
    search_properties,
)
from custom_components.east_dunbartonshire.gritting import GRITTING_URL, parse_report
from custom_components.east_dunbartonshire.planning import PLANNING_URL, parse_list
from custom_components.east_dunbartonshire.school_holidays import fetch_school_holidays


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


async def test_school_holidays(session):
    data = await fetch_school_holidays(session)
    today = dt_util.now().date()
    assert data.covers(today), "The published calendars do not cover today"
    assert data.in_service_days, "No in-service days found"
    # Without these, the end of a break is a guess.
    assert any(e.pupils_return for e in data.holidays), "No break says when pupils return"


async def test_gritting(session):
    async with session.get(GRITTING_URL) as resp:
        resp.raise_for_status()
        report = parse_report(await resp.text())
    now = dt_util.now()
    if now.month in (5, 6, 7, 8, 9, 10):
        return  # there may be no report out of season
    assert report, "No gritting report found"
    assert now - report.reported < timedelta(days=4), f"The report is from {report.reported}"


async def test_air_quality(session):
    async with session.get(AIR_QUALITY_URL) as resp:
        resp.raise_for_status()
        readings = parse_readings(await resp.text())
    # One site can be out of action, but not all of them.
    assert readings, "No air quality readings found"
    latest = max(r.measured for r in readings.values())
    assert dt_util.now() - latest < timedelta(days=2), f"The latest reading is from {latest}"
