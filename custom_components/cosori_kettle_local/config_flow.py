"""Config flow: find the kettle and pair it with a new key."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from bleak.exc import BleakError
from cosori_kettle import MANUFACTURER_ID, CommandError, CosoriKettle, PairingError, generate_key
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_ble_device_from_address,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ADDRESS, CONF_NAME

from .const import CONF_KEY, DOMAIN

_LOGGER = logging.getLogger(__name__)

DEFAULT_NAME = "Cosori Kettle"


def _is_kettle(info: BluetoothServiceInfoBleak) -> bool:
    # Passive proxies do not get the name (it is in the scan response); the manufacturer data is always there.
    data = info.manufacturer_data.get(MANUFACTURER_ID)
    return (data is not None and data[:2] == b"\x01\xfe") or (info.name or "").startswith("Cosori Gooseneck")


class CosoriKettleConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a Cosori kettle."""

    VERSION = 1

    def __init__(self) -> None:
        self._address: str | None = None
        self._name: str = DEFAULT_NAME
        self._discovered: dict[str, str] = {}

    async def async_step_bluetooth(self, discovery_info: BluetoothServiceInfoBleak) -> ConfigFlowResult:
        """A kettle was discovered by Bluetooth."""
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        if not _is_kettle(discovery_info):
            return self.async_abort(reason="not_supported")
        self._address = discovery_info.address
        self.context["title_placeholders"] = {"name": DEFAULT_NAME}
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._name = user_input[CONF_NAME]
            return await self.async_step_pair()
        return self.async_show_form(
            step_id="bluetooth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_NAME, default=DEFAULT_NAME): str}),
            description_placeholders={"address": self._address or ""},
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Pick a kettle from the ones Home Assistant can see."""
        if user_input is not None:
            self._address = user_input[CONF_ADDRESS]
            self._name = user_input[CONF_NAME]
            await self.async_set_unique_id(self._address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            return await self.async_step_pair()

        current = self._async_current_ids(include_ignore=False)
        for info in async_discovered_service_info(self.hass, connectable=True):
            if info.address not in current and _is_kettle(info):
                name = info.name if info.name and info.name != info.address else DEFAULT_NAME
                self._discovered[info.address] = f"{name} ({info.address})"
        if not self._discovered:
            return self.async_abort(reason="no_devices_found")
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): vol.In(self._discovered),
                    vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
                }
            ),
        )

    async def async_step_pair(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Tell the user to power-cycle the base, then bind a new key."""
        errors: dict[str, str] = {}
        if user_input is not None:
            key = generate_key()
            error = await self._async_pair(key)
            if error is None:
                if self.source == "reauth":
                    return self.async_update_reload_and_abort(self._get_reauth_entry(), data_updates={CONF_KEY: key})
                return self.async_create_entry(title=self._name, data={CONF_ADDRESS: self._address, CONF_KEY: key})
            errors["base"] = error
        return self.async_show_form(step_id="pair", errors=errors)

    async def _async_pair(self, key: str) -> str | None:
        """Bind ``key``. Return an error key, or None when it worked."""
        assert self._address is not None
        ble_device = async_ble_device_from_address(self.hass, self._address, connectable=True)
        if ble_device is None:
            return "not_found"
        kettle = CosoriKettle(ble_device, key)
        try:
            await kettle.pair()
            await kettle.update()
        except PairingError:
            return "not_in_pairing_mode"
        except (BleakError, CommandError, TimeoutError) as err:
            _LOGGER.debug("Pairing failed: %s", err)
            return "cannot_connect"
        finally:
            await kettle.disconnect()
        return None

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """The key stopped working: pair again."""
        self._address = entry_data[CONF_ADDRESS]
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return await self.async_step_pair()
        return self.async_show_form(step_id="reauth_confirm")
