"""Unit tests for reading road closures from the council's page."""

import asyncio
from datetime import UTC, date, datetime
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from custom_components.east_dunbartonshire.calendar import RoadClosuresCalendar
from custom_components.east_dunbartonshire.road_closures import (
    RoadClosure,
    RoadClosures,
    parse_closures,
)

TODAY = date(2026, 12, 29)


def _item(title, duration):
    return f"""<div><h3 class="t"><button><span>{title}</span></button></h3></div><div><ul>
<li><strong>Reason for road closure:</strong> Resurfacing &amp; repairs</li>
<li><strong>Road affected: </strong>High Street at its junction with Low Street</li>
<li><strong>Duration:</strong>&nbsp;{duration}</li>
<li><strong>Notes:</strong> Use other routes.</li></ul></div>"""


def _page(*items, section="Scheduled road closures"):
    return f'<h2>Sections on this page</h2><h2 class="x">{section}</h2>{"".join(items)}'


def _periods(duration):
    closures = parse_closures(_page(_item("Town - Road", duration)), TODAY).closures
    return [(f"{c.start:%Y-%m-%d %H:%M}", f"{c.end:%Y-%m-%d %H:%M}") for c in closures]


def test_reads_the_details():
    page = _page(
        _item("Town - Road", "from 6am on Monday 11 January 2027 until 6pm on 15 January 2027")
    )

    assert parse_closures(page, TODAY) == RoadClosures(
        [
            RoadClosure(
                "Town - Road",
                datetime(2027, 1, 11, 6, tzinfo=UTC),
                datetime(2027, 1, 15, 18, tzinfo=UTC),
                "High Street at its junction with Low Street",
                "Resurfacing & repairs",
            )
        ]
    )


@pytest.mark.parametrize(
    ("duration", "expected"),
    [
        (
            "From 9.30am until 3.30pm on Wednesday 6 January 2027",
            [("2027-01-06 09:30", "2027-01-06 15:30")],
        ),
        (
            "10pm until 6am each night/morning from Monday 18 January 2027 "
            "until 6am on Wednesday 20 January 2027",
            [("2027-01-18 22:00", "2027-01-19 06:00"), ("2027-01-19 22:00", "2027-01-20 06:00")],
        ),
        (  # several periods, the second without years
            "6am on Monday 30 November 2026 until 6pm on Friday 18 December 2026 "
            "then from 6am on Monday 4 January until 6pm Friday 12 February.",
            [("2026-11-30 06:00", "2026-12-18 18:00"), ("2027-01-04 06:00", "2027-02-12 18:00")],
        ),
        (  # the wrong year: 25 January 2026 was a Sunday
            "12.01am on Monday 4 January until 11.59pm on Monday 25 January 2026",
            [("2027-01-04 00:01", "2027-01-25 23:59")],
        ),
        (  # no year has this weekday nearby, so the stated year stands
            "6am on Monday 28 June 2027 until 6pm on Monday 30 June 2027",
            [("2027-06-28 06:00", "2027-06-30 18:00")],
        ),
    ],
)
def test_date_wording(duration, expected):
    assert _periods(duration) == expected


def test_unclear_dates_are_counted_and_skipped():
    page = _page(
        _item("A", "Construction is estimated to conclude by Autumn 2026"),
        _item("Impossible", "6am on Monday 31 June 2027 until 6pm on Friday 2 July 2027"),
        _item("B", "6am on Monday 11 January 2027 until 6pm on Friday 15 January 2027"),
    )

    result = parse_closures(page, TODAY)

    assert [c.title for c in result.closures] == ["B"]
    assert result.unreadable == 2


def test_other_sections_are_ignored_and_a_different_page_is_an_error():
    with pytest.raises(ValueError):
        parse_closures(_page(_item("A", ""), section="Useful links"), TODAY)
    assert parse_closures(_page(), TODAY) == RoadClosures()


def test_calendar_shows_the_current_or_next_closure():
    def closure(title, start, end):
        return RoadClosure(
            title, datetime(2027, 1, start, tzinfo=UTC), datetime(2027, 1, end, tzinfo=UTC), "", ""
        )

    calendar = RoadClosuresCalendar(
        SimpleNamespace(data=RoadClosures([closure("A", 1, 3), closure("B", 5, 8)]))
    )

    with patch("custom_components.east_dunbartonshire.calendar.dt_util.now") as now:
        for day, title in ((2, "A"), (4, "B"), (6, "B")):
            now.return_value = datetime(2027, 1, day, tzinfo=UTC)
            assert calendar.event["summary"] == title
        now.return_value = datetime(2027, 1, 9, tzinfo=UTC)
        assert calendar.event is None

    events = asyncio.run(
        calendar.async_get_events(
            None, datetime(2027, 1, 2, tzinfo=UTC), datetime(2027, 1, 5, tzinfo=UTC)
        )
    )
    assert [e["summary"] for e in events] == ["A"]
