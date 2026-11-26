"""Config flow for Bjäre Fiber Säsong."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BjareClient, BjareError, BjareNotIdentified, address_string
from .const import CONF_DEFAULT_DAYS, DEFAULT_DAYS, DOMAIN, MAX_DAYS, MIN_DAYS


class BjareConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        # No input needed: look the connection up. Submitting the error form retries.
        errors: dict[str, str] = {}
        client = BjareClient(async_get_clientsession(self.hass))
        try:
            self._data = await client.get_access()
        except BjareNotIdentified:
            errors["base"] = "not_identified"
        except BjareError:
            errors["base"] = "cannot_connect"
        else:
            if not self._data.get("verified"):
                errors["base"] = "not_verified"
            elif not self._data.get("prepaid"):
                errors["base"] = "not_prepaid"
        if errors:
            return self.async_show_form(step_id="user", errors=errors)
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        access_id = str(self._data.get("accessId"))
        address = address_string(self._data)
        await self.async_set_unique_id(access_id)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title=address, data={"access_id": access_id})
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={"address": address, "access_id": access_id},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return BjareOptionsFlow()


class BjareOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(CONF_DEFAULT_DAYS, DEFAULT_DAYS)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DEFAULT_DAYS, default=current): vol.All(
                        vol.Coerce(int), vol.Range(min=MIN_DAYS, max=MAX_DAYS)
                    )
                }
            ),
        )
