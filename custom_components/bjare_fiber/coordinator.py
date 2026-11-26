"""Data coordinator for Bjäre Fiber Säsong."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    ACTION_ACTIVATE,
    ACTION_DEACTIVATE,
    ACTION_UPDATE,
    BjareClient,
    BjareError,
)
from .const import CONF_DEFAULT_DAYS, DEFAULT_DAYS, DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


class BjareCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls the portal and performs prepaid actions."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: BjareClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.client = client
        # End date chosen in HA while high speed is off, used at next activation.
        self.pending_end_date: date | None = None

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.client.get_access()
        except BjareError as err:
            raise UpdateFailed(str(err)) from err

    # Derived values -------------------------------------------------------

    @property
    def access_id(self) -> str:
        return str(self.data.get("accessId", ""))

    @property
    def is_active(self) -> bool:
        return bool(self.data.get("prepaidActive"))

    @property
    def days_left(self) -> int:
        try:
            return int(self.data.get("prepaidDaysLeft") or 0)
        except (TypeError, ValueError):
            return 0

    @property
    def deactivate_date(self) -> date | None:
        value = self.data.get("prepaidDeactivateDate")
        if not value:
            return None
        try:
            return date.fromisoformat(str(value)[:10])
        except ValueError:
            return None

    @property
    def max_end_date(self) -> date:
        """Latest end date the portal accepts (same rule as the portal page)."""
        return dt_util.now().date() + timedelta(days=self.days_left)

    @property
    def default_days(self) -> int:
        return int(self.config_entry.options.get(CONF_DEFAULT_DAYS, DEFAULT_DAYS))

    # Actions --------------------------------------------------------------

    async def async_activate(self) -> None:
        if self.days_left <= 0:
            raise HomeAssistantError("Det finns inga dagar kvar att aktivera hög hastighet med.")
        today = dt_util.now().date()
        end = self.pending_end_date or today + timedelta(days=self.default_days)
        end = max(today, min(end, self.max_end_date))
        await self._post(ACTION_ACTIVATE, end)
        self.pending_end_date = None

    async def async_deactivate(self) -> None:
        await self._post(ACTION_DEACTIVATE, self.deactivate_date)

    async def async_set_end_date(self, end: date) -> None:
        today = dt_util.now().date()
        if end < today:
            raise HomeAssistantError("Slutdatum kan inte ligga bakåt i tiden.")
        if end > self.max_end_date:
            raise HomeAssistantError(
                f"Slutdatum kan som senast vara {self.max_end_date.isoformat()} "
                f"({self.days_left} dagar kvar)."
            )
        if self.is_active:
            await self._post(ACTION_UPDATE, end)
        else:
            self.pending_end_date = end
            self.async_update_listeners()

    async def _post(self, action: str, end: date | None) -> None:
        try:
            data = await self.client.set_prepaid(action, end)
        except BjareError as err:
            raise HomeAssistantError(f"Portalen svarade med fel: {err}") from err
        if "prepaidActive" in data:
            self.async_set_updated_data(data)
        else:
            await self.async_request_refresh()
