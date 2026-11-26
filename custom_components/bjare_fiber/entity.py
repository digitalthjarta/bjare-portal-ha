"""Base entity for Bjäre Fiber Säsong."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import address_string
from .const import DOMAIN
from .coordinator import BjareCoordinator


class BjareEntity(CoordinatorEntity[BjareCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: BjareCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.access_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.access_id)},
            name="Bjäre Fiber",
            manufacturer="Bjäre Kraft",
            model=f"Fibersurf Säsong 100/100 – {address_string(coordinator.data)}",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://portal.bjarekraft.se/",
        )
