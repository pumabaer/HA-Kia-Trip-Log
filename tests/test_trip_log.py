"""Behaviour of the integration against the stand-in."""

from datetime import timedelta

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.kia_trip_log.const import DOMAIN
from custom_components.kia_trip_log.diagnostics import (
    async_get_config_entry_diagnostics,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er

pytestmark = pytest.mark.usefixtures("berlin")


async def setup(hass):
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def state(hass, key):
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"TESTVIN_{key}"
    )
    return hass.states.get(entity_id)


async def tick(hass, freezer, seconds):
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_values(hass, kia, freezer):
    freezer.move_to("2026-06-10 12:00:00+02:00")
    kia.days = {"20260602": [("080000", 90)], "20260610": [("070000", 4), ("093000", 6)]}
    entry = await setup(hass)
    assert entry.state is ConfigEntryState.LOADED
    assert state(hass, "today_distance").state == "10"
    assert state(hass, "today_trips").state == "2"
    assert len(state(hass, "today_trips").attributes["trips"]) == 2
    assert state(hass, "month_distance").state == "100"
    assert state(hass, "month_distance").attributes["last_reset"] == (
        "2026-06-01T00:00:00+02:00"
    )
    assert float(state(hass, "month_drive_time").state) == 2.0
    assert state(hass, "month_trips").state == "3"
    assert float(state(hass, "average_per_day").state) == 10
    assert float(state(hass, "month_forecast").state) == 300
    assert state(hass, "last_trip_start").state == "2026-06-10T07:30:00+00:00"
    assert state(hass, "last_trip_distance").state == "6"
    assert hass.states.get("sensor.demo_trip_log_distance_today")

    text = str(await async_get_config_entry_diagnostics(hass, entry))
    assert "TESTVIN" not in text and "vehicle-1" not in text


async def test_no_trips_this_month(hass, kia, freezer):
    freezer.move_to("2026-07-01 12:00:00+02:00")
    kia.days = {"20260629": [("180000", 7)]}
    await setup(hass)
    assert state(hass, "month_distance").state == "0"
    assert state(hass, "last_trip_distance").state == "7"
    # On the 1st last month is looked at again, but its day isn't read again.
    kia.calls.clear()
    await tick(hass, freezer, 3700)
    assert kia.calls == ["202607", "20260701", "202606"]
    # Once checked on a later day, only month and today are asked for.
    freezer.move_to("2026-07-02 12:00:00+02:00")
    await tick(hass, freezer, 1)
    kia.calls.clear()
    await tick(hass, freezer, 3700)
    assert kia.calls == ["202607", "20260702"]


async def test_no_trips_at_all(hass, kia, freezer):
    freezer.move_to("2026-07-01 12:00:00+02:00")
    await setup(hass)
    assert state(hass, "today_distance").state == "0"
    assert state(hass, "last_trip_start").state == "unknown"


async def test_last_month_is_not_searched_again(hass, kia, freezer):
    freezer.move_to("2026-07-02 12:00:00+02:00")
    await setup(hass)
    assert "202606" in kia.calls
    kia.calls.clear()
    await tick(hass, freezer, 3700)
    assert kia.calls == ["202607", "20260702"]
    # A new month: the month before has to be searched once.
    freezer.move_to("2026-08-02 12:00:00+02:00")
    kia.calls.clear()
    await tick(hass, freezer, 1)
    assert "202607" in kia.calls


async def test_late_trip_of_last_month(hass, kia, freezer):
    freezer.move_to("2026-07-01 00:01:00+02:00")
    await setup(hass)
    assert state(hass, "last_trip_start").state == "unknown"
    kia.days = {"20260630": [("235000", 5)]}
    await tick(hass, freezer, 3700)
    assert state(hass, "last_trip_distance").state == "5"


