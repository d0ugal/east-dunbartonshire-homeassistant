"""Config flow for the East Dunbartonshire integration."""

from __future__ import annotations

import logging
from typing import Any

import probatio
from aiohttp import ClientError
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_NAME, UnitOfLength
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
)

from .bins import format_address, search_properties
from .const import (
    CONF_ADDRESS,
    CONF_RADIUS,
    CONF_UPRN,
    DEFAULT_NAME,
    DEFAULT_RADIUS_M,
    DOMAIN,
)
from .errors import describe_error

_LOGGER = logging.getLogger(__name__)

_ADDRESS_SCHEMA = probatio.Schema({probatio.Required(CONF_ADDRESS): TextSelector()})
_OPTIONS_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_RADIUS, default=DEFAULT_RADIUS_M): NumberSelector(
            NumberSelectorConfig(
                min=100, max=5000, step=100, unit_of_measurement=UnitOfLength.METERS
            )
        )
    }
)


class EastDunbartonshireConfigFlow(ConfigFlow, domain=DOMAIN):
    """Finds the user's property, and asks what to call it."""

    VERSION = 1

    def __init__(self) -> None:
        """Start without any search results."""
        self._properties: dict[str, str] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> EastDunbartonshireOptionsFlow:
        """Return the flow for changing settings."""
        return EastDunbartonshireOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Add a property."""
        return await self.async_step_address()

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the property, for example after moving house."""
        return await self.async_step_address()

    async def async_step_address(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Search for the property."""
        errors: dict[str, str] = {}
        if user_input is not None:
            error = await self._async_search(user_input[CONF_ADDRESS])
            if error is None:
                if self.source == SOURCE_RECONFIGURE:
                    return await self.async_step_select_new_uprn()
                return await self.async_step_select_uprn()
            errors["base"] = error

        return self.async_show_form(
            step_id="address",
            data_schema=self.add_suggested_values_to_schema(_ADDRESS_SCHEMA, user_input),
            errors=errors,
        )

    async def _async_search(self, address: str) -> str | None:
        """Look for properties, and return an error key if there are none to show."""
        session = async_get_clientsession(self.hass)
        try:
            found = await search_properties(session, address)
            self._properties = {item["uprn"]: format_address(item) for item in found}
        except (ClientError, TimeoutError) as err:
            # Not the error's message, which can contain the address.
            _LOGGER.error("Error looking up address: %s", describe_error(err))
            return "cannot_connect"
        except (KeyError, TypeError, ValueError) as err:
            _LOGGER.error("Unexpected address search results: %s", describe_error(err))
            return "unknown"
        return None if self._properties else "no_results"

    async def async_step_select_uprn(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose from the results, and name the property."""
        if user_input is not None:
            uprn = user_input[CONF_UPRN]
            await self.async_set_unique_id(uprn)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=user_input[CONF_NAME].strip() or DEFAULT_NAME,
                data={CONF_UPRN: uprn, CONF_ADDRESS: self._properties[uprn]},
            )

        return self.async_show_form(
            step_id="select_uprn",
            data_schema=probatio.Schema(
                {
                    probatio.Required(CONF_UPRN): self._property_selector(),
                    probatio.Required(CONF_NAME, default=DEFAULT_NAME): TextSelector(),
                }
            ),
        )

    async def async_step_select_new_uprn(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the property to change to."""
        if user_input is not None:
            uprn = user_input[CONF_UPRN]
            entry = self._get_reconfigure_entry()
            if uprn != entry.unique_id:
                await self.async_set_unique_id(uprn)
                self._abort_if_unique_id_configured()
            return self.async_update_reload_and_abort(
                entry,
                unique_id=uprn,
                data={CONF_UPRN: uprn, CONF_ADDRESS: self._properties[uprn]},
            )

        return self.async_show_form(
            step_id="select_new_uprn",
            data_schema=probatio.Schema({probatio.Required(CONF_UPRN): self._property_selector()}),
        )

    def _property_selector(self) -> SelectSelector:
        return SelectSelector(
            SelectSelectorConfig(
                options=[
                    SelectOptionDict(value=uprn, label=address)
                    for uprn, address in self._properties.items()
                ]
            )
        )


class EastDunbartonshireOptionsFlow(OptionsFlowWithReload):
    """Changes how far to look for planning applications."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the radius."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                _OPTIONS_SCHEMA, self.config_entry.options
            ),
        )
