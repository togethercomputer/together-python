import pytest

from together.utils.tools import convert_bytes


@pytest.mark.parametrize(
    "num, expected",
    [
        (0, "0.0 B"),
        (1023, "1023.0 B"),
        (1024, "1.0 KB"),
        (1536, "1.5 KB"),
        (1024**2, "1.0 MB"),
        (1024**3, "1.0 GB"),
        (1024**5, "1.0 PB"),
    ],
)
def test_convert_bytes_exact_units(num: float, expected: str) -> None:
    assert convert_bytes(num) == expected


@pytest.mark.parametrize(
    "num, expected",
    [
        # These round up to 1024.0 in their own unit, so they must roll over.
        (1023.95, "1.0 KB"),
        (1024**2 - 1, "1.0 MB"),
        (1024**3 - 1, "1.0 GB"),
        (1024**4 - 1, "1.0 TB"),
        (1024**5 - 1, "1.0 PB"),
    ],
)
def test_convert_bytes_rolls_over_when_rounding_reaches_1024(
    num: float, expected: str
) -> None:
    assert convert_bytes(num) == expected


def test_convert_bytes_just_below_rollover_keeps_unit() -> None:
    assert convert_bytes(1023.9 * 1024) == "1023.9 KB"


def test_convert_bytes_largest_unit_is_not_rolled_over() -> None:
    assert convert_bytes(1023.96 * 1024**5) == "1024.0 PB"
    assert convert_bytes(1024**6) is None
