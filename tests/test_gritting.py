"""Unit tests for the gritting report."""

from datetime import datetime

from homeassistant.util import dt as dt_util

from custom_components.east_dunbartonshire.gritting import GrittingReport, parse_report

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
    datetime(2026, 12, 28, 12, tzinfo=dt_util.get_default_time_zone()),
    "Clear spells & showers. Rain tomorrow.",
    "No Action Required",
)


def test_parse_report():
    assert parse_report(PAGE) == REPORT


def test_page_without_a_report():
    assert parse_report("<p>The gritting season has ended.</p>") is None
