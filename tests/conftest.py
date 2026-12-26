"""Fixtures for Legrand Green'up Home."""

import time

import pytest
from homeassistant.components.application_credentials import (
    ClientCredential,
    async_import_client_credential,
)
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.greenup_home.const import DOMAIN

HOMESDATA = "https://api.netatmo.com/api/homesdata"
HOMESTATUS = "https://api.netatmo.com/api/homestatus"
TOKEN_URL = "https://api.netatmo.com/oauth2/token"
CHARGER_ID = "12:34:56:00:00:99"
SCOPE = ["read_boreal", "read_magellan"]

STATUS = {
    "id": CHARGER_ID,
    "type": "NLEVSE",
    "firmware_revision": 94,
    "wifi_strength": 71,
    "charging_station_status": 2,
    "charging_station_error": 0,
    "current_charge_duration": 120,
    "current_charge_instant_consumption": 3700,
    "current_total_charge_consumption": 7400,
    "rs485_link_state": True,
    "tic_link_state": True,
    "hardware_version": 2,
    "reachable": True,
}


def homesdata(*types: str) -> dict:
    """Return a /homesdata answer with one module per type."""
    modules = [
        {"id": CHARGER_ID if t == "NLEVSE" else f"id-{t}", "type": t, "name": "Borne"}
        for t in types
    ]
    return {
        "status": "ok",
        "body": {
            "homes": [{"id": "home1", "name": "Maison", "modules": modules}],
            "user": {"id": "user1"},
        },
    }


def homestatus(errors: list | None = None, **changes) -> dict:
    """Return a /homestatus answer."""
    modules = [] if errors else [{**STATUS, **changes}]
    body = {"home": {"id": "home1", "modules": modules}}
    if errors:
        body["errors"] = errors
    return {"status": "ok", "body": body}


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations):
    """Load the integration from this repository."""


@pytest.fixture
async def credentials(hass):
    """Register the credentials of a Netatmo app."""
    assert await async_setup_component(hass, "application_credentials", {})
    await async_import_client_credential(
        hass, DOMAIN, ClientCredential("client", "secret"), DOMAIN
    )


@pytest.fixture
def entry(hass, credentials):
    """Return a config entry with a valid token."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="user1",
        data={
            "auth_implementation": DOMAIN,
            "token": {
                "access_token": "access",
                "refresh_token": "refresh",
                "expires_in": 10800,
                "expires_at": time.time() + 10800,
                "scope": SCOPE,
            },
        },
    )
    entry.add_to_hass(hass)
    return entry
