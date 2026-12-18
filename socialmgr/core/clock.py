"""The current time, in one place.

``SOCIALMGR_FAKE_NOW`` (an ISO time with offset) pins the clock for the end-to-end test servers,
whose fixture data ends on a fixed date: without it, those tests would drift as real days pass
(experiments that ran out, gaps that grow). Time still moves forward from the pinned instant, so a
run started from the browser shows real step timings. Nothing outside the tests sets it.
"""

import os
import time
from datetime import UTC, datetime, timedelta

_STARTED = time.monotonic()


def now() -> datetime:
    """The current time, timezone-aware UTC."""
    pinned = os.environ.get("SOCIALMGR_FAKE_NOW")
    if not pinned:
        return datetime.now(UTC)
    return datetime.fromisoformat(pinned).astimezone(UTC) + timedelta(seconds=time.monotonic() - _STARTED)
