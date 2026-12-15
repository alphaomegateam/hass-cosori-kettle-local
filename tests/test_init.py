"""Setup, entities and commands."""

from __future__ import annotations

from cosori_kettle import BrewMode, InvalidKeyError
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.core import HomeAssistant

from .conftest import inject_bluetooth_service_info, service_info


async def setup(hass: HomeAssistant, config_entry, mock_kettle) -> None:
    inject_bluetooth_service_info(hass, service_info())
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()


async def test_setup_and_states(hass: HomeAssistant, config_entry, mock_kettle) -> None:
    await setup(hass, config_entry, mock_kettle)
    assert config_entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.cosori_kettle_water_temperature").state == "134"
    assert hass.states.get("sensor.cosori_kettle_target_temperature").state == "165"
    assert hass.states.get("sensor.cosori_kettle_state").state == "idle"
    assert hass.states.get("binary_sensor.cosori_kettle_on_base").state == "on"
    assert hass.states.get("binary_sensor.cosori_kettle_heating").state == "off"
    assert hass.states.get("number.cosori_kettle_mybrew_temperature").state == "165"
    assert hass.states.get("number.cosori_kettle_hold_time").state == "5"
    assert hass.states.get("button.cosori_kettle_green_tea").name == "Cosori Kettle Green Tea (180 °F)"
    assert hass.states.get("button.cosori_kettle_mybrew_start").name == "Cosori Kettle MyBrew start"


async def test_not_found(hass: HomeAssistant, config_entry, mock_kettle) -> None:
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_buttons(hass: HomeAssistant, config_entry, mock_kettle) -> None:
    await setup(hass, config_entry, mock_kettle)
    for entity, mode in (
        ("button.cosori_kettle_green_tea", BrewMode.GREEN),
        ("button.cosori_kettle_oolong", BrewMode.OOLONG),
        ("button.cosori_kettle_coffee", BrewMode.COFFEE),
        ("button.cosori_kettle_boil", BrewMode.BOIL),
    ):
        await hass.services.async_call("button", "press", {"entity_id": entity}, blocking=True)
        mock_kettle.start.assert_awaited_with(mode)
    await hass.services.async_call("button", "press", {"entity_id": "button.cosori_kettle_mybrew_start"}, blocking=True)
    mock_kettle.start_mybrew.assert_awaited_once()
    await hass.services.async_call("button", "press", {"entity_id": "button.cosori_kettle_stop"}, blocking=True)
    mock_kettle.stop.assert_awaited_once()


async def test_numbers_and_switches(hass: HomeAssistant, config_entry, mock_kettle) -> None:
    await setup(hass, config_entry, mock_kettle)
    await hass.services.async_call(
        "number", "set_value", {"entity_id": "number.cosori_kettle_mybrew_temperature", "value": 172}, blocking=True
    )
    mock_kettle.set_mybrew_temp.assert_awaited_with(172)

    await hass.services.async_call(
        "number", "set_value", {"entity_id": "number.cosori_kettle_hold_time", "value": 20}, blocking=True
    )
    assert hass.states.get("number.cosori_kettle_hold_time").state == "20"

    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.cosori_kettle_hold_temperature"}, blocking=True
    )
    mock_kettle.set_hold.assert_awaited_with(True, 20)

    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.cosori_kettle_always_hold_temperature"}, blocking=True
    )
    mock_kettle.set_always_hold.assert_awaited_with(True, 20)
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.cosori_kettle_maintain_hold_off_base"}, blocking=True
    )
    mock_kettle.set_maintain_hold.assert_awaited_with(False)
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.cosori_kettle_ready_alert"}, blocking=True
    )
    mock_kettle.set_alert.assert_awaited_with(True)


async def test_push_update(hass: HomeAssistant, config_entry, mock_kettle) -> None:
    await setup(hass, config_entry, mock_kettle)
    callback = mock_kettle.register_callback.call_args[0][0]
    mock_kettle.data.update(heat_state=1, mode=5, current_temp=150, hold_active=True)
    callback(mock_kettle.data)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.cosori_kettle_water_temperature").state == "150"
    assert hass.states.get("sensor.cosori_kettle_mode").state == "mybrew"
    assert hass.states.get("switch.cosori_kettle_hold_temperature").state == "on"


async def test_rejected_key_starts_reauth(hass: HomeAssistant, config_entry, mock_kettle) -> None:
    mock_kettle.update.side_effect = InvalidKeyError("rejected")
    await setup(hass, config_entry, mock_kettle)
    flows = hass.config_entries.flow.async_progress()
    assert any(f["context"]["source"] == SOURCE_REAUTH for f in flows)


async def test_unload(hass: HomeAssistant, config_entry, mock_kettle) -> None:
    await setup(hass, config_entry, mock_kettle)
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    mock_kettle.disconnect.assert_awaited()
