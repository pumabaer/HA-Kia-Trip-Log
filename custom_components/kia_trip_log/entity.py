"""Shared entity base."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import KiaVehicle, TripLog
from .const import DOMAIN
from .coordinator import TripLogCoordinator


class TripLogEntity(CoordinatorEntity[TripLogCoordinator]):
    """Base entity, each vehicle gets its own trip log device."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: TripLogCoordinator, kia: KiaVehicle, key: str
    ) -> None:
        super().__init__(coordinator)
        self._vehicle_key = kia.key
        self._attr_unique_id = f"{kia.key}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, kia.key)},
            translation_key="trip_log",
            translation_placeholders={"vehicle": kia.vehicle.name},
            model=kia.vehicle.model,
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def available(self) -> bool:
        return super().available and self._vehicle_key in self.coordinator.data

    @property
    def trip_log(self) -> TripLog:
        return self.coordinator.data[self._vehicle_key]
