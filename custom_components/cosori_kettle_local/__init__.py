"""The Cosori Kettle integration."""

from __future__ import annotations

import logging

from cosori_kettle import CosoriKettle
from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import BluetoothCallbackMatcher, BluetoothScanningMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import CONF_KEY, DOMAIN
from .coordinator import KettleCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.NUMBER, Platform.SENSOR, Platform.SWITCH]

type CosoriKettleConfigEntry = ConfigEntry[KettleCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: CosoriKettleConfigEntry) -> bool:
    """Set up the kettle from a config entry."""
    address: str = entry.data[CONF_ADDRESS].upper()
    ble_device = bluetooth.async_ble_device_from_address(hass, address, connectable=True)
    if ble_device is None:
        raise ConfigEntryNotReady(f"Could not find the kettle at {address}. Is a Bluetooth proxy in range?")

    coordinator = KettleCoordinator(hass, entry, CosoriKettle(ble_device, entry.data[CONF_KEY]))
    entry.runtime_data = coordinator
    await coordinator.async_load_settings()

    entry.async_on_unload(
        bluetooth.async_register_callback(
            hass,
            coordinator.handle_bluetooth_event,
            BluetoothCallbackMatcher(address=address, connectable=True),
            BluetoothScanningMode.PASSIVE,
        )
    )
    # The first connection can take a while; do not hold up Home Assistant's startup for it.
    # Until it succeeds the entities are unavailable, and the coordinator keeps retrying.
    entry.async_create_background_task(hass, coordinator.async_refresh(), name=f"{DOMAIN} first refresh {entry.title}")
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CosoriKettleConfigEntry) -> bool:
    """Unload a config entry and close the connection."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.async_shutdown()
    return unload_ok
