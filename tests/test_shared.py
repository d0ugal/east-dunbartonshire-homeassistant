"""Unit tests for sharing council-wide entities between addresses."""

from types import SimpleNamespace
from unittest.mock import Mock

from custom_components.east_dunbartonshire.shared import (
    add_shared_entities,
    release_shared_entities,
)

FIRST, SECOND = SimpleNamespace(entry_id="first"), SimpleNamespace(entry_id="second")


def test_only_the_first_entry_adds_them_until_it_unloads():
    hass = SimpleNamespace(data={})
    first, second_sensors, second_calendars = Mock(), Mock(), Mock()

    add_shared_entities(hass, FIRST, first)
    add_shared_entities(hass, SECOND, second_sensors)
    add_shared_entities(hass, SECOND, second_calendars)
    first.assert_called_once()
    second_sensors.assert_not_called()

    release_shared_entities(hass, FIRST)
    second_sensors.assert_called_once()
    second_calendars.assert_called_once()

    # Coming back, for example after a reload, does not add a second set.
    add_shared_entities(hass, FIRST, first)
    first.assert_called_once()


def test_unloading_another_entry_changes_nothing():
    hass = SimpleNamespace(data={})
    first, second = Mock(), Mock()
    add_shared_entities(hass, FIRST, first)
    add_shared_entities(hass, SECOND, second)

    release_shared_entities(hass, SECOND)

    first.assert_called_once()
    second.assert_not_called()
