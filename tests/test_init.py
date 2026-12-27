"""Test setup, entities and error handling."""

import time

import pytest
from aiohttp import ClientConnectionError
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er

from custom_components.greenup_home.api import Charger
from custom_components.greenup_home.const import DOMAIN
from custom_components.greenup_home.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import (
    CHARGER_ID,
    HOMESDATA,
    HOMESTATUS,
    TOKEN_URL,
    homesdata,
    homestatus,
)


def state(hass, platform, key):
    """Return the state of an entity from its key."""
    entity_id = er.async_get(hass).async_get_entity_id(
        platform, DOMAIN, f"{CHARGER_ID}-{key}"
    )
    return hass.states.get(entity_id)


async def setup(hass, entry):
    """Set up the entry."""
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_entities(hass, entry, aioclient_mock):
    """Every value reaches its entity."""
    aioclient_mock.get(HOMESDATA, json=homesdata("NLG", "NLEVSE"))
    aioclient_mock.get(HOMESTATUS, json=homestatus())
    await setup(hass, entry)

    assert entry.state is ConfigEntryState.LOADED
    assert state(hass, "sensor", "status").state == "charging_forced"
    assert state(hass, "sensor", "power").state == "6802.06"
    assert state(hass, "sensor", "session_energy").state == "0.208"
    assert state(hass, "sensor", "session_duration").state == "1"
    assert state(hass, "sensor", "error_code").state == "0"
    assert state(hass, "binary_sensor", "charging").state == "on"
    assert state(hass, "binary_sensor", "reachable").state == "on"
    assert state(hass, "binary_sensor", "tic_link").state == "on"
    assert {call[0] for call in aioclient_mock.mock_calls} == {"GET"}

    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_unreachable(hass, entry, aioclient_mock):
    """An unreachable station is reported, its values are not kept."""
    aioclient_mock.get(HOMESDATA, json=homesdata("NLEVSE"))
    aioclient_mock.get(HOMESTATUS, json=homestatus([{"id": CHARGER_ID, "code": 6}]))
    await setup(hass, entry)

    assert state(hass, "sensor", "power").state == "unavailable"
    assert state(hass, "binary_sensor", "reachable").state == "off"


async def test_api_failure_then_recovery(hass, entry, aioclient_mock):
    """A temporary failure makes entities unavailable until the next success."""
    aioclient_mock.get(HOMESDATA, json=homesdata("NLEVSE"))
    aioclient_mock.get(HOMESTATUS, json=homestatus())
    await setup(hass, entry)

    aioclient_mock.clear_requests()
    aioclient_mock.get(HOMESTATUS, status=503, text="<html>")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert state(hass, "sensor", "power").state == "unavailable"

    aioclient_mock.clear_requests()
    aioclient_mock.get(HOMESTATUS, json=homestatus(charging_station_status=1))
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert state(hass, "sensor", "status").state == "waiting"
    assert state(hass, "binary_sensor", "charging").state == "off"


@pytest.mark.parametrize(
    ("status", "code", "expected", "reauth"),
    [
        (403, 3, ConfigEntryState.SETUP_ERROR, True),
        (403, 26, ConfigEntryState.SETUP_RETRY, False),
    ],
)
async def test_api_errors(hass, entry, aioclient_mock, status, code, expected, reauth):
    """A refused token asks to sign in again, a rate limit only retries."""
    aioclient_mock.get(
        HOMESDATA, status=status, json={"error": {"code": code, "message": "no"}}
    )
    await setup(hass, entry)
    assert entry.state is expected
    assert bool(hass.config_entries.flow.async_progress()) is reauth


async def test_token_refresh(hass, entry, aioclient_mock):
    """An expired token is renewed and the new refresh token is stored."""
    token = {**entry.data["token"], "expires_at": time.time() - 1}
    hass.config_entries.async_update_entry(entry, data={**entry.data, "token": token})
    aioclient_mock.post(
        TOKEN_URL,
        json={"access_token": "new", "refresh_token": "rotated", "expires_in": 10800},
    )
    aioclient_mock.get(HOMESDATA, json=homesdata("NLEVSE"))
    aioclient_mock.get(HOMESTATUS, json=homestatus())
    await setup(hass, entry)

    assert entry.state is ConfigEntryState.LOADED
    assert entry.data["token"]["refresh_token"] == "rotated"


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        ({"exc": ClientConnectionError()}, ConfigEntryState.SETUP_RETRY),
        ({"status": 503}, ConfigEntryState.SETUP_RETRY),
        ({"status": 400}, ConfigEntryState.SETUP_ERROR),
    ],
)
async def test_token_refresh_failure(hass, entry, aioclient_mock, response, expected):
    """Only a refused refresh token asks to sign in again."""
    token = {**entry.data["token"], "expires_at": time.time() - 1}
    hass.config_entries.async_update_entry(entry, data={**entry.data, "token": token})
    aioclient_mock.post(TOKEN_URL, **response)
    await setup(hass, entry)
    assert entry.state is expected


async def test_diagnostics(hass, entry, aioclient_mock):
    """Diagnostics keep raw values and hide identifiers and tokens."""
    aioclient_mock.get(HOMESDATA, json=homesdata("NLEVSE"))
    aioclient_mock.get(HOMESTATUS, json=homestatus())
    await setup(hass, entry)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["chargers"][0]["raw"]["current_charge_duration"] == 1
    assert CHARGER_ID not in str(result)
    assert "access" not in str(result)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (0, "available"),
        (1, "waiting"),
        (2, "finished"),
        (3, "charging"),
        (4, "charging_forced"),
        ("finished", "finished"),
        (99, None),
        (None, None),
    ],
)
def test_status(raw, expected):
    """Statuses are mapped, and unknown ones are not guessed."""
    charger = Charger("a", "b", "c", {"charging_station_status": raw})
    assert charger.status == expected


@pytest.mark.parametrize(
    ("code", "expected"),
    [(0, "off"), (1, "off"), (2, "off"), (3, "on"), (4, "on"), (99, "unknown")],
)
async def test_charging(hass, entry, aioclient_mock, code, expected):
    """Scheduled and forced charges both count as charging."""
    aioclient_mock.get(HOMESDATA, json=homesdata("NLEVSE"))
    aioclient_mock.get(HOMESTATUS, json=homestatus(charging_station_status=code))
    await setup(hass, entry)
    assert state(hass, "binary_sensor", "charging").state == expected
