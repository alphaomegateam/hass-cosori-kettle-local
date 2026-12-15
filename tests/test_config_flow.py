"""Config flow."""

from __future__ import annotations

from cosori_kettle import PairingError
from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.cosori_kettle_local.const import CONF_KEY, DOMAIN

from .conftest import ADDRESS, KEY, inject_bluetooth_service_info, service_info


async def test_user_flow_pairs(hass: HomeAssistant, mock_kettle) -> None:
    inject_bluetooth_service_info(hass, service_info())
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS: ADDRESS, CONF_NAME: "Kitchen kettle"}
    )
    assert result["step_id"] == "pair"

    # First try: the kettle is not in pairing mode.
    mock_kettle.pair.side_effect = PairingError("refused")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {"base": "not_in_pairing_mode"}

    mock_kettle.pair.side_effect = None
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Kitchen kettle"
    assert result["data"][CONF_ADDRESS] == ADDRESS
    assert len(result["data"][CONF_KEY]) == 32
    mock_kettle.disconnect.assert_awaited()


async def test_user_flow_no_devices(hass: HomeAssistant, mock_kettle) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_devices_found"


async def test_bluetooth_discovery(hass: HomeAssistant, mock_kettle) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=service_info()
    )
    assert result["step_id"] == "bluetooth_confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_NAME: "Cosori Kettle"})
    assert result["step_id"] == "pair"


async def test_reauth(hass: HomeAssistant, config_entry, mock_kettle) -> None:
    inject_bluetooth_service_info(hass, service_info())
    config_entry.add_to_hass(hass)
    result = await config_entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["step_id"] == "pair"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert config_entry.data[CONF_KEY] != KEY


async def test_user_flow_without_name(hass: HomeAssistant, mock_kettle) -> None:
    """A passive proxy gives no name; the manufacturer data is enough."""
    inject_bluetooth_service_info(hass, service_info(name=ADDRESS))
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["step_id"] == "user"


async def test_bluetooth_not_a_kettle(hass: HomeAssistant, mock_kettle) -> None:
    info = service_info(name="Other")
    info.manufacturer_data.clear()
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=info)
    assert result["reason"] == "not_supported"
