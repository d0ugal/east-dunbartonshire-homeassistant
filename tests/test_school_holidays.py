"""Unit tests for turning the council's school calendar into breaks."""

from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from custom_components.east_dunbartonshire.binary_sensor import SchoolHolidayTodaySensor
from custom_components.east_dunbartonshire.school_holidays import (
    SchoolHolidaysData,
    _build_events,
    _parse_ics,
)


def _ics(*entries):
    return "".join(
        f"BEGIN:VEVENT\r\nSUMMARY:{summary}\r\nDTSTART;VALUE=DATE:{start}\r\n"
        f"DTEND;VALUE=DATE:{end}\r\nEND:VEVENT\r\n"
        for summary, start, end in entries
    )


# The shapes the council uses: one entry per weekday, only the first day of
# summer, and entries for days that pupils are in school.
ICS = _ics(
    ("Christmas and New Year", "20261224", "20261225"),
    ("Christmas and New Year", "20261225", "20261226"),
    ("Christmas and New Year", "20261228", "20261229"),
    ("Pupils return", "20270105", "20270106"),
    ("January break", "20270215", "20270216"),
    ("January break", "20270216", "20270217"),
    ("In-Service Day", "20270217", "20270218"),
    ("Pupils return", "20270218", "20270219"),
    ("Last day of school", "20270630", "20270701"),
    ("Summer Holiday", "20270701", "20270702"),
    ("Teachers return (In-service day)", "20270813", "20270814"),
    ("Pupils return", "20270816", "20270817"),
    ("May Weekend", "20280526", "20280527"),
    ("May Weekend", "20280529", "20280530"),
    ("Last day of school", "20280628", "20280629"),
    ("Summer Holiday", "20280629", "20280630"),
)
EVENTS = _build_events(_parse_ics(ICS))


def test_breaks_run_until_pupils_return():
    breaks = [(e.summary, e.start, e.end) for e in EVENTS if not e.is_in_service_day]

    assert breaks == [
        ("Christmas and New Year", date(2026, 12, 24), date(2027, 1, 5)),
        ("January break", date(2027, 2, 15), date(2027, 2, 18)),
        ("Summer Holiday", date(2027, 7, 1), date(2027, 8, 16)),
        # No return date published: ends after the last listed day.
        ("May Weekend", date(2028, 5, 26), date(2028, 5, 30)),
        ("Summer Holiday", date(2028, 6, 29), date(2028, 6, 30)),
    ]


def test_in_service_days_are_kept():
    assert [e.start for e in EVENTS if e.is_in_service_day] == [
        date(2027, 2, 17),
        date(2027, 8, 13),
    ]


@pytest.mark.parametrize(
    ("day", "holiday"),
    [
        (datetime(2026, 12, 26), True),  # weekend during a break
        (datetime(2027, 1, 4), True),
        (datetime(2027, 1, 5), False),  # pupils return
        (datetime(2027, 6, 30), False),  # last day of school
        (datetime(2027, 7, 20), True),  # middle of summer
        (datetime(2027, 8, 16), False),
        (datetime(2028, 7, 20), None),  # beyond the published calendars
    ],
)
def test_school_holiday_today(day, holiday):
    sensor = SchoolHolidayTodaySensor(
        SimpleNamespace(data=SchoolHolidaysData(events=EVENTS, available_years=["26-27"]))
    )
    with patch("custom_components.east_dunbartonshire.binary_sensor.dt_util.now") as now:
        now.return_value = day
        assert sensor.is_on is holiday
