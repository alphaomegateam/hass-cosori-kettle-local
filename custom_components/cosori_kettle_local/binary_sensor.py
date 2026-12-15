"""Kettle binary sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from cosori_kettle import KettleData
from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)

from .entity import KettleEntity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from . import CosoriKettleConfigEntry

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class KettleBinarySensorDescription(BinarySensorEntityDescription):
    value_fn: Callable[[KettleData], bool | None]


BINARY_SENSORS = (
    KettleBinarySensorDescription(
        key="heating",
        device_class=BinarySensorDeviceClass.HEAT,
        value_fn=lambda d: None if d.heat_state is None else d.heating,
    ),
    KettleBinarySensorDescription(
        key="on_base",
        device_class=BinarySensorDeviceClass.PLUG,
        value_fn=lambda d: None if d.off_base is None else not d.off_base,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: CosoriKettleConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(KettleBinarySensor(coordinator, description) for description in BINARY_SENSORS)


class KettleBinarySensor(KettleEntity, BinarySensorEntity):
    entity_description: KettleBinarySensorDescription

    def __init__(self, coordinator, description: KettleBinarySensorDescription) -> None:
        self.entity_description = description
        super().__init__(coordinator, description.key)

    @property
    def is_on(self) -> bool | None:
        return self.entity_description.value_fn(self.coordinator.data)
