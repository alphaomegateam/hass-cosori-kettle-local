"""Buttons: start a preset, start MyBrew, stop."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from cosori_kettle import BrewMode, CosoriKettle
from homeassistant.components.button import ButtonEntity, ButtonEntityDescription

from .entity import KettleEntity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from . import CosoriKettleConfigEntry

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class KettleButtonDescription(ButtonEntityDescription):
    press_fn: Callable[[CosoriKettle], Awaitable[Any]]
    object_id: str | None = None
    """Entity ID suffix, so the temperature in the name does not end up in the ID."""


BUTTONS = (
    KettleButtonDescription(
        key="start_green", object_id="green_tea", icon="mdi:leaf", press_fn=lambda k: k.start(BrewMode.GREEN)
    ),
    KettleButtonDescription(
        key="start_oolong", object_id="oolong", icon="mdi:tea", press_fn=lambda k: k.start(BrewMode.OOLONG)
    ),
    KettleButtonDescription(
        key="start_coffee", object_id="coffee", icon="mdi:coffee", press_fn=lambda k: k.start(BrewMode.COFFEE)
    ),
    KettleButtonDescription(
        key="start_boil", object_id="boil", icon="mdi:kettle-steam", press_fn=lambda k: k.start(BrewMode.BOIL)
    ),
    KettleButtonDescription(
        key="start_mybrew", object_id="mybrew_start", icon="mdi:thermometer-play", press_fn=lambda k: k.start_mybrew()
    ),
    KettleButtonDescription(key="stop", icon="mdi:stop", press_fn=lambda k: k.stop()),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: CosoriKettleConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(KettleButton(coordinator, description) for description in BUTTONS)


class KettleButton(KettleEntity, ButtonEntity):
    entity_description: KettleButtonDescription

    def __init__(self, coordinator, description: KettleButtonDescription) -> None:
        self.entity_description = description
        super().__init__(coordinator, description.key)

    @property
    def suggested_object_id(self) -> str | None:
        return self.entity_description.object_id or super().suggested_object_id

    async def async_press(self) -> None:
        await self.coordinator.async_command(self.entity_description.press_fn(self.coordinator.kettle))
