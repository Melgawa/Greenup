"""Data update coordinator for Legrand Green'up Home."""

import logging
from datetime import datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    OAuth2TokenRequestConnectionError,
    OAuth2TokenRequestError,
    OAuth2TokenRequestReauthError,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import Charger, GreenupApiError, GreenupAuthError, GreenupClient
from .const import DOMAIN, STATUS_INTERVAL, TOPOLOGY_INTERVAL

_LOGGER = logging.getLogger(__name__)

type GreenupConfigEntry = ConfigEntry[GreenupCoordinator]


class GreenupCoordinator(DataUpdateCoordinator[dict[str, Charger]]):
    """Poll the charging stations of one account."""

    config_entry: GreenupConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: GreenupConfigEntry, client: GreenupClient
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=STATUS_INTERVAL,
        )
        self.client = client
        self.module_types: list[str] = []
        self._chargers: list[Charger] = []
        self._topology_at: datetime | None = None

    async def _async_update_data(self) -> dict[str, Charger]:
        """Fetch the current values."""
        now = dt_util.utcnow()
        try:
            if (
                self._topology_at is None
                or now - self._topology_at >= TOPOLOGY_INTERVAL
            ):
                topology = await self.client.async_get_topology()
                self._chargers = topology.chargers
                self.module_types = topology.module_types
                self._topology_at = now
            chargers = await self.client.async_update_chargers(self._chargers)
        except (GreenupAuthError, OAuth2TokenRequestReauthError) as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except (
            GreenupApiError,
            OAuth2TokenRequestConnectionError,
            OAuth2TokenRequestError,
        ) as err:
            raise UpdateFailed(str(err)) from err
        return {charger.id: charger for charger in chargers}
