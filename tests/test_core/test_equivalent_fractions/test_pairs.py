"""
Tests for the pairs equivalent fractions questions are drawn from, and the usual mistakes made
from them.

``random.choice`` returns the last item, ``random.shuffle`` reverses the list, and
``random.sample`` takes the first items, so a sheet's larger denominators are the smallest.
"""

from collections.abc import Callable, Sequence
from fractions import Fraction

import pytest

from core.equivalent_fractions.pairs import (
    Pair,
    Pool,
    added,
    also_works,
    equivalents,
    fractions_from,
    has_proper_pair,
    is_whole,
    make_pool,
    one_off,
    other_part,
    over_rest,
    pick_pair,
    same_top,
    ticks_counted,
    top_doubled,
)
from core.written_numbers import FractionStyle, UnreducedFraction
from tests.helpers import choose_last, random_always_returns, reverse_shuffle, sample_first

DEFAULT = (2, 3, 4, 6, 8)
STACKED, SLASH, SLANTED = FractionStyle
# 2 and 3, and 12 primes past 24 that share no factor, before 100 and 150, which do
PRIMES_THEN_SHARING = (2, 3, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 100, 150)


def _f(numerator: int, denominator: int, style: FractionStyle = STACKED) -> UnreducedFraction:
    """Return a fraction as written."""
    return UnreducedFraction(numerator, denominator, style)


@pytest.mark.parametrize(
    ("denominators", "expected"),
    [
        ((2, 4), Pool(((_f(1, 2), _f(2, 4)),), ((_f(2, 2), _f(4, 4)),))),
        ((2, 3), Pool((), ((_f(2, 2), _f(3, 3)),))),  # no pair short of a whole
        (
            (2, 3, 6),
            Pool(
                ((_f(1, 2), _f(3, 6)), (_f(1, 3), _f(2, 6)), (_f(2, 3), _f(4, 6))),
                ((_f(2, 2), _f(3, 3)), (_f(2, 2), _f(6, 6)), (_f(3, 3), _f(6, 6))),
            ),
        ),
    ],
)
def test_make_pool(denominators: Sequence[int], expected: Pool) -> None:
    assert make_pool(denominators) == expected


@pytest.mark.parametrize(
    ("denominators", "sample", "expected"),
    [
        # the denominators listed, as each one's whole: up to 24 all, and 12 of the rest, here
        # the smallest
        (tuple(range(20, 40)), True, list(range(20, 37))),
        (tuple(range(20, 40)), False, list(range(20, 37))),
        # the 12 listed share no factor, so 100 and 150, which do, are added
        (PRIMES_THEN_SHARING, True, list(PRIMES_THEN_SHARING)),
        (PRIMES_THEN_SHARING, False, list(PRIMES_THEN_SHARING)),
    ],
)
def test_make_pool_lists_some_large_denominators(
    denominators: Sequence[int], sample: bool, expected: list[int], monkeypatch: pytest.MonkeyPatch
) -> None:
    sample_first(monkeypatch)
    pool = make_pool(denominators, sample=sample)
    assert sorted({each.denominator for pair in pool.wholes for each in pair}) == expected


@pytest.mark.parametrize(
    ("denominators", "expected"),
    [((2, 4), True), ((2, 3), False), ((5, 7, 35), True)],
)
def test_has_proper_pair(denominators: Sequence[int], expected: bool) -> None:
    assert has_proper_pair(denominators) is expected


HALVES = (_f(1, 2), _f(2, 4))
THIRDS = (_f(1, 3), _f(2, 6))
WHOLES = (_f(2, 2), _f(4, 4))


