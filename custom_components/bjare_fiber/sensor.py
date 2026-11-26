"""Sensors for Bjäre Fiber Säsong."""

from __future__ import annotations

from datetime import date

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BjareConfigEntry
from .entity import BjareEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: BjareConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([BjareDaysLeft(coordinator), BjareDeactivateDate(coordinator)])


class BjareDaysLeft(BjareEntity, SensorEntity):
    _attr_icon = "mdi:calendar-clock"
    _attr_native_unit_of_measurement = UnitOfTime.DAYS

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "days_left")

    @property
    def native_value(self) -> int:
        return self.coordinator.days_left


class BjareDeactivateDate(BjareEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.DATE

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "deactivate_date")

    @property
    def native_value(self) -> date | None:
        if not self.coordinator.is_active:
            return None
        return self.coordinator.deactivate_date
