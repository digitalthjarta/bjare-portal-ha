"""Bjäre Fiber Säsong: control high speed on Bjäre Kraft's seasonal fiber."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BjareClient
from .coordinator import BjareCoordinator

PLATFORMS = [Platform.SWITCH, Platform.DATE, Platform.SENSOR]

type BjareConfigEntry = ConfigEntry[BjareCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: BjareConfigEntry) -> bool:
    client = BjareClient(async_get_clientsession(hass))
    coordinator = BjareCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BjareConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_options_updated(hass: HomeAssistant, entry: BjareConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
