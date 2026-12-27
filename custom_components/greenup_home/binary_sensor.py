"""Binary sensors for Legrand Green'up Home."""

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import Charger
from .const import CHARGING_STATUSES
from .coordinator import GreenupConfigEntry
from .entity import GreenupEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class GreenupBinarySensorDescription(BinarySensorEntityDescription):
    """Describe a binary sensor."""

    value_fn: Callable[[Charger], bool | None]
    available_when_unreachable: bool = False


BINARY_SENSORS = (
    GreenupBinarySensorDescription(
        key="charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=lambda charger: (
            None if charger.status is None else charger.status in CHARGING_STATUSES
        ),
    ),
    GreenupBinarySensorDescription(
        key="reachable",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda charger: charger.reachable,
        available_when_unreachable=True,
    ),
    GreenupBinarySensorDescription(
        key="tic_link",
        translation_key="tic_link",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda charger: charger.raw.get("tic_link_state"),
    ),
    GreenupBinarySensorDescription(
        key="rs485_link",
        translation_key="rs485_link",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda charger: charger.raw.get("rs485_link_state"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GreenupConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    async_add_entities(
        GreenupBinarySensor(entry.runtime_data, charger_id, description)
        for charger_id in entry.runtime_data.data
        for description in BINARY_SENSORS
    )


class GreenupBinarySensor(GreenupEntity, BinarySensorEntity):
    """A binary sensor of a charging station."""

    entity_description: GreenupBinarySensorDescription

    @property
    def available(self) -> bool:
        """Return whether the value can be trusted."""
        if self.entity_description.available_when_unreachable:
            return self.coordinator.last_update_success and self.charger is not None
        return super().available

    @property
    def is_on(self) -> bool | None:
        """Return the value."""
        charger = self.charger
        return None if charger is None else self.entity_description.value_fn(charger)
