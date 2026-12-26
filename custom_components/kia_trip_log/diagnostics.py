"""Diagnostics download, without vehicle identity or driving data."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import TripLogConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: TripLogConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    # The coordinator wraps the original error; only its type is shown, because
    # messages of the library may contain account data.
    error = coordinator.last_exception
    if error is not None:
        error = error.__cause__ or error
    return {
        "last_update_success": coordinator.last_update_success,
        "last_error": type(error).__name__ if error is not None else None,
        "vehicles": [
            {
                "has_trips_today": bool(log.trips_today),
                "has_trips_this_month": bool(log.month_trip_count),
                "has_last_trip": log.last_trip is not None,
            }
            for log in (coordinator.data or {}).values()
        ],
    }
