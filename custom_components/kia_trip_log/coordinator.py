"""Decides when the trip log is read."""

from __future__ import annotations

from datetime import datetime
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import (
    async_call_later,
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import TripLog, async_get_vehicles, fetch_trip_log, token_expired
from .const import (
    AFTER_TRIP_DELAYS,
    DOMAIN,
    ENGINE_CHECK_INTERVAL,
    RETRY_INTERVAL,
    UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

type TripLogConfigEntry = ConfigEntry[TripLogCoordinator]


class TripLogCoordinator(DataUpdateCoordinator[dict[str, TripLog]]):
    """Reads the trip log hourly, after each trip and right after midnight."""

    config_entry: TripLogConfigEntry

    def __init__(self, hass: HomeAssistant, entry: TripLogConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self._engine_on: dict[str, bool] = {}
        self._after_trip: dict[str, CALLBACK_TYPE] = {}

    @callback
    def async_start(self) -> None:
        """Start watching for finished trips and for the new day."""
        entry = self.config_entry
        entry.async_on_unload(
            async_track_time_interval(
                self.hass, self._async_check_engine, ENGINE_CHECK_INTERVAL
            )
        )
        entry.async_on_unload(
            async_track_time_change(
                self.hass, self._async_new_day, hour=0, minute=0, second=10
            )
        )
        entry.async_on_unload(self._async_cancel_after_trip)

    async def _async_update_data(self) -> dict[str, TripLog]:
        # Until this succeeds, try again soon.
        self.update_interval = RETRY_INTERVAL
        vehicles = async_get_vehicles(self.hass)
        if not vehicles:
            raise UpdateFailed("The Hyundai / Kia Connect integration is not ready")

        today = dt_util.now().date()
        result: dict[str, TripLog] = {}
        error: Exception | None = None
        for key, kia in vehicles.items():
            try:
                if token_expired(kia.coordinator):
                    await kia.coordinator.async_check_and_refresh_token()
                result[key] = await self.hass.async_add_executor_job(
                    fetch_trip_log, kia, today, (self.data or {}).get(key)
                )
            except Exception as err:  # noqa: BLE001 - library raises many types
                # Only the type: messages of the library may contain account data.
                _LOGGER.debug("Reading the trip log failed: %s", type(err).__name__)
                error = err
        if not result:
            raise UpdateFailed(
                f"Reading the trip log failed: {type(error).__name__}"
            ) from error
        if error is None:
            self.update_interval = UPDATE_INTERVAL
        return result

    async def _async_new_day(self, _now: datetime) -> None:
        await self.async_refresh()

    @callback
    def _async_check_engine(self, _now: datetime) -> None:
        """Notice a finished trip from the state kia_uvo already has."""
        for key, kia in async_get_vehicles(self.hass).items():
            engine_on = kia.engine_on
            if engine_on is None:
                continue
            was_on = self._engine_on.get(key)
            self._engine_on[key] = engine_on
            if engine_on:
                self._async_cancel_after_trip(key)
            elif was_on:
                self._async_schedule_after_trip(key, 0, self._last_start(key))

    @callback
    def _async_schedule_after_trip(
        self, key: str, attempt: int, known: datetime | None
    ) -> None:
        self._async_cancel_after_trip(key)

        async def _fetch(_now: datetime) -> None:
            self._after_trip.pop(key, None)
            await self.async_refresh()
            if (
                self._last_start(key) == known
                and attempt + 1 < len(AFTER_TRIP_DELAYS)
                and not self._engine_on.get(key)
            ):
                self._async_schedule_after_trip(key, attempt + 1, known)

        self._after_trip[key] = async_call_later(
            self.hass, AFTER_TRIP_DELAYS[attempt], _fetch
        )

    @callback
    def _async_cancel_after_trip(self, key: str | None = None) -> None:
        for item in [key] if key else list(self._after_trip):
            if cancel := self._after_trip.pop(item, None):
                cancel()

    def _last_start(self, key: str) -> datetime | None:
        log = (self.data or {}).get(key)
        return log.last_trip.start if log and log.last_trip else None
