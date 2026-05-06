"""DataUpdateCoordinator for the E-Flux integration."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import EFluxApi, EFluxApiError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class EFluxCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator that fetches all E-Flux data on a timer."""

    def __init__(self, hass: HomeAssistant, api: EFluxApi) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )
        self.api = api

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch fresh data from the E-Flux API."""
        try:
            (
                account,
                locations,
                charge_points,
                latest_session,
                statistics,
            ) = await self._fetch_all()
        except EFluxApiError as err:
            raise UpdateFailed(f"E-Flux API error: {err}") from err

        return {
            "account": account,
            "locations": locations,
            "charge_points": charge_points,
            "latest_session": latest_session,
            "statistics": statistics,
        }

    async def _fetch_all(self) -> tuple:
        """Run all API calls concurrently."""
        import asyncio

        results = await asyncio.gather(
            self.api.get_account(),
            self.api.get_locations(),
            self.api.get_charge_points(),
            self.api.get_latest_session(),
            self.api.get_statistics(),
            return_exceptions=True,
        )

        # Raise the first real exception; replace empty-result exceptions with None/[].
        account = self._unwrap(results[0], {})
        locations = self._unwrap(results[1], [])
        charge_points = self._unwrap(results[2], [])
        latest_session = self._unwrap(results[3], None)
        statistics = self._unwrap(results[4], {})

        return account, locations, charge_points, latest_session, statistics

    @staticmethod
    def _unwrap(result: Any, default: Any) -> Any:
        """Return the result, or the default if it's an exception."""
        if isinstance(result, Exception):
            _LOGGER.warning("E-Flux partial update error: %s", result)
            return default
        return result
