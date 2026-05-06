"""Sensor platform for E-Flux."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfEnergy, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, ENTRY_COORDINATOR
from .coordinator import EFluxCoordinator


# --------------------------------------------------------------------------- #
# Sensor description                                                           #
# --------------------------------------------------------------------------- #

@dataclass(frozen=True, kw_only=True)
class EFluxSensorEntityDescription(SensorEntityDescription):
    """Extends the standard description with an E-Flux value extractor."""

    value_fn: Callable[[dict[str, Any]], Any]


# --------------------------------------------------------------------------- #
# Static sensor definitions                                                    #
# --------------------------------------------------------------------------- #

ACCOUNT_SENSORS: tuple[EFluxSensorEntityDescription, ...] = (
    EFluxSensorEntityDescription(
        key="account_name",
        name="Organisation Name",
        icon="mdi:office-building",
        value_fn=lambda data: (
            data["account"].get("name")
            or data["account"].get("organisation", {}).get("name")
        ),
    ),
    EFluxSensorEntityDescription(
        key="total_locations",
        name="Total Charge Locations",
        icon="mdi:map-marker-multiple",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: len(data["locations"]),
    ),
    EFluxSensorEntityDescription(
        key="total_charge_points",
        name="Total Charge Points",
        icon="mdi:ev-station",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: len(data["charge_points"]),
    ),
    EFluxSensorEntityDescription(
        key="charge_points_available",
        name="Charge Points Available",
        icon="mdi:ev-plug-type2",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: sum(
            1
            for cp in data["charge_points"]
            if (cp.get("status") or cp.get("state") or "").lower()
            in ("available", "free", "idle")
        ),
    ),
    EFluxSensorEntityDescription(
        key="charge_points_charging",
        name="Charge Points In Use",
        icon="mdi:lightning-bolt",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: sum(
            1
            for cp in data["charge_points"]
            if (cp.get("status") or cp.get("state") or "").lower()
            in ("charging", "occupied", "in_use")
        ),
    ),
)

SESSION_SENSORS: tuple[EFluxSensorEntityDescription, ...] = (
    EFluxSensorEntityDescription(
        key="last_session_energy",
        name="Last Session Energy",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:flash",
        value_fn=lambda data: _session_value(
            data, "energy", "kwh", "energyKwh", "kwhDelivered"
        ),
    ),
    EFluxSensorEntityDescription(
        key="last_session_duration",
        name="Last Session Duration",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        icon="mdi:timer-outline",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _session_value(
            data, "duration", "durationMinutes", "duration_minutes"
        ),
    ),
    EFluxSensorEntityDescription(
        key="last_session_cost",
        name="Last Session Cost",
        native_unit_of_measurement="EUR",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:currency-eur",
        value_fn=lambda data: _session_value(
            data, "cost", "totalCost", "total_cost", "amount"
        ),
    ),
    EFluxSensorEntityDescription(
        key="last_session_location",
        name="Last Session Location",
        icon="mdi:map-marker",
        value_fn=lambda data: _session_value(
            data, "locationName", "location_name", "location"
        ),
    ),
    EFluxSensorEntityDescription(
        key="last_session_start",
        name="Last Session Start",
        device_class=SensorDeviceClass.TIMESTAMP,
        icon="mdi:clock-start",
        value_fn=lambda data: _parse_dt(
            _session_value(data, "startTime", "start_time", "start")
        ),
    ),
)

STATISTICS_SENSORS: tuple[EFluxSensorEntityDescription, ...] = (
    EFluxSensorEntityDescription(
        key="stats_total_sessions",
        name="Total Sessions",
        icon="mdi:counter",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data["statistics"].get(
            "totalSessions", data["statistics"].get("total_sessions")
        ),
    ),
    EFluxSensorEntityDescription(
        key="stats_total_energy",
        name="Total Energy Delivered",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data["statistics"].get(
            "totalEnergy", data["statistics"].get("total_energy", data["statistics"].get("kwh"))
        ),
    ),
    EFluxSensorEntityDescription(
        key="stats_total_cost",
        name="Total Revenue",
        native_unit_of_measurement="EUR",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:cash-multiple",
        value_fn=lambda data: data["statistics"].get(
            "totalRevenue",
            data["statistics"].get("total_revenue", data["statistics"].get("revenue")),
        ),
    ),
)

ALL_SENSOR_DESCRIPTIONS: tuple[EFluxSensorEntityDescription, ...] = (
    *ACCOUNT_SENSORS,
    *SESSION_SENSORS,
    *STATISTICS_SENSORS,
)


# --------------------------------------------------------------------------- #
# Helper functions                                                             #
# --------------------------------------------------------------------------- #

def _session_value(data: dict[str, Any], *keys: str) -> Any:
    """Extract a value from the latest session using multiple candidate keys."""
    session: dict | None = data.get("latest_session")
    if not session:
        return None
    for key in keys:
        if key in session:
            return session[key]
    return None


def _parse_dt(value: Any):
    """Try to parse an ISO datetime string; return as-is if already a datetime."""
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value
    try:
        from datetime import datetime, timezone
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError):
        return None


# --------------------------------------------------------------------------- #
# Platform setup                                                               #
# --------------------------------------------------------------------------- #

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up E-Flux sensors from a config entry."""
    coordinator: EFluxCoordinator = hass.data[DOMAIN][entry.entry_id][ENTRY_COORDINATOR]

    async_add_entities(
        EFluxSensor(coordinator, entry, description)
        for description in ALL_SENSOR_DESCRIPTIONS
    )


# --------------------------------------------------------------------------- #
# Sensor entity                                                                #
# --------------------------------------------------------------------------- #

class EFluxSensor(CoordinatorEntity[EFluxCoordinator], SensorEntity):
    """An individual E-Flux sensor entity."""

    entity_description: EFluxSensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: EFluxCoordinator,
        entry: ConfigEntry,
        description: EFluxSensorEntityDescription,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
            "manufacturer": "E-Flux",
            "model": "E-Flux Dashboard",
            "configuration_url": "https://dashboard.e-flux.io",
        }

    @property
    def native_value(self) -> Any:
        """Return the sensor value extracted from the coordinator data."""
        if self.coordinator.data is None:
            return None
        try:
            return self.entity_description.value_fn(self.coordinator.data)
        except (KeyError, TypeError, AttributeError):
            return None
