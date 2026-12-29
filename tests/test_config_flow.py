"""Unit tests for the config flow."""

import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from custom_components.east_dunbartonshire.config_flow import ConfigFlow


@pytest.mark.parametrize(("name", "title"), [("Cottage ", "Cottage"), (" ", "Home")])
def test_entry_is_named_by_the_user_not_the_address(name, title):
    flow = ConfigFlow()
    flow._property_options = {"1": "1 Main Street, Bearsden, G61 1AA"}
    flow.async_set_unique_id = AsyncMock()
    flow._abort_if_unique_id_configured = Mock()
    flow.async_create_entry = Mock()

    asyncio.run(flow.async_step_select_uprn({"uprn": "1", "name": name}))

    assert flow.async_create_entry.call_args.kwargs["title"] == title
