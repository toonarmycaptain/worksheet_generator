"""
Tests for choosing a fraction sheet's answers.

``random.choice`` returns the last item, so the largest denominator is drawn, and then the last
of its fractions; ``random.random`` returns the case's number, so 0.0 draws a whole when one is
left beside other fractions, and 0.99 doesn't.
"""

from collections.abc import Sequence

import pytest

from core.fraction_models.answers import pick_answer
from core.written_numbers import UnreducedFraction
from tests.helpers import choose_last, random_always_returns


@pytest.mark.parametrize(
    ("answers", "drawn", "expected"),
    [
        # fourths, short of a whole
        (
            (UnreducedFraction(1, 2), UnreducedFraction(2, 2), UnreducedFraction(1, 4)),
            0.99,
            UnreducedFraction(1, 4),
        ),
        (
            (UnreducedFraction(1, 4), UnreducedFraction(3, 4), UnreducedFraction(4, 4)),
            0.99,
            UnreducedFraction(3, 4),
        ),
        # the whole one time in 10
        (
            (UnreducedFraction(1, 4), UnreducedFraction(3, 4), UnreducedFraction(4, 4)),
            0.0,
            UnreducedFraction(4, 4),
        ),
        # fourths have only their whole left, so halves are drawn, even for the whole's share
        ((UnreducedFraction(1, 2), UnreducedFraction(4, 4)), 0.99, UnreducedFraction(1, 2)),
        ((UnreducedFraction(1, 2), UnreducedFraction(4, 4)), 0.0, UnreducedFraction(1, 2)),
        # only wholes left: the largest denominator's
        ((UnreducedFraction(2, 2), UnreducedFraction(4, 4)), 0.99, UnreducedFraction(4, 4)),
    ],
)
def test_pick_answer(
    answers: Sequence[UnreducedFraction],
    drawn: float,
    expected: UnreducedFraction,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    choose_last(monkeypatch)
    random_always_returns(monkeypatch, drawn)
    assert pick_answer(answers, 0.1) == expected
