"""Read-only kettle sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from cosori_kettle import BrewMode, KettleData, KettleState
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfTemperature

from .entity import KettleEntity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from . import CosoriKettleConfigEntry

PARALLEL_UPDATES = 0


def _mode(data: KettleData) -> str | None:
    mode = data.brew_mode
    return None if mode is None or mode is BrewMode.NONE else mode.name.lower()


@dataclass(frozen=True, kw_only=True)
class KettleSensorDescription(SensorEntityDescription):
    value_fn: Callable[[KettleData], str | int | None]


SENSORS = (
    KettleSensorDescription(
        key="current_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.FAHRENHEIT,
        value_fn=lambda d: d.current_temp,
    ),
    KettleSensorDescription(
        key="target_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.FAHRENHEIT,
        value_fn=lambda d: d.target_temp,
    ),
    KettleSensorDescription(
        key="state",
        device_class=SensorDeviceClass.ENUM,
        options=[s.value for s in KettleState],
        value_fn=lambda d: d.state.value,
    ),
    KettleSensorDescription(
        key="mode",
        device_class=SensorDeviceClass.ENUM,
        options=[m.name.lower() for m in BrewMode if m is not BrewMode.NONE],
        value_fn=_mode,
    ),
    KettleSensorDescription(
        key="default_hold_time",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement="min",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: None if d.hold_seconds is None else d.hold_seconds // 60,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: CosoriKettleConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(KettleSensor(coordinator, description) for description in SENSORS)


class KettleSensor(KettleEntity, SensorEntity):
    entity_description: KettleSensorDescription

    def __init__(self, coordinator, description: KettleSensorDescription) -> None:
        self.entity_description = description
        super().__init__(coordinator, description.key)

    @property
    def native_value(self) -> str | int | None:
        return self.entity_description.value_fn(self.coordinator.data)
