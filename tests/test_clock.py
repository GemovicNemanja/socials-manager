"""The shared clock: real UTC time, unless the end-to-end servers pin it."""

from datetime import UTC, datetime, timedelta

import pytest

from socialmgr.core import clock


def test_real_time_unless_pinned(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SOCIALMGR_FAKE_NOW", raising=False)
    assert abs(clock.now() - datetime.now(UTC)) < timedelta(seconds=5)
    assert clock.now().tzinfo is not None


def test_pinned_time_moves_forward_from_the_pin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SOCIALMGR_FAKE_NOW", "2026-11-25T12:00:00+00:00")
    first, second = clock.now(), clock.now()
    pin = datetime(2026, 11, 25, 12, tzinfo=UTC)
    assert pin <= first <= second < pin + timedelta(days=1) and first.tzinfo == UTC
