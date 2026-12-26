"""Reads the trip log through the running kia_uvo integration.

kia_uvo is already logged in and its library can query trips, it just doesn't
do so. This module borrows that connection; no credentials are read or stored.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .const import KIA_DOMAIN


@dataclass(frozen=True)
class Summary:
    """Totals of a day or month, or the values of one trip."""

    distance: float = 0
    drive_time: int = 0
    idle_time: int = 0
    avg_speed: float | None = None
    max_speed: float | None = None

    @classmethod
    def from_api(cls, info: Any) -> Summary:
        return cls(
            distance=info.distance or 0,
            drive_time=info.drive_time or 0,
            idle_time=info.idle_time or 0,
            avg_speed=info.avg_speed,
            max_speed=info.max_speed,
        )


@dataclass(frozen=True)
class Trip:
    """One trip."""

    start: datetime
    values: Summary


@dataclass(frozen=True)
class TripLog:
    """Everything the entities of one vehicle show."""

    day: date
    today: Summary = field(default_factory=Summary)
    trips_today: tuple[Trip, ...] = ()
    month: Summary = field(default_factory=Summary)
    trips_per_day: tuple[tuple[date, int], ...] = ()
    last_trip: Trip | None = None
    # Number of trips on the day of the last trip when that day was read.
    last_trip_day_count: int = 0

    @property
    def month_trip_count(self) -> int:
        return sum(count for _, count in self.trips_per_day)


@dataclass(frozen=True)
class KiaVehicle:
    """A vehicle of kia_uvo together with the coordinator that owns it."""

    coordinator: Any
    vehicle: Any

    @property
    def key(self) -> str:
        """Stable key; the server may replace its own vehicle id."""
        return self.vehicle.VIN or self.vehicle.id

    @property
    def engine_on(self) -> bool | None:
        return getattr(self.vehicle, "engine_is_running", None)


@callback
def async_get_vehicles(hass: HomeAssistant) -> dict[str, KiaVehicle]:
    """All vehicles of loaded kia_uvo entries.

    Looked up every time, because kia_uvo creates new objects when it reloads.
    """
    coordinators = hass.data.get(KIA_DOMAIN) or {}
    result: dict[str, KiaVehicle] = {}
    for entry in hass.config_entries.async_loaded_entries(KIA_DOMAIN):
        coordinator = coordinators.get(entry.unique_id)
        if coordinator is None:
            continue
        for vehicle in coordinator.vehicle_manager.vehicles.values():
            kia = KiaVehicle(coordinator, vehicle)
            result[kia.key] = kia
    return result


def token_expired(coordinator: Any) -> bool:
    """Whether the login of kia_uvo has to be renewed before a request."""
    token = coordinator.vehicle_manager.token
    if token is None or token.valid_until is None:
        return True
    valid_until = token.valid_until
    if valid_until.tzinfo is None:
        valid_until = valid_until.replace(tzinfo=UTC)
    return valid_until <= datetime.now(UTC) + timedelta(seconds=30)


def fetch_trip_log(kia: KiaVehicle, today: date, previous: TripLog | None) -> TripLog:
    """Read month and day from the server (blocking, runs in the executor)."""
    month_info = _fetch_month(kia, today)
    day_info = _fetch_day(kia, today)

    trips_per_day = _trips_per_day(month_info)
    trips_today = _trips(day_info, today)

    if trips_today:
        last_trip, last_trip_day_count = trips_today[-1], len(trips_today)
    else:
        last_trip, last_trip_day_count = _find_last_trip(
            kia, today, trips_per_day, previous
        )

    return TripLog(
        day=today,
        today=Summary.from_api(day_info.summary) if day_info else Summary(),
        trips_today=trips_today,
        month=Summary.from_api(month_info.summary) if month_info else Summary(),
        trips_per_day=trips_per_day,
        last_trip=last_trip,
        last_trip_day_count=last_trip_day_count,
    )


def _find_last_trip(
    kia: KiaVehicle,
    today: date,
    trips_per_day: tuple[tuple[date, int], ...],
    previous: TripLog | None,
) -> tuple[Trip | None, int]:
    """Last trip before today and the number of trips on its day.

    Only asks the server if it isn't known yet.
    """
    known = previous.last_trip if previous else None
    known_count = previous.last_trip_day_count if previous else 0
    if not trips_per_day:
        # Last month was already checked. Not relied on for a read on the 1st: a
        # trip from the evening before may arrive late.
        if (
            previous
            and previous.day.day > 1
            and previous.day.replace(day=1) == today.replace(day=1)
        ):
            return known, known_count
        last_month = today.replace(day=1) - timedelta(days=1)
        trips_per_day = _trips_per_day(_fetch_month(kia, last_month))
    days = {day: count for day, count in trips_per_day if count and day < today}
    if not days:
        return known, known_count
    newest = max(days)
    # A day read while it was still "today" may have missed its last trip, so
    # its result is only reused if it was read on a later day. Even then a late
    # trip may have been added, which shows in the number of trips.
    if (
        known
        and previous.day > newest
        and known.start.date() == newest
        and known_count == days[newest]
    ):
        return known, known_count
    trips = _trips(_fetch_day(kia, newest), newest)
    return (trips[-1], days[newest]) if trips else (known, known_count)


def _fetch_month(kia: KiaVehicle, day: date) -> Any | None:
    manager = kia.coordinator.vehicle_manager
    return _call(
        manager.update_month_trip_info,
        kia.vehicle,
        "month_trip_info",
        day.strftime("%Y%m"),
    )


def _fetch_day(kia: KiaVehicle, day: date) -> Any | None:
    manager = kia.coordinator.vehicle_manager
    return _call(
        manager.update_day_trip_info,
        kia.vehicle,
        "day_trip_info",
        day.strftime("%Y%m%d"),
    )


def _call(
    update: Callable[[str, str], None], vehicle: Any, attribute: str, period: str
) -> Any | None:
    """Run a query; None means there are no trips in this period."""
    try:
        update(vehicle.id, period)
    except Exception as err:
        # Compared by name, so this doesn't depend on the library's layout.
        if type(err).__name__ == "NoDataFound":
            return None
        raise
    return getattr(vehicle, attribute)


def _trips_per_day(info: Any | None) -> tuple[tuple[date, int], ...]:
    if info is None:
        return ()
    return tuple(
        sorted(
            (datetime.strptime(day.yyyymmdd, "%Y%m%d").date(), day.trip_count)
            for day in info.day_list
        )
    )


def _trips(info: Any | None, day: date) -> tuple[Trip, ...]:
    """Trips of a day, oldest first. The server reports local time."""
    if info is None:
        return ()
    zone = dt_util.get_default_time_zone()
    trips = [
        Trip(
            start=datetime.strptime(trip.hhmmss, "%H%M%S").replace(
                year=day.year, month=day.month, day=day.day, tzinfo=zone
            ),
            values=Summary.from_api(trip),
        )
        for trip in info.trip_list
    ]
    return tuple(sorted(trips, key=lambda trip: trip.start))
