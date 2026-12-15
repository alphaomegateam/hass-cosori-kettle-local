"""Base entity."""

from __future__ import annotations

from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import KettleCoordinator


class KettleEntity(CoordinatorEntity[KettleCoordinator]):
    """An entity of the kettle device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: KettleCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.address}_{key}"
        self._attr_device_info = coordinator.device_info
