"""Fixtures."""

from __future__ import annotations

from collections.abc import Generator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from cosori_kettle import KettleData
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak, async_get_advertisement_callback
from homeassistant.const import CONF_ADDRESS
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cosori_kettle_local.const import CONF_KEY, DOMAIN

ADDRESS = "C2:4C:D7:3A:79:34"
KEY = "0123456789abcdef0123456789abcdef"


def service_info(name: str = "Cosori Gooseneck Kettle") -> BluetoothServiceInfoBleak:
    from bleak.backends.device import BLEDevice
    from bleak.backends.scanner import AdvertisementData

    device = BLEDevice(ADDRESS, name, {})
    adv = AdvertisementData(
        local_name=name,
        manufacturer_data={0x06D0: bytes.fromhex("01fe34793ad74cc2d4030102")},
        service_data={},
        service_uuids=[],
        tx_power=None,
        rssi=-60,
        platform_data=(),
    )
    return BluetoothServiceInfoBleak(
        name=name,
        address=ADDRESS,
        rssi=-60,
        manufacturer_data=adv.manufacturer_data,
        service_data={},
        service_uuids=[],
        source="local",
        device=device,
        advertisement=adv,
        connectable=True,
        time=0,
        tx_power=None,
    )


def inject_bluetooth_service_info(hass, info: BluetoothServiceInfoBleak) -> None:
    """Feed an advertisement to Home Assistant's Bluetooth manager."""
    async_get_advertisement_callback(hass)(info)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load custom_components/."""


@pytest.fixture(autouse=True)
def mock_bluetooth(enable_bluetooth):
    """Use the mocked Bluetooth stack."""


@pytest.fixture(autouse=True)
def fahrenheit(hass):
    """The kettle works in °F; test without unit conversion."""
    from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

    hass.config.units = US_CUSTOMARY_SYSTEM


@pytest.fixture
def config_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN, title="Cosori Kettle", unique_id=ADDRESS, data={CONF_ADDRESS: ADDRESS, CONF_KEY: KEY}
    )


@pytest.fixture
def mock_kettle() -> Generator[AsyncMock]:
    """Replace CosoriKettle in the integration with a mock that keeps real KettleData."""
    kettle = MagicMock()
    for name in (
        "connect",
        "pair",
        "disconnect",
        "update",
        "start",
        "start_mybrew",
        "set_mybrew_temp",
        "stop",
        "set_hold",
        "set_always_hold",
        "set_maintain_hold",
        "set_alert",
    ):
        setattr(kettle, name, AsyncMock())
    cls = MagicMock(return_value=kettle)
    with (
        patch("custom_components.cosori_kettle_local.CosoriKettle", new=cls),
        patch("custom_components.cosori_kettle_local.config_flow.CosoriKettle", new=cls),
    ):
        kettle.data = KettleData(
            heat_state=0,
            mode=0,
            target_temp=165,
            current_temp=134,
            off_base=False,
            mybrew_temp=165,
            hold_seconds=300,
            hardware_version="1.0.00",
            software_version="R0007V0012",
        )
        kettle.is_connected = True
        kettle.device.address = ADDRESS
        kettle.update.return_value = kettle.data
        kettle.register_callback.return_value = lambda: None
        yield kettle
