"""Diagnostics download, without vehicle identity or driving data."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import TripLogConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: TripLogConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    return {
        "last_update_success": coordinator.last_update_success,
        "last_error": type(coordinator.last_exception).__name__
        if coordinator.last_exception
        else None,
        "vehicles": [
            {
                "has_trips_today": bool(log.trips_today),
                "has_trips_this_month": bool(log.month_trip_count),
                "has_last_trip": log.last_trip is not None,
            }
            for log in (coordinator.data or {}).values()
        ],
    }
