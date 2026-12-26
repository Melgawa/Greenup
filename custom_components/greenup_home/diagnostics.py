"""Diagnostics for Legrand Green'up Home."""

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_TOKEN
from homeassistant.core import HomeAssistant

from .coordinator import GreenupConfigEntry

TO_REDACT = {"id", "bridge", "name", "home_id", "room_id", "serial_number", "mac"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: GreenupConfigEntry
) -> dict[str, Any]:
    """Return what is needed to check the values, without identifiers or tokens."""
    coordinator = entry.runtime_data
    return {
        "granted_scopes": entry.data[CONF_TOKEN].get("scope"),
        "module_types": coordinator.module_types,
        "last_update_success": coordinator.last_update_success,
        "chargers": [
            {
                "reachable": charger.reachable,
                "error_code": charger.error_code,
                "raw": async_redact_data(charger.raw, TO_REDACT),
            }
            for charger in coordinator.data.values()
        ],
    }
