"""Coordinator: owns the kettle connection and its state."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from bleak.exc import BleakError
from cosori_kettle import CommandError, CosoriKettle, InvalidKeyError, KettleData
from cosori_kettle.data import DEFAULT_HOLD_MINUTES
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, MANUFACTURER, MODEL, STORAGE_VERSION, UPDATE_INTERVAL_SECONDS

if TYPE_CHECKING:
    from collections.abc import Awaitable

    from home_assistant_bluetooth import BluetoothServiceInfoBleak
    from homeassistant.components.bluetooth import BluetoothChange
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

#: Settings the kettle does not report back; we remember what we last wrote.
STORED_SETTINGS = ("always_hold", "maintain_hold", "alert", "hold_minutes")


class KettleCoordinator(DataUpdateCoordinator[KettleData]):
    """Keep one connection to the kettle and push its state to the entities."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, kettle: CosoriKettle) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}-{entry.unique_id}",
            update_interval=timedelta(seconds=UPDATE_INTERVAL_SECONDS),
            always_update=False,
        )
        self.kettle = kettle
        self.data = kettle.data
        self.address = kettle.device.address
        self.device_name = entry.title
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self.hold_minutes: int = DEFAULT_HOLD_MINUTES
        self._unregister = kettle.register_callback(self._handle_kettle_update)

    async def async_load_settings(self) -> None:
        """Restore the settings the kettle does not report."""
        stored = await self._store.async_load() or {}
        self.hold_minutes = int(stored.get("hold_minutes", DEFAULT_HOLD_MINUTES))
        self.kettle.data.update(**{k: stored[k] for k in ("always_hold", "maintain_hold", "alert") if k in stored})

    async def _async_update_data(self) -> KettleData:
        try:
            await self.kettle.update()
        except InvalidKeyError as err:
            # Someone paired the kettle again (for example in the VeSync app).
            raise ConfigEntryAuthFailed("The kettle rejected the key; pair it again") from err
        except (BleakError, CommandError, TimeoutError) as err:
            raise UpdateFailed(f"Could not reach the kettle: {err}") from err
        if self.kettle.data.hold_seconds and not self.kettle.data.hold_active:
            # The status carries the default hold time; use it until the user sets one.
            self.hold_minutes = max(1, self.kettle.data.hold_seconds // 60)
        return self.kettle.data

    async def async_save_settings(self) -> None:
        data = self.kettle.data
        await self._store.async_save(
            {
                "always_hold": data.always_hold,
                "maintain_hold": data.maintain_hold,
                "alert": data.alert,
                "hold_minutes": self.hold_minutes,
            }
        )

    async def async_command(self, command: Awaitable[Any]) -> None:
        """Run a kettle command and turn failures into a Home Assistant error."""
        try:
            await command
        except (BleakError, CommandError, TimeoutError) as err:
            raise HomeAssistantError(f"Kettle command failed: {err}") from err
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
        self.async_set_updated_data(self.kettle.data)

    @callback
    def _handle_kettle_update(self, data: KettleData) -> None:
        self.async_set_updated_data(data)

    @callback
    def handle_bluetooth_event(self, service_info: BluetoothServiceInfoBleak, _change: BluetoothChange) -> None:
        """Use the latest BLEDevice, so reconnects go through the best adapter or proxy."""
        self.kettle.set_ble_device(service_info.device)

    async def async_shutdown(self) -> None:
        self._unregister()
        await super().async_shutdown()
        await self.kettle.disconnect()

    @property
    def device_info(self) -> DeviceInfo:
        data = self.kettle.data
        return DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, self.address)},
            identifiers={(DOMAIN, self.address)},
            name=self.device_name,
            manufacturer=MANUFACTURER,
            model=MODEL,
            hw_version=data.hardware_version,
            sw_version=data.software_version,
        )
