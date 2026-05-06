"""Constants for the E-Flux integration."""

DOMAIN = "e_flux"

CONF_API_KEY = "api_key"

# How often (seconds) to poll the E-Flux API
DEFAULT_SCAN_INTERVAL = 300  # 5 minutes

# Entry keys stored in hass.data[DOMAIN]
ENTRY_API = "api"
ENTRY_COORDINATOR = "coordinator"

# Sensor platform
PLATFORM_SENSOR = "sensor"