@pytest.mark.parametrize(
    ("used", "drawn", "expected", "expected_used"),
    [
        # the largest value of the pairs short of a whole
        (set(), 0.99, (_f(1, 2, SLASH), _f(2, 4, SLASH)), {frozenset(HALVES)}),
        # the wholes one time in 10
        (set(), 0.0, (_f(2, 2, SLASH), _f(4, 4, SLASH)), {frozenset(WHOLES)}),
        # a pair used is left while others aren't
        (
            {frozenset(HALVES)},
            0.99,
            (_f(1, 3, SLASH), _f(2, 6, SLASH)),
            {frozenset(HALVES), frozenset(THIRDS)},
        ),
        (
            {frozenset(HALVES), frozenset(THIRDS), frozenset(WHOLES)},
            0.99,
            (_f(1, 2, SLASH), _f(2, 4, SLASH)),
            {frozenset(HALVES), frozenset(THIRDS), frozenset(WHOLES)},
        ),
    ],
)
def test_pick_pair(
    used: set[frozenset[UnreducedFraction]],
    drawn: float,
    expected: Pair,
    expected_used: set[frozenset[UnreducedFraction]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    choose_last(monkeypatch)
    random_always_returns(monkeypatch, drawn)
    picked = pick_pair((HALVES, THIRDS, WHOLES), SLASH, used)
    assert (picked, [each.style for each in picked], used) == (
        expected,
        [SLASH, SLASH],
        expected_used,
    )


@pytest.mark.parametrize(
    ("fraction", "expected"),
    [
        (_f(2, 4), [_f(1, 2), _f(3, 6), _f(4, 8)]),
        (_f(1, 3), [_f(2, 6)]),
        (_f(4, 4, SLASH), [_f(2, 2, SLASH), _f(3, 3, SLASH), _f(6, 6, SLASH), _f(8, 8, SLASH)]),
    ],
)
def test_equivalents(fraction: UnreducedFraction, expected: list[UnreducedFraction]) -> None:
    """The fractions equal to one, over the other denominators, in its style."""
    found = equivalents(fraction, DEFAULT)
    assert (found, [each.style for each in found]) == (
        expected,
        [each.style for each in expected],
    )


@pytest.mark.parametrize(
    ("fraction", "besides", "expected"),
    [
        (_f(2, 4), (4, 8), (_f(1, 2), _f(3, 6), _f(5, 10), _f(6, 12))),
        (_f(1, 3), (3, 6), (_f(3, 9), _f(4, 12))),
    ],
)
def test_also_works(
    fraction: UnreducedFraction, besides: Sequence[int], expected: tuple[UnreducedFraction, ...]
) -> None:
    """The other ways to divide a whole into 2 to 12 parts and show a fraction."""
    assert also_works(fraction, besides=besides) == expected


@pytest.mark.parametrize(
    ("mistake", "args", "expected"),
    [
        (same_top, (_f(4, 6), DEFAULT), [(4, 4), (4, 8)]),
        # one part fewer and more, in reverse, never 0 or past the whole
        (one_off, (_f(4, 6),), [(5, 6), (3, 6)]),
        (one_off, (_f(1, 6),), [(2, 6)]),
        (one_off, (_f(6, 6),), [(5, 6)]),
        (added, (_f(2, 4), 6), [(4, 6)]),
        (added, (_f(3, 4), 2), [(1, 2)]),  # taken from both
        (added, (_f(1, 4), 2), []),  # nothing would be left on top
        (added, (_f(4, 4), 6), []),  # a whole stays a whole
        (other_part, (_f(1, 4),), [(3, 4)]),
        (other_part, (_f(4, 4),), []),
        (over_rest, (_f(1, 4),), [(1, 3)]),
        (over_rest, (_f(4, 4),), []),
        (top_doubled, (_f(1, 4),), [(2, 4)]),
        (top_doubled, (_f(3, 4),), []),  # past the whole
        (ticks_counted, (_f(1, 3),), [(2, 4)]),
    ],
)
def test_mistakes(
    mistake: Callable[..., list[tuple[int, int]]],
    args: tuple[object, ...],
    expected: list[tuple[int, int]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reverse_shuffle(monkeypatch)
    assert mistake(*args) == expected


def test_fractions_from() -> None:
    """Repeats, values already taken, a top number below 1 and parts that don't fit are left
    out."""
    candidates = [(1, 2), (2, 4), (0, 3), (3, 4), (1, 2), (2, 12)]
    found = fractions_from(
        candidates, SLASH, besides=(Fraction(3, 4),), fits=lambda parts: parts <= 8
    )
    assert (found, found[0].style) == ([_f(1, 2)], SLASH)


@pytest.mark.parametrize(("fraction", "expected"), [(_f(4, 4), True), (_f(3, 4), False)])
def test_is_whole(fraction: UnreducedFraction, expected: bool) -> None:
    assert is_whole(fraction) is expected
