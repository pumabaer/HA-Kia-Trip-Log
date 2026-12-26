"""Button: read the trip log now."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import async_get_vehicles
from .coordinator import TripLogConfigEntry
from .entity import TripLogEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TripLogConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        RefreshButton(entry.runtime_data, kia, "refresh")
        for kia in async_get_vehicles(hass).values()
    )


class RefreshButton(TripLogEntity, ButtonEntity):
    """Ask the server right away; the car is not woken."""

    @property
    def available(self) -> bool:
        return True

    async def async_press(self) -> None:
        await self.coordinator.async_request_refresh()
