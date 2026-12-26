"""Setup dialog: nothing to enter, kia_uvo is already logged in."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .api import async_get_vehicles
from .const import DOMAIN


class TripLogConfigFlow(ConfigFlow, domain=DOMAIN):
    """Confirm the setup."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        vehicles = async_get_vehicles(self.hass)
        if not vehicles:
            return self.async_abort(reason="kia_not_ready")
        if user_input is not None:
            return self.async_create_entry(title="Kia Trip Log", data={})
        names = ", ".join(kia.vehicle.name for kia in vehicles.values())
        return self.async_show_form(
            step_id="user", description_placeholders={"vehicles": names}
        )
