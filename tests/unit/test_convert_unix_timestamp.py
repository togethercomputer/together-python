import time

import pytest

from together.utils.tools import convert_unix_timestamp

requires_tzset = pytest.mark.skipif(
    not hasattr(time, "tzset"), reason="time.tzset is not available on this platform"
)


@pytest.fixture
def set_local_timezone(monkeypatch):
    """Change the process-local timezone and restore it after the test."""

    def _set(tz_name: str) -> None:
        monkeypatch.setenv("TZ", tz_name)
        time.tzset()

    yield _set

    monkeypatch.undo()
    time.tzset()


@requires_tzset
@pytest.mark.parametrize(
    "tz_name",
    ["UTC", "America/Chicago", "Asia/Kolkata", "Pacific/Auckland"],
)
@pytest.mark.parametrize(
    "timestamp, expected",
    [
        (0, "1970-01-01T00:00:00.000000Z"),
        (1700000000, "2023-11-14T22:13:20.000000Z"),
    ],
)
def test_convert_unix_timestamp_is_utc_regardless_of_local_timezone(
    set_local_timezone, tz_name, timestamp, expected
):
    # The returned string ends in "Z" (UTC), so it must be rendered in UTC no
    # matter which timezone the machine running the CLI is set to.
    set_local_timezone(tz_name)
    assert convert_unix_timestamp(timestamp) == expected
