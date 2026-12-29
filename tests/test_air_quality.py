"""Unit tests for the air quality sensors."""

import json
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from custom_components.east_dunbartonshire.air_quality import AirQualityReading, parse_readings
from custom_components.east_dunbartonshire.sensor import AirQualitySensor

MEASURED = datetime(2026, 12, 29, 9, tzinfo=UTC)


def _page(*sites):
    features = [
        {
            "properties": {
                "site_id": site,
                "overall_index": index,
                "pollutant_id": "NO2,PM10",
                "last_updated": "29/12/2026 09:00",
            }
        }
        for site, index in sites
    ]
    data = json.dumps({"aq_latest_measured_map": {"geojson": {"features": features}}})
    return (
        '<script type="application/json" data-drupal-selector="drupal-settings-json">'
        f"{data}</script>"
    )


def test_reads_only_council_sites_that_have_an_index():
    assert parse_readings(_page(("EDB1", 2), ("EDB2", 0), ("GLA1", 5))) == {
        "EDB1": AirQualityReading(2, MEASURED, ["NO2", "PM10"])
    }


@pytest.mark.parametrize("page", ["<html>Maintenance</html>", _page(("GLA1", 5))])
def test_page_without_council_data_is_an_error(page):
    with pytest.raises(ValueError):
        parse_readings(page)


@pytest.mark.parametrize(
    ("index", "band"),
    [(3, "Low"), (4, "Moderate"), (6, "Moderate"), (7, "High"), (9, "High"), (10, "Very high")],
)
def test_bands(index, band):
    assert AirQualityReading(index, MEASURED, []).band == band


def test_sensor_ignores_an_old_reading():
    sensor = AirQualitySensor(
        SimpleNamespace(data={"EDB1": AirQualityReading(2, MEASURED, ["NO2"])}), "EDB1"
    )

    with patch("custom_components.east_dunbartonshire.air_quality.dt_util.now") as now:
        now.return_value = MEASURED.replace(hour=14)
        assert sensor.native_value == 2
        assert sensor.extra_state_attributes["band"] == "Low"
        now.return_value = MEASURED.replace(hour=15)
        assert sensor.native_value is None
        assert sensor.extra_state_attributes == {}


def test_sensor_unit_names_the_index():
    sensor = AirQualitySensor(SimpleNamespace(data=None), "EDB1")

    assert sensor._attr_native_unit_of_measurement == "DAQI"
