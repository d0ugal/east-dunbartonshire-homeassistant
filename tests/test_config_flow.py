"""Tests for the config flow."""

from __future__ import annotations

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.east_dunbartonshire.const import DOMAIN
from custom_components.east_dunbartonshire.coordinator import EAST_DUNBARTONSHIRE_UPRN_URL

from .conftest import Council

ADDRESSES = [
    {
        "uprn": "1000000001",
        "addressLine1": "1 Private Road",
        "town": "Bearsden",
        "postcode": "G61 1AA",
    },
    {"uprn": "1000000002", "addressLine1": "2 Private Road", "town": "Bearsden"},
]


async def _search(hass: HomeAssistant, flow_id: str | None = None):
    if flow_id is None:
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "address"
        assert result["errors"] == {}
        flow_id = result["flow_id"]
    return await hass.config_entries.flow.async_configure(flow_id, {"address": "private road"})


@pytest.mark.parametrize(("name", "title"), [("Cottage ", "Cottage"), (" ", "Home")])
async def test_adding_a_property(
    hass: HomeAssistant,
    council: Council,
    aioclient_mock: AiohttpClientMocker,
    name: str,
    title: str,
) -> None:
    aioclient_mock.get(EAST_DUNBARTONSHIRE_UPRN_URL, json=ADDRESSES)

    result = await _search(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "select_uprn"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"uprn": "1000000001", "name": name}
    )
    await hass.async_block_till_done(wait_background_tasks=True)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    # Named by the user, never after the address, which would end up in entity IDs.
    assert result["title"] == title
    assert result["data"] == {
        "uprn": "1000000001",
        "address": "1 Private Road, Bearsden, G61 1AA",
    }
    assert result["result"].unique_id == "1000000001"


@pytest.mark.parametrize(
    ("response", "error"),
    [
        ({"json": []}, "no_results"),
        ({"status": 500}, "cannot_connect"),
        ({"exc": TimeoutError()}, "cannot_connect"),
    ],
)
async def test_search_problems_can_be_corrected(
    hass: HomeAssistant,
    council: Council,
    aioclient_mock: AiohttpClientMocker,
    response: dict,
    error: str,
) -> None:
    aioclient_mock.get(EAST_DUNBARTONSHIRE_UPRN_URL, **response)
    result = await _search(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}

    aioclient_mock.clear_requests()
    aioclient_mock.get(EAST_DUNBARTONSHIRE_UPRN_URL, json=ADDRESSES)
    result = await _search(hass, result["flow_id"])
    assert result["step_id"] == "select_uprn"


async def test_a_property_can_only_be_added_once(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    entry.add_to_hass(hass)
    aioclient_mock.get(EAST_DUNBARTONSHIRE_UPRN_URL, json=ADDRESSES)
    result = await _search(hass)

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"uprn": "1000000001", "name": "Home"}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
