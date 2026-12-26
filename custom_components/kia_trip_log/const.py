"""Constants."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "kia_trip_log"
KIA_DOMAIN = "kia_uvo"

UPDATE_INTERVAL = timedelta(hours=1)
RETRY_INTERVAL = timedelta(minutes=5)

# How often the engine state already known to kia_uvo is looked at (no request).
ENGINE_CHECK_INTERVAL = timedelta(seconds=30)
# The server needs a moment until a finished trip shows up: ask again after
# these seconds until the trip is there.
AFTER_TRIP_DELAYS = (120, 600, 1800)
