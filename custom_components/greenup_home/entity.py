"""Base entity for Legrand Green'up Home."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import Charger
from .const import DOMAIN
from .coordinator import GreenupCoordinator


class GreenupEntity(CoordinatorEntity[GreenupCoordinator]):
    """A value of one charging station."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: GreenupCoordinator,
        charger_id: str,
        description: EntityDescription,
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self._charger_id = charger_id
        charger = coordinator.data[charger_id]
        firmware = charger.raw.get("firmware_revision")
        hardware = charger.raw.get("hardware_version")
        self._attr_unique_id = f"{charger_id}-{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, charger_id)},
            manufacturer="Legrand",
            model="Green'up Home",
            name=charger.name,
            sw_version=None if firmware is None else str(firmware),
            hw_version=None if hardware is None else str(hardware),
        )

    @property
    def charger(self) -> Charger | None:
        """Return the charging station, None once removed from the account."""
        return self.coordinator.data.get(self._charger_id)

    @property
    def available(self) -> bool:
        """Return whether the value can be trusted."""
        return super().available and self.charger is not None and self.charger.reachable