async def test_read_after_trip(hass, kia, freezer):
    freezer.move_to("2026-06-10 12:00:00+02:00")
    kia.days = {"20260610": [("070000", 4)]}
    await setup(hass)
    kia.vehicle.engine_is_running = True
    await tick(hass, freezer, 31)
    kia.vehicle.engine_is_running = False
    await tick(hass, freezer, 31)
    kia.calls.clear()
    await tick(hass, freezer, 121)
    assert kia.calls  # first try, trip not there yet
    kia.days["20260610"].append(("120500", 9))
    await tick(hass, freezer, 601)
    assert state(hass, "today_distance").state == "13"
    kia.calls.clear()
    await tick(hass, freezer, 1801)
    assert not kia.calls  # trip found, no further tries


async def test_midnight(hass, kia, freezer):
    freezer.move_to("2026-06-10 23:58:00+02:00")
    kia.days = {"20260610": [("070000", 4)]}
    await setup(hass)
    # A late trip, finished after the last read of that day.
    kia.days["20260610"].append(("235000", 5))
    await tick(hass, freezer, 131)
    assert state(hass, "today_distance").state == "0"
    assert state(hass, "month_distance").state == "9"
    assert state(hass, "last_trip_distance").state == "5"


@pytest.mark.parametrize("day", ["10", "30"])  # middle and end of the month
async def test_late_trip_after_midnight(hass, kia, freezer, day):
    freezer.move_to(f"2026-06-{day} 23:58:00+02:00")
    kia.days = {f"202606{day}": [("070000", 4)]}
    await setup(hass)
    await tick(hass, freezer, 131)
    assert state(hass, "last_trip_distance").state == "4"
    # The server lists the trip only after the read at midnight.
    kia.days[f"202606{day}"].append(("235000", 5))
    await tick(hass, freezer, 3700)
    assert state(hass, "last_trip_distance").state == "5"
    # Found: its day isn't read again.
    kia.calls.clear()
    await tick(hass, freezer, 3700)
    assert f"202606{day}" not in kia.calls


async def test_error_and_recovery(hass, kia, freezer):
    freezer.move_to("2026-06-10 12:00:00+02:00")
    kia.days = {"20260610": [("070000", 4)]}
    entry = await setup(hass)
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["last_error"] is None
    kia.error = RuntimeError("secret")
    await tick(hass, freezer, 3700)
    assert state(hass, "today_distance").state == "unavailable"
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["last_error"] == "RuntimeError"
    assert "secret" not in str(diagnostics)
    kia.error = None
    await tick(hass, freezer, 310)
    assert state(hass, "today_distance").state == "4"


async def test_kia_reload(hass, kia, freezer):
    freezer.move_to("2026-06-10 12:00:00+02:00")
    kia.days = {"20260610": [("070000", 4)]}
    await setup(hass)
    coordinators = hass.data.pop("kia_uvo")
    await tick(hass, freezer, 3700)
    assert state(hass, "today_distance").state == "unavailable"
    hass.data["kia_uvo"] = coordinators
    await tick(hass, freezer, 310)
    assert state(hass, "today_distance").state == "4"


async def test_token_only_renewed_when_expired(hass, kia, freezer):
    await setup(hass)
    kia.coordinator.async_check_and_refresh_token.assert_not_called()
    kia.token.valid_until = None
    await tick(hass, freezer, 3700)
    kia.coordinator.async_check_and_refresh_token.assert_called()


async def test_waits_for_kia(hass):
    entry = await setup(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_flow(hass, kia):
    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.FORM
    assert result["description_placeholders"] == {"vehicles": "Demo"}
    result = await flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    result = await flow.async_init(DOMAIN, context={"source": "user"})
    assert result["reason"] == "single_instance_allowed"


async def test_flow_without_kia(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert result["reason"] == "kia_not_ready"


async def test_button_and_unload(hass, kia, freezer):
    freezer.move_to("2026-06-10 12:00:00+02:00")
    entry = await setup(hass)
    kia.days = {"20260610": [("070000", 4)]}
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.demo_trip_log_read_trips_now"}, True
    )
    await tick(hass, freezer, 15)
    assert state(hass, "today_distance").state == "4"
    assert await hass.config_entries.async_unload(entry.entry_id)
