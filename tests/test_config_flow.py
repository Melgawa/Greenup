"""Test the config flow."""

from urllib.parse import parse_qs, urlparse

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import config_entry_oauth2_flow

from custom_components.greenup_home.const import DOMAIN

from .conftest import HOMESDATA, HOMESTATUS, SCOPE, TOKEN_URL, homesdata, homestatus

REDIRECT = "https://example.com/auth/external/callback"


async def sign_in(hass, client_factory, aioclient_mock, result, scope):
    """Go through the Netatmo sign-in page."""
    state = config_entry_oauth2_flow._encode_jwt(
        hass, {"flow_id": result["flow_id"], "redirect_uri": REDIRECT}
    )
    client = await client_factory()
    resp = await client.get(f"/auth/external/callback?code=abcd&state={state}")
    assert resp.status == 200
    aioclient_mock.post(
        TOKEN_URL,
        json={
            "access_token": "access",
            "refresh_token": "refresh",
            "expires_in": 10800,
            "scope": scope,
        },
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"])
    await hass.async_block_till_done()
    return result


@pytest.mark.usefixtures("current_request_with_host", "credentials")
@pytest.mark.parametrize(
    ("scope", "types", "reason"),
    [
        (SCOPE, ("NLG", "NLEVSE"), None),
        (["read_magellan"], ("NLG",), "missing_scope"),
        (SCOPE, ("NLG", "NLPO"), "no_charger"),
    ],
)
async def test_user_flow(
    hass, hass_client_no_auth, aioclient_mock, scope, types, reason
):
    """The entry is only created when a charging station is visible."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.EXTERNAL_STEP
    query = parse_qs(urlparse(result["url"]).query)
    assert query["scope"] == ["read_boreal read_magellan"]

    aioclient_mock.get(HOMESDATA, json=homesdata(*types))
    aioclient_mock.get(HOMESTATUS, json=homestatus())
    result = await sign_in(hass, hass_client_no_auth, aioclient_mock, result, scope)

    if reason:
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == reason
    else:
        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["title"] == "Borne"
        assert result["result"].unique_id == "user1"


@pytest.mark.usefixtures("current_request_with_host")
async def test_reauth(hass, hass_client_no_auth, aioclient_mock, entry):
    """Signing in again updates the existing entry."""
    aioclient_mock.get(HOMESDATA, json=homesdata("NLEVSE"))
    aioclient_mock.get(HOMESTATUS, json=homestatus())
    result = await entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    result = await sign_in(hass, hass_client_no_auth, aioclient_mock, result, SCOPE)
    assert result["reason"] == "reauth_successful"
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1
