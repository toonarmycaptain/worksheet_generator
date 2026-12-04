"""Tests for the odd and even data: whether a whole number is even or odd."""

import pytest

from core.odd_even.data import Parity, parity


@pytest.mark.parametrize(
    ("number", "expected"),
    [
        (0, Parity.EVEN),
        (1, Parity.ODD),
        (2, Parity.EVEN),
        (125, Parity.ODD),
        (510, Parity.EVEN),
        (1_000_000, Parity.EVEN),
        (999_999, Parity.ODD),
    ],
)
def test_parity(number: int, expected: Parity) -> None:
    """``parity`` is odd for a number with a remainder when halved, and even for 0."""
    assert parity(number) is expected
