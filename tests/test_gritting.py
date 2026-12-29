"""Unit tests for the gritting report."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from custom_components.east_dunbartonshire.gritting import GrittingReport, parse_report
from custom_components.east_dunbartonshire.sensor import GrittingSensor

PAGE = """
<p>Weather forecasts and gritting actions will be updated on this page each day by 3pm.</p>
<h3>Report Date:&nbsp; Monday 28th December 2026</h3>
<h3>Report Time: 12:00</h3>
<p><strong>24 Hour Summary for East Dunbartonshire Council</strong></p>
<p><strong>General Synopsis:</strong></p>
<p>Clear spells &amp; showers.</p>
<p>Rain tomorrow.  </p>
<p><strong>Gritting Action</strong></p>
<p class="MsoNormal"><span>No Action </span>Required</p>
<p>To report a gritting issue please complete our online form.</p>
"""
REPORT = GrittingReport(
    datetime(2026, 12, 28, 12, tzinfo=UTC),
    "Clear spells & showers. Rain tomorrow.",
    "No Action Required",
)


def test_parse_report():
    assert parse_report(PAGE) == REPORT


def test_page_without_a_report():
    assert parse_report("<p>The gritting season has ended.</p>") is None


@pytest.mark.parametrize(
    ("now", "state"),
    [
        (datetime(2026, 12, 29, 15, tzinfo=UTC), "No Action Required"),
        (datetime(2026, 12, 29, 18, tzinfo=UTC), None),
    ],
)
def test_an_old_report_does_not_say_no_action(now, state):
    sensor = GrittingSensor(SimpleNamespace(data=REPORT))

    with patch("custom_components.east_dunbartonshire.gritting.dt_util.now", return_value=now):
        assert sensor.native_value == state
    assert sensor.extra_state_attributes["reported"] == "2026-12-28T12:00:00+00:00"


def test_no_report():
    sensor = GrittingSensor(SimpleNamespace(data=None))

    assert sensor.native_value is None
    assert sensor.extra_state_attributes == {}
