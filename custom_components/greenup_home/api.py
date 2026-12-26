"""Read-only client for the Netatmo API used by Home + Control."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout

from .const import API_BASE_URL, CHARGER_STATUSES, CHARGER_TYPE, STATUS_CODES

# https://dev.netatmo.com/apidocumentation/general#status-ok
INVALID_TOKEN_CODES = {1, 2, 3}
REQUEST_TIMEOUT = ClientTimeout(total=30)


class GreenupApiError(Exception):
    """The API could not be reached or refused the request."""


class GreenupAuthError(GreenupApiError):
    """The access token was refused."""


@dataclass(slots=True)
class Charger:
    """A charging station and its last reported values."""

    id: str
    home_id: str
    name: str
    raw: dict[str, Any] = field(default_factory=dict)
    error_code: int | None = None

    @property
    def reachable(self) -> bool:
        """Return whether the cloud can reach the charging station."""
        if self.error_code is not None or not self.raw:
            return False
        return self.raw.get("reachable") is not False

    @property
    def status(self) -> str | None:
        """Return the charging status, None when missing or not known."""
        value = self.raw.get("charging_station_status")
        if isinstance(value, int):
            return STATUS_CODES.get(value)
        return value if value in CHARGER_STATUSES else None

    @property
    def power(self) -> float | None:
        """Return the instantaneous power in W.

        The API sends hundredths of a watt: 669180 on average over a minute in
        which the energy counter rose by 111 Wh, which is 6.69 kW.
        """
        value = self.raw.get("current_charge_instant_consumption")
        return None if value is None else value / 100


@dataclass(slots=True)
class Topology:
    """The parts of /homesdata this integration needs."""

    user_id: str | None
    chargers: list[Charger]
    module_types: list[str]


class GreenupClient:
    """Fetch charging stations. There is deliberately no write method."""

    def __init__(
        self, session: ClientSession, get_token: Callable[[], Awaitable[str]]
    ) -> None:
        """Initialize the client."""
        self._session = session
        self._get_token = get_token

    async def _get(self, endpoint: str, **params: str) -> dict[str, Any]:
        token = await self._get_token()
        try:
            async with self._session.get(
                f"{API_BASE_URL}/api/{endpoint}",
                params=params,
                headers={"Authorization": f"Bearer {token}"},
                timeout=REQUEST_TIMEOUT,
            ) as resp:
                status = resp.status
                try:
                    payload = await resp.json(content_type=None)
                except ValueError:
                    payload = None
        except (ClientError, TimeoutError) as err:
            raise GreenupApiError(f"{endpoint}: {err or type(err).__name__}") from err

        if not isinstance(payload, dict):
            raise GreenupApiError(f"{endpoint}: HTTP {status}, unreadable answer")

        error = payload.get("error")
        if status >= 400 or error:
            error = error if isinstance(error, dict) else {"message": error}
            code = error.get("code")
            message = f"{endpoint}: HTTP {status}, {error.get('message')} ({code})"
            if status == 401 or code in INVALID_TOKEN_CODES:
                raise GreenupAuthError(message)
            raise GreenupApiError(message)

        body = payload.get("body")
        if not isinstance(body, dict):
            raise GreenupApiError(f"{endpoint}: answer without a body")
        return body

    async def async_get_topology(self) -> Topology:
        """Return the charging stations of every home of the account."""
        body = await self._get("homesdata")
        chargers: list[Charger] = []
        module_types: list[str] = []
        for home in body.get("homes") or []:
            for module in home.get("modules") or []:
                module_types.append(str(module.get("type")))
                if module.get("type") == CHARGER_TYPE:
                    chargers.append(
                        Charger(
                            id=module["id"],
                            home_id=home["id"],
                            name=module.get("name") or "Green'up Home",
                        )
                    )
        return Topology(
            user_id=(body.get("user") or {}).get("id"),
            chargers=chargers,
            module_types=module_types,
        )

    async def async_update_chargers(self, chargers: list[Charger]) -> list[Charger]:
        """Return the charging stations with their current values."""
        modules: dict[str, dict[str, Any]] = {}
        errors: dict[str, int] = {}
        for home_id in {charger.home_id for charger in chargers}:
            body = await self._get("homestatus", home_id=home_id)
            home = body.get("home") or {}
            modules.update({m["id"]: m for m in home.get("modules") or []})
            errors.update({e["id"]: e.get("code", 0) for e in body.get("errors") or []})
        return [
            Charger(
                id=charger.id,
                home_id=charger.home_id,
                name=charger.name,
                raw=modules.get(charger.id, {}),
                error_code=errors.get(charger.id),
            )
            for charger in chargers
        ]
