"""Diagnostics."""

from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from homeassistant.components.diagnostics import async_redact_data

from .const import CONF_KEY

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from . import CosoriKettleConfigEntry


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: CosoriKettleConfigEntry) -> dict[str, Any]:
    coordinator = entry.runtime_data
    data = asdict(coordinator.kettle.data)
    data["raw_status"] = data["raw_status"].hex()
    return {
        "entry": async_redact_data(dict(entry.data), {CONF_KEY}),
        "connected": coordinator.kettle.is_connected,
        "hold_minutes": coordinator.hold_minutes,
        "data": data,
        "state": coordinator.kettle.data.state,
    }
