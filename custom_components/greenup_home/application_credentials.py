"""Application credentials platform for Legrand Green'up Home."""

from homeassistant.components.application_credentials import AuthorizationServer
from homeassistant.core import HomeAssistant

from .const import OAUTH2_AUTHORIZE, OAUTH2_TOKEN, SCOPE_CHARGER


async def async_get_authorization_server(hass: HomeAssistant) -> AuthorizationServer:
    """Return the Netatmo authorization server."""
    return AuthorizationServer(authorize_url=OAUTH2_AUTHORIZE, token_url=OAUTH2_TOKEN)


async def async_get_description_placeholders(hass: HomeAssistant) -> dict[str, str]:
    """Return the placeholders of the credentials dialog."""
    return {
        "console_url": "https://dev.netatmo.com/apps",
        "redirect_url": "https://my.home-assistant.io/redirect/oauth",
        "scope": SCOPE_CHARGER,
    }
