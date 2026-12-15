"""Constants for the Cosori Kettle integration."""

from typing import Final

DOMAIN: Final = "cosori_kettle_local"
MANUFACTURER: Final = "Cosori"
MODEL: Final = "CS108-NK"

#: How often to request a full status. The kettle also pushes changes.
UPDATE_INTERVAL_SECONDS: Final = 60
SHUTDOWN_TIMEOUT: Final = 10
STORAGE_VERSION: Final = 1

CONF_KEY: Final = "key"
