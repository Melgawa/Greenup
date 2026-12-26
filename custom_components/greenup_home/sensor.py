"""Sensors for Legrand Green'up Home."""

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfEnergy, UnitOfPower, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType

from .api import Charger
from .const import CHARGER_STATUSES
from .coordinator import GreenupConfigEntry
from .entity import GreenupEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class GreenupSensorDescription(SensorEntityDescription):
    """Describe a sensor."""

    value_fn: Callable[[Charger], StateType]


SENSORS = (
    GreenupSensorDescription(
        key="status",
        translation_key="status",
        device_class=SensorDeviceClass.ENUM,
        options=list(CHARGER_STATUSES),
        value_fn=lambda charger: charger.status,
    ),
    GreenupSensorDescription(
        key="power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_fn=lambda charger: charger.power,
    ),
    GreenupSensorDescription(
        key="session_energy",
        translation_key="session_energy",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda charger: charger.raw.get("current_total_charge_consumption"),
    ),
    GreenupSensorDescription(
        key="session_duration",
        translation_key="session_duration",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        value_fn=lambda charger: charger.raw.get("current_charge_duration"),
    ),
    GreenupSensorDescription(
        key="error_code",
        translation_key="error_code",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda charger: charger.raw.get("charging_station_error"),
    ),
    GreenupSensorDescription(
        key="status_code",
        translation_key="status_code",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda charger: charger.raw.get("charging_station_status"),
    ),
    GreenupSensorDescription(
        key="wifi_strength",
        translation_key="wifi_strength",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda charger: charger.raw.get("wifi_strength"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GreenupConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    async_add_entities(
        GreenupSensor(entry.runtime_data, charger_id, description)
        for charger_id in entry.runtime_data.data
        for description in SENSORS
    )


class GreenupSensor(GreenupEntity, SensorEntity):
    """A sensor of a charging station."""

    entity_description: GreenupSensorDescription

    @property
    def native_value(self) -> StateType:
        """Return the value."""
        charger = self.charger
        return None if charger is None else self.entity_description.value_fn(charger)
