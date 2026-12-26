"""Test setup with a stand-in for kia_uvo. All values are invented."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.config_entries import ConfigEntryState


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations):
    return


@pytest.fixture
def mock_bluetooth_adapters():
    """Not needed here; the original breaks with newer Bluetooth libraries."""


class NoDataFound(Exception):
    """Same name as in the library."""


def summary(distance, drive=10, idle=1, avg=40.0, top=100, **extra):
    return NS(
        distance=distance,
        drive_time=drive,
        idle_time=idle,
        avg_speed=avg,
        max_speed=top,
        **extra,
    )


class FakeManager:
    """Answers trip queries from `days` = {yyyymmdd: [(hhmmss, km), ...]}."""

    def __init__(self):
        self.vehicle = NS(
            id="vehicle-1", VIN="TESTVIN", name="Demo", model="Demo",
            engine_is_running=False, month_trip_info=None, day_trip_info=None,
        )  # fmt: skip
        self.vehicles = {"vehicle-1": self.vehicle}
        self.token = NS(valid_until=datetime.now(UTC) + timedelta(days=9999))
        self.days = {}
        self.calls = []
        self.error = None

    def update_month_trip_info(self, vehicle_id, month):
        self.calls.append(month)
        if self.error:
            raise self.error
        days = {d: t for d, t in self.days.items() if d.startswith(month)}
        if not days:
            raise NoDataFound
        self.vehicle.month_trip_info = NS(
            summary=summary(sum(km for t in days.values() for _, km in t), 120),
            day_list=[NS(yyyymmdd=d, trip_count=len(t)) for d, t in days.items()],
        )

    def update_day_trip_info(self, vehicle_id, day):
        self.calls.append(day)
        trips = self.days.get(day)
        self.vehicle.day_trip_info = trips and NS(
            summary=summary(sum(km for _, km in trips)),
            trip_list=[summary(km, hhmmss=s) for s, km in reversed(trips)],
        )


@pytest.fixture
def kia(hass):
    manager = FakeManager()
    entry = MockConfigEntry(domain="kia_uvo", unique_id="kia")
    entry.add_to_hass(hass)
    entry.mock_state(hass, ConfigEntryState.LOADED)
    hass.config.components.add("kia_uvo")
    coordinator = NS(vehicle_manager=manager, async_check_and_refresh_token=AsyncMock())
    hass.data["kia_uvo"] = {"kia": coordinator}
    manager.coordinator = coordinator
    return manager


@pytest.fixture
async def berlin(hass):
    await hass.config.async_set_time_zone("Europe/Berlin")
