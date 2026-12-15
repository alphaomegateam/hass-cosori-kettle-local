"""Numbers: MyBrew temperature and hold time."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cosori_kettle.data import MAX_HOLD_MINUTES, MAX_TEMP_F, MIN_HOLD_MINUTES, MIN_TEMP_F
from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import UnitOfTemperature, UnitOfTime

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
    async_add_entities([MyBrewTemperature(coordinator, "mybrew_temperature"), HoldTime(coordinator, "hold_time")])


class MyBrewTemperature(KettleEntity, NumberEntity):
    """The custom (MyBrew) temperature. Setting it does not start heating."""

    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.FAHRENHEIT
    _attr_native_min_value = MIN_TEMP_F
    _attr_native_max_value = MAX_TEMP_F
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    @property
    def native_value(self) -> int | None:
        return self.coordinator.data.mybrew_temp

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_command(self.coordinator.kettle.set_mybrew_temp(round(value)))


class HoldTime(KettleEntity, NumberEntity):
    """How long Hold Temp keeps the water warm.

    Used when the Hold switch is turned on, and sent to the kettle as the default
    hold time for the Always Hold Temp setting.
    """

    _attr_device_class = NumberDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_native_min_value = MIN_HOLD_MINUTES
    _attr_native_max_value = MAX_HOLD_MINUTES
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:timer-sand"

    @property
    def native_value(self) -> int:
        return self.coordinator.hold_minutes

    async def async_set_native_value(self, value: float) -> None:
        coordinator = self.coordinator
        kettle = coordinator.kettle
        coordinator.hold_minutes = round(value)
        if kettle.data.always_hold is not None:
            await coordinator.async_command(kettle.set_always_hold(kettle.data.always_hold, coordinator.hold_minutes))
        if kettle.data.hold_active:
            await coordinator.async_command(kettle.set_hold(True, coordinator.hold_minutes))
        await coordinator.async_save_settings()
        self.async_write_ha_state()
