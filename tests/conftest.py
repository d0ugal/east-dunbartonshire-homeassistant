"""Stub out homeassistant before any integration module is imported."""

import sys
import types
from datetime import UTC, datetime


def _add(name: str, **attrs) -> types.ModuleType:
    mod = sys.modules.get(name) or types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    sys.modules[name] = mod
    return mod


class _ConfigEntry:
    data: dict = {}
    entry_id: str = ""
    title: str = ""


class _ConfigFlow:
    def __init_subclass__(cls, **kwargs):
        pass


class _HomeAssistant:
    pass


class _Platform:
    BINARY_SENSOR = "binary_sensor"
    CALENDAR = "calendar"
    GEO_LOCATION = "geo_location"
    SENSOR = "sensor"


class _DataUpdateCoordinatorMeta(type):
    def __getitem__(cls, item):
        return cls


class _DataUpdateCoordinator(metaclass=_DataUpdateCoordinatorMeta):
    def __init__(self, *args, **kwargs):
        self.data = None


class _CoordinatorEntity:
    def __init__(self, coordinator):
        self.coordinator = coordinator

    @property
    def available(self):
        return self.coordinator.last_update_success

    def __class_getitem__(cls, item):
        return cls


class _UpdateFailed(Exception):
    pass


_add("homeassistant")
_add("homeassistant.config_entries", ConfigEntry=_ConfigEntry, ConfigFlow=_ConfigFlow)
sys.modules["homeassistant"].config_entries = sys.modules["homeassistant.config_entries"]
_add("homeassistant.const", CONF_NAME="name", Platform=_Platform)
_add("homeassistant.core", HomeAssistant=_HomeAssistant, callback=lambda func: func)
_add("homeassistant.helpers")
_add("homeassistant.helpers.aiohttp_client", async_get_clientsession=lambda *a, **k: None)
_add(
    "homeassistant.helpers.update_coordinator",
    CoordinatorEntity=_CoordinatorEntity,
    DataUpdateCoordinator=_DataUpdateCoordinator,
    UpdateFailed=_UpdateFailed,
)
_add("homeassistant.helpers.device_registry", DeviceInfo=dict)
_add(
    "homeassistant.helpers.entity_registry",
    async_get=lambda hass: hass.entity_registry,
    async_entries_for_config_entry=lambda registry, entry_id: list(registry.entries),
)
sys.modules["homeassistant.helpers"].entity_registry = sys.modules[
    "homeassistant.helpers.entity_registry"
]
_add("homeassistant.helpers.entity_platform", AddEntitiesCallback=object)
_add("homeassistant.helpers.event", async_track_time_change=lambda *a, **k: lambda: None)
_add("homeassistant.util")
_add(
    "homeassistant.util.dt",
    now=lambda: datetime.now(UTC),
    get_default_time_zone=lambda: UTC,
)
sys.modules["homeassistant.util"].dt = sys.modules["homeassistant.util.dt"]
_add("homeassistant.components")
_add(
    "homeassistant.components.sensor",
    SensorDeviceClass=types.SimpleNamespace(DATE="date"),
    SensorEntity=type("SensorEntity", (), {}),
    SensorStateClass=types.SimpleNamespace(MEASUREMENT="measurement"),
)
_add(
    "homeassistant.components.binary_sensor",
    BinarySensorEntity=type("BinarySensorEntity", (), {}),
)
_add(
    "homeassistant.components.geo_location",
    GeolocationEvent=type(
        "GeolocationEvent", (), {"unique_id": property(lambda self: self._attr_unique_id)}
    ),
)
_add("homeassistant.components.calendar", CalendarEntity=object, CalendarEvent=dict)
_add(
    "homeassistant.helpers.selector",
    **dict.fromkeys(
        (
            "SelectOptionDict",
            "SelectSelector",
            "SelectSelectorConfig",
            "TextSelector",
            "TextSelectorConfig",
        ),
        lambda *a, **k: None,
    ),
    SelectSelectorMode=types.SimpleNamespace(LIST="list"),
    TextSelectorType=types.SimpleNamespace(TEXT="text"),
)
_add("homeassistant.data_entry_flow", FlowResult=dict)
_add("voluptuous", Schema=lambda schema: schema, Required=lambda key, default=None: key)
