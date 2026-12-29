"""Council-wide entities, which must exist once however many addresses are set up."""

from __future__ import annotations

from collections.abc import Callable

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN

# Callbacks that add an entry's copy of the shared entities, by entry ID. The
# first entry is the owner: the only one whose callbacks have been called.
_KEY = f"{DOMAIN}_shared"


def add_shared_entities(hass: HomeAssistant, entry: ConfigEntry, add: Callable[[], None]) -> None:
    """Call add now if this entry owns the shared entities, or later if it takes over."""
    callbacks = hass.data.setdefault(_KEY, {})
    callbacks.setdefault(entry.entry_id, []).append(add)
    if next(iter(callbacks)) == entry.entry_id:
        add()


def release_shared_entities(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Hand the shared entities to another entry after this one has unloaded."""
    callbacks = hass.data.get(_KEY, {})
    was_owner = next(iter(callbacks), None) == entry.entry_id
    callbacks.pop(entry.entry_id, None)
    if was_owner and callbacks:
        for add in next(iter(callbacks.values())):
            add()
