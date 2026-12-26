"""Sensors: today, this month and the last trip."""

from __future__ import annotations

from calendar import monthrange
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfLength, UnitOfSpeed, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .api import Summary, Trip, TripLog, async_get_vehicles
from .coordinator import TripLogConfigEntry
from .entity import TripLogEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class TripLogSensorDescription(SensorEntityDescription):
    """How a sensor gets its value."""

    value: Callable[[TripLog], float | datetime | None]
    # First day of the period a total counts for.
    period_start: Callable[[TripLog], date] | None = None
    attributes: Callable[[TripLog], dict[str, Any]] | None = None


def _trip_as_dict(trip: Trip) -> dict[str, Any]:
    return {
        "start": trip.start.isoformat(),
        "distance": trip.values.distance,
        "drive_time": trip.values.drive_time,
        "idle_time": trip.values.idle_time,
        "avg_speed": trip.values.avg_speed,
        "max_speed": trip.values.max_speed,
    }


def _summary_sensors(
    period: str,
    get: Callable[[TripLog], Summary | None],
    period_start: Callable[[TripLog], date] | None,
) -> list[TripLogSensorDescription]:
    """The five values that exist for a day, a month and a single trip."""

    def value(name: str) -> Callable[[TripLog], float | None]:
        return lambda log: getattr(get(log), name, None)

    total = SensorStateClass.TOTAL if period_start else None
    time_unit = UnitOfTime.HOURS if period == "month" else UnitOfTime.MINUTES
    time_precision = 1 if period == "month" else 0
    return [
        TripLogSensorDescription(
            key=f"{period}_distance",
            device_class=SensorDeviceClass.DISTANCE,
            native_unit_of_measurement=UnitOfLength.KILOMETERS,
            state_class=total,
            suggested_display_precision=0,
            value=value("distance"),
            period_start=period_start,
        ),
        *(
            TripLogSensorDescription(
                key=f"{period}_{name}",
                device_class=SensorDeviceClass.DURATION,
                native_unit_of_measurement=UnitOfTime.MINUTES,
                suggested_unit_of_measurement=time_unit,
                suggested_display_precision=time_precision,
                state_class=total,
                value=value(name),
                period_start=period_start,
            )
            for name in ("drive_time", "idle_time")
        ),
        *(
            TripLogSensorDescription(
                key=f"{period}_{name}",
                device_class=SensorDeviceClass.SPEED,
                native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
                suggested_display_precision=0,
                value=value(name),
            )
            for name in ("avg_speed", "max_speed")
        ),
    ]


def _first_of_month(log: TripLog) -> date:
    return log.day.replace(day=1)


SENSORS: tuple[TripLogSensorDescription, ...] = (
    *_summary_sensors("today", lambda log: log.today, lambda log: log.day),
    TripLogSensorDescription(
        key="today_trips",
        state_class=SensorStateClass.TOTAL,
        value=lambda log: len(log.trips_today),
        period_start=lambda log: log.day,
        attributes=lambda log: {"trips": [_trip_as_dict(t) for t in log.trips_today]},
    ),
    *_summary_sensors("month", lambda log: log.month, _first_of_month),
    TripLogSensorDescription(
        key="month_trips",
        state_class=SensorStateClass.TOTAL,
        value=lambda log: log.month_trip_count,
        period_start=_first_of_month,
        attributes=lambda log: {
            "days": {day.isoformat(): count for day, count in log.trips_per_day}
        },
    ),
    TripLogSensorDescription(
        key="average_per_day",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        suggested_display_precision=1,
        value=lambda log: round(log.month.distance / log.day.day, 1),
    ),
    TripLogSensorDescription(
        key="month_forecast",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        suggested_display_precision=0,
        value=lambda log: round(
            log.month.distance
            / log.day.day
            * monthrange(log.day.year, log.day.month)[1]
        ),
    ),
    TripLogSensorDescription(
        key="last_trip_start",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=lambda log: log.last_trip.start if log.last_trip else None,
    ),
    *_summary_sensors(
        "last_trip", lambda log: log.last_trip.values if log.last_trip else None, None
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TripLogConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        TripLogSensor(entry.runtime_data, kia, description)
        for kia in async_get_vehicles(hass).values()
        for description in SENSORS
    )


class TripLogSensor(TripLogEntity, SensorEntity):
    """One value of the trip log."""

    entity_description: TripLogSensorDescription
    _unrecorded_attributes = frozenset({"trips", "days"})

    def __init__(self, coordinator, kia, description: TripLogSensorDescription) -> None:
        super().__init__(coordinator, kia, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | datetime | None:
        return self.entity_description.value(self.trip_log)

    @property
    def last_reset(self) -> datetime | None:
        if (period_start := self.entity_description.period_start) is None:
            return None
        return dt_util.start_of_local_day(period_start(self.trip_log))

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if (attributes := self.entity_description.attributes) is None:
            return None
        return attributes(self.trip_log)
