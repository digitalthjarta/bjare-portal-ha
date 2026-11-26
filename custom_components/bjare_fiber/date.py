"""End date for high speed."""

from __future__ import annotations

from datetime import date

from homeassistant.components.date import DateEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BjareConfigEntry
from .entity import BjareEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: BjareConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([BjareEndDate(entry.runtime_data)])


class BjareEndDate(BjareEntity, DateEntity):
    """While on: moves the end date. While off: end date for the next activation."""

    _attr_icon = "mdi:calendar-end"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "end_date")

    @property
    def native_value(self) -> date | None:
        if self.coordinator.is_active:
            return self.coordinator.deactivate_date
        return self.coordinator.pending_end_date

    async def async_set_value(self, value: date) -> None:
        await self.coordinator.async_set_end_date(value)
