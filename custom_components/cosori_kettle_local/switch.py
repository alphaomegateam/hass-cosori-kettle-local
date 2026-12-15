"""Switches: Hold for the running brew, and the three kettle settings."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from .entity import KettleEntity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from . import CosoriKettleConfigEntry

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant, entry: CosoriKettleConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            HoldSwitch(coordinator, "hold"),
            AlwaysHoldSwitch(coordinator, "always_hold"),
            MaintainHoldSwitch(coordinator, "maintain_hold"),
            AlertSwitch(coordinator, "alert"),
        ]
    )


class HoldSwitch(KettleEntity, SwitchEntity):
    """Hold Temp for the brew that is running now. The kettle reports this one."""

    _attr_icon = "mdi:thermometer-lines"

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.hold_active

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_command(self.coordinator.kettle.set_hold(True, self.coordinator.hold_minutes))

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_command(self.coordinator.kettle.set_hold(False, self.coordinator.hold_minutes))


class _SettingSwitch(KettleEntity, SwitchEntity):
    """A kettle setting. The kettle does not report it, so this is the last value written."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_assumed_state = True
    _setting: str

    @property
    def is_on(self) -> bool | None:
        return getattr(self.coordinator.data, self._setting)

    async def _set(self, enable: bool) -> None:
        raise NotImplementedError

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)
        await self.coordinator.async_save_settings()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)
        await self.coordinator.async_save_settings()


class AlwaysHoldSwitch(_SettingSwitch):
    _setting = "always_hold"
    _attr_icon = "mdi:thermometer-auto"

    async def _set(self, enable: bool) -> None:
        await self.coordinator.async_command(
            self.coordinator.kettle.set_always_hold(enable, self.coordinator.hold_minutes)
        )


class MaintainHoldSwitch(_SettingSwitch):
    _setting = "maintain_hold"
    _attr_icon = "mdi:kettle-alert-outline"

    async def _set(self, enable: bool) -> None:
        await self.coordinator.async_command(self.coordinator.kettle.set_maintain_hold(enable))


class AlertSwitch(_SettingSwitch):
    _setting = "alert"
    _attr_icon = "mdi:bell-ring-outline"

    async def _set(self, enable: bool) -> None:
        await self.coordinator.async_command(self.coordinator.kettle.set_alert(enable))
