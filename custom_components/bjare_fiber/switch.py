"""High speed switch."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BjareConfigEntry
from .entity import BjareEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: BjareConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([BjareHighSpeedSwitch(entry.runtime_data)])


class BjareHighSpeedSwitch(BjareEntity, SwitchEntity):
    _attr_icon = "mdi:speedometer"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "high_speed")

    @property
    def is_on(self) -> bool:
        return self.coordinator.is_active

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        end = self.coordinator.deactivate_date
        return {
            "end_date": end.isoformat() if end and self.coordinator.is_active else None,
            "days_left": self.coordinator.days_left,
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_activate()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_deactivate()
