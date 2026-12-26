"""Config flow for Legrand Green'up Home."""

import logging
from collections.abc import Mapping
from typing import Any

from homeassistant.config_entries import SOURCE_REAUTH, ConfigFlowResult
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_TOKEN
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.config_entry_oauth2_flow import AbstractOAuth2FlowHandler

from .api import GreenupApiError, GreenupClient
from .const import DOMAIN, SCOPE_CHARGER, SCOPES

_LOGGER = logging.getLogger(__name__)


class GreenupFlowHandler(AbstractOAuth2FlowHandler, domain=DOMAIN):
    """Handle the Netatmo OAuth2 flow."""

    DOMAIN = DOMAIN

    @property
    def logger(self) -> logging.Logger:
        """Return the logger."""
        return _LOGGER

    @property
    def extra_authorize_data(self) -> dict[str, Any]:
        """Return the scopes to request."""
        return {"scope": " ".join(SCOPES)}

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start again when the authorization is refused."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask the user to sign in again."""
        if user_input is None:
            return self.async_show_form(step_id="reauth_confirm")
        return await self.async_step_user()

    async def async_oauth_create_entry(self, data: dict[str, Any]) -> ConfigFlowResult:
        """Check that a charging station is visible before creating the entry."""
        token = data[CONF_TOKEN]

        granted = token.get("scope")
        if isinstance(granted, str):
            granted = granted.split()
        if granted is not None and SCOPE_CHARGER not in granted:
            return self.async_abort(
                reason="missing_scope",
                description_placeholders={"scope": SCOPE_CHARGER},
            )

        async def get_token() -> str:
            return token[CONF_ACCESS_TOKEN]

        client = GreenupClient(async_get_clientsession(self.hass), get_token)
        try:
            topology = await client.async_get_topology()
        except GreenupApiError as err:
            _LOGGER.error("Could not read the Netatmo account: %s", err)
            return self.async_abort(reason="cannot_connect")

        if not topology.chargers:
            return self.async_abort(
                reason="no_charger",
                description_placeholders={
                    "types": ", ".join(sorted(set(topology.module_types))) or "-"
                },
            )

        await self.async_set_unique_id(topology.user_id or topology.chargers[0].id)
        if self.source == SOURCE_REAUTH:
            self._abort_if_unique_id_mismatch(reason="wrong_account")
            return self.async_update_reload_and_abort(
                self._get_reauth_entry(), data_updates=data
            )
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=topology.chargers[0].name, data=data)
