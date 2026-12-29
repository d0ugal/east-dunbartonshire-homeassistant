"""Config flow for the East Dunbartonshire integration."""

from __future__ import annotations

import logging
from typing import Any

import probatio
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_NAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .bins import format_address, search_properties
from .const import CONF_ADDRESS, CONF_UPRN, DEFAULT_NAME, DOMAIN
from .errors import describe_error

_LOGGER = logging.getLogger(__name__)


class EastDunbartonshireConfigFlow(ConfigFlow, domain=DOMAIN):
    """Finds the user's property, and asks what to call it."""

    VERSION = 1

    def __init__(self) -> None:
        """Start without any search results."""
        self._property_options: dict[str, str] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Start with the address search."""
        return await self.async_step_address(user_input)

    async def async_step_address(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Search for the property."""
        errors: dict[str, str] = {}

        if user_input is not None:
            query = user_input[CONF_ADDRESS]
            try:
                session = async_get_clientsession(self.hass)
                results = await search_properties(session, query)
                options = [(item["uprn"], format_address(item)) for item in results]
                if not options:
                    errors["base"] = "no_results"
                else:
                    self._property_options = dict(options)
                    return await self.async_step_select_uprn()
            except Exception as err:
                _LOGGER.error("Error looking up address: %s", describe_error(err))
                errors["base"] = "cannot_connect"

        schema = probatio.Schema(
            {
                probatio.Required(CONF_ADDRESS): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                )
            }
        )
        return self.async_show_form(
            step_id="address",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_select_uprn(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose from the results."""
        if user_input is not None:
            uprn = user_input[CONF_UPRN]
            address = self._property_options[uprn]
            await self.async_set_unique_id(uprn)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=user_input[CONF_NAME].strip() or DEFAULT_NAME,
                data={CONF_UPRN: uprn, CONF_ADDRESS: address},
            )

        options = [
            SelectOptionDict(value=pid, label=name) for pid, name in self._property_options.items()
        ]
        schema = probatio.Schema(
            {
                probatio.Required(CONF_UPRN): SelectSelector(
                    SelectSelectorConfig(
                        options=options,
                        mode=SelectSelectorMode.LIST,
                    )
                ),
                probatio.Required(CONF_NAME, default=DEFAULT_NAME): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                ),
            }
        )
        return self.async_show_form(step_id="select_uprn", data_schema=schema)
