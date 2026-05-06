"""E-Flux API client."""
from __future__ import annotations

import logging
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)

BASE_URL = "https://dashboard.e-flux.io/api"


class EFluxApiError(Exception):
    """General API error."""


class EFluxAuthError(EFluxApiError):
    """Authentication error."""


class EFluxApi:
    """Client for the E-Flux dashboard API."""

    def __init__(self, api_key: str, session: aiohttp.ClientSession) -> None:
        """Initialise the API client."""
        self._api_key = api_key
        self._session = session
        self._headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    async def _request(self, method: str, endpoint: str, **kwargs: Any) -> Any:
        """Perform an authenticated HTTP request."""
        url = f"{BASE_URL}{endpoint}"
        try:
            async with self._session.request(
                method, url, headers=self._headers, **kwargs
            ) as resp:
                if resp.status == 401:
                    raise EFluxAuthError("Invalid or expired API key")
                if resp.status == 403:
                    raise EFluxAuthError(
                        "Access forbidden – Enterprise subscription required"
                    )
                resp.raise_for_status()
                return await resp.json()
        except aiohttp.ClientResponseError as err:
            raise EFluxApiError(f"API request failed: {err}") from err
        except aiohttp.ClientError as err:
            raise EFluxApiError(f"Network error: {err}") from err

    async def validate_auth(self) -> bool:
        """Validate the API key by fetching account info."""
        try:
            await self._request("GET", "/account")
            return True
        except EFluxAuthError:
            return False

    # ------------------------------------------------------------------ #
    # Account / Organisation                                               #
    # ------------------------------------------------------------------ #

    async def get_account(self) -> dict[str, Any]:
        """Retrieve the authenticated account / organisation details."""
        return await self._request("GET", "/account")

    # ------------------------------------------------------------------ #
    # Charge locations                                                     #
    # ------------------------------------------------------------------ #

    async def get_locations(self) -> list[dict[str, Any]]:
        """Retrieve all charge locations."""
        data = await self._request("GET", "/locations")
        # The API may return a wrapper object; normalise to a list.
        if isinstance(data, list):
            return data
        return data.get("data", data.get("locations", []))

    async def get_location(self, location_id: str) -> dict[str, Any]:
        """Retrieve a single charge location by ID."""
        return await self._request("GET", f"/locations/{location_id}")

    # ------------------------------------------------------------------ #
    # Charge points / EVSEs                                                #
    # ------------------------------------------------------------------ #

    async def get_charge_points(self) -> list[dict[str, Any]]:
        """Retrieve all charge points."""
        data = await self._request("GET", "/charge-points")
        if isinstance(data, list):
            return data
        return data.get("data", data.get("chargePoints", []))

    async def get_charge_point(self, cp_id: str) -> dict[str, Any]:
        """Retrieve a single charge point by ID."""
        return await self._request("GET", f"/charge-points/{cp_id}")

    # ------------------------------------------------------------------ #
    # Sessions                                                             #
    # ------------------------------------------------------------------ #

    async def get_sessions(
        self,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Retrieve charging sessions (most recent first)."""
        data = await self._request(
            "GET",
            "/sessions",
            params={"limit": limit, "offset": offset},
        )
        if isinstance(data, list):
            return data
        return data.get("data", data.get("sessions", []))

    async def get_latest_session(self) -> dict[str, Any] | None:
        """Return the most recent session, or None if there are none."""
        sessions = await self.get_sessions(limit=1)
        return sessions[0] if sessions else None

    # ------------------------------------------------------------------ #
    # Statistics / aggregates                                              #
    # ------------------------------------------------------------------ #

    async def get_statistics(self) -> dict[str, Any]:
        """Retrieve high-level usage statistics for the account."""
        return await self._request("GET", "/statistics")
