"""
The fractions equivalent fractions questions are about: pairs of equivalent fractions over a
sheet's denominators, and the fractions the usual mistakes make from them.

A pair is two fractions with different denominators and the same value, short of a whole, or
two wholes, such as 4/4 and 8/8. Every choice is made directly from the pairs that fit, so a
question is never drawn again for failing to fit.
"""

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from functools import cache
from itertools import combinations
from math import gcd

from core.written_numbers import FractionStyle, UnreducedFraction

# Denominators up to this are all listed with every pair they make: no picture shows more parts
LISTED_MOST = 24
# Of a sheet's denominators past LISTED_MOST, at most this many are listed, chosen at random,
# where repeats are rare anyway
SAMPLED_MOST = 12
WHOLE_SHARE = 0.1  # of pairs, those of wholes, such as 4/4 and 8/8, when a sheet allows them
DIVIDE_MOST_PARTS = 12  # the most equal parts a student is asked to divide a whole or a line into

type Pair = tuple[UnreducedFraction, UnreducedFraction]


@dataclass(frozen=True)
class Pool:
    """
    The pairs a sheet's questions are drawn from, each in order of denominator: ``proper`` pairs
    short of a whole, and ``wholes``.
    """

    proper: tuple[Pair, ...]
    wholes: tuple[Pair, ...]

    @property
    def pairs(self) -> tuple[Pair, ...]:
        """Every pair, proper and whole."""
        return (*self.proper, *self.wholes)


def make_pool(denominators: Sequence[int], sample: bool = True) -> Pool:
    """
    Return the pairs over ``denominators``: every pair of those up to ``LISTED_MOST``, and of up
    to ``SAMPLED_MOST`` larger ones, chosen at random, or with ``sample`` false, the smallest.
    When those make no proper pair but the larger ones can, two that share a factor are added.
    """
    small = sorted(each for each in set(denominators) if each <= LISTED_MOST)
    large = sorted(each for each in set(denominators) if each > LISTED_MOST)
    if sample:
        listed = small + sorted(random.sample(large, min(SAMPLED_MOST, len(large))))
    else:
        listed = small + large[:SAMPLED_MOST]
    if not _proper_pairs(tuple(listed)):
        sharing = _sharing_pair(large)
        if sharing is not None:
            listed = sorted({*listed, *sharing})
    return Pool(_proper_pairs(tuple(listed)), _whole_pairs(tuple(listed)))


def has_proper_pair(denominators: Sequence[int]) -> bool:
    """Return whether two of ``denominators`` make a pair short of a whole: whether two share a
    factor, as 4 and 6 share 2 (1/2 = 2/4 = 3/6)."""
    return bool(make_pool(denominators, sample=False).proper)


def pick_pair(
    pairs: Sequence[Pair],
    style: FractionStyle,
    used: set[frozenset[UnreducedFraction]],
    whole_share: float = WHOLE_SHARE,
) -> Pair:
    """
    Return one of ``pairs``, in ``style``, its value drawn first, each with even chance, then a
    pair of that value: a pair of wholes only ``whole_share`` of the time while others are left.
    A pair in ``used`` is drawn only when every pair is; the pair drawn joins ``used``.
    """
    fresh = [pair for pair in pairs if frozenset(pair) not in used] or list(pairs)
    proper = [pair for pair in fresh if pair[0].numerator != pair[0].denominator]
    wholes = [pair for pair in fresh if pair[0].numerator == pair[0].denominator]
    if proper and wholes:
        fresh = wholes if random.random() < whole_share else proper
    values = sorted({pair[0].value for pair in fresh})
    value = random.choice(values)
    first, second = random.choice([pair for pair in fresh if pair[0].value == value])
    used.add(frozenset((first, second)))
    return styled(first, style), styled(second, style)


def styled(fraction: UnreducedFraction, style: FractionStyle) -> UnreducedFraction:
    """Return ``fraction`` written in ``style``."""
    return UnreducedFraction(fraction.numerator, fraction.denominator, style)


def equivalents(
    fraction: UnreducedFraction, denominators: Sequence[int]
) -> list[UnreducedFraction]:
    """Return the fractions over ``denominators``, other than ``fraction``'s own, equal to it, in
    its style, in order of denominator."""
    value = fraction.value
    return [
        UnreducedFraction(value.numerator * parts // value.denominator, parts, fraction.style)
        for parts in sorted(set(denominators))
        if parts != fraction.denominator and parts % value.denominator == 0
    ]


def also_works(
    fraction: UnreducedFraction, *, besides: Sequence[int]
) -> tuple[UnreducedFraction, ...]:
    """Return the fractions equal to ``fraction`` over 2 to ``DIVIDE_MOST_PARTS`` parts, other
    than over ``besides``: the other ways a student can divide a whole to show it."""
    found = equivalents(fraction, range(2, DIVIDE_MOST_PARTS + 1))
    return tuple(each for each in found if each.denominator not in besides)


def is_whole(fraction: UnreducedFraction) -> bool:
    """Return whether ``fraction`` is a whole, such as 4/4."""
    return fraction.numerator == fraction.denominator


# --- the usual mistakes, as (numerator, denominator)


def same_top(fraction: UnreducedFraction, denominators: Sequence[int]) -> list[tuple[int, int]]:
    """Return ``fraction``'s numerator over each other denominator it fits: 4/8 and 4/4 for 4/6,
    the mistake of keeping the top number."""
    top = fraction.numerator
    return [
        (top, parts)
        for parts in sorted(set(denominators))
        if parts != fraction.denominator and parts >= top
    ]


def one_off(fraction: UnreducedFraction) -> list[tuple[int, int]]:
    """Return ``fraction`` with one part fewer and one more, in a random order: 3/6 and 5/6 for
    4/6."""
    top, parts = fraction.numerator, fraction.denominator
    found = [(top - 1, parts), (top + 1, parts)]
    random.shuffle(found)
    return [(numerator, bottom) for numerator, bottom in found if 0 < numerator <= bottom]


def added(fraction: UnreducedFraction, parts: int) -> list[tuple[int, int]]:
    """Return ``fraction`` with the same number added to its top and bottom to make ``parts``,
    or taken from both: 4/6 for 2/4 in sixths. A whole stays a whole that way, so it has none."""
    top = fraction.numerator + parts - fraction.denominator
    if is_whole(fraction) or not 0 < top < parts:
        return []
    return [(top, parts)]


def other_part(fraction: UnreducedFraction) -> list[tuple[int, int]]:
    """Return the part of the whole that ``fraction`` leaves: 3/4 for 1/4."""
    rest = fraction.denominator - fraction.numerator
    return [(rest, fraction.denominator)] if rest else []


def over_rest(fraction: UnreducedFraction) -> list[tuple[int, int]]:
    """Return ``fraction``'s parts over the parts left: 1/3 for 1/4, reading 1 shaded and 3
    not."""
    rest = fraction.denominator - fraction.numerator
    return [(fraction.numerator, rest)] if rest else []


def top_doubled(fraction: UnreducedFraction) -> list[tuple[int, int]]:
    """Return ``fraction`` with only its top number scaled, as if to the other fraction's: 2/4
    for 1/4 and 2/8."""
    top = fraction.numerator * 2
    return [(top, fraction.denominator)] if top <= fraction.denominator else []


def ticks_counted(fraction: UnreducedFraction) -> list[tuple[int, int]]:
    """Return a point's tick counted from 1, over the ticks: 2/4 for a point at 1/3 on a line
    of thirds, the second of its four ticks."""
    return [(fraction.numerator + 1, fraction.denominator + 1)]


def fractions_from(
    candidates: Sequence[tuple[int, int]],
    style: FractionStyle,
    *,
    besides: Sequence[Fraction] = (),
    fits: Callable[[int], bool] = lambda _: True,
) -> list[UnreducedFraction]:
    """Return ``candidates`` as fractions in ``style``, leaving out repeats, values among
    ``besides`` or another's, numbers below 1, and denominators ``fits`` doesn't allow."""
    taken = set(besides)
    found = []
    for top, parts in candidates:
        if top < 1 or parts < 1 or not fits(parts):
            continue
        fraction = UnreducedFraction(top, parts, style)
        if fraction.value not in taken:
            taken.add(fraction.value)
            found.append(fraction)
    return found


# --- listing


@cache
def _proper_pairs(denominators: tuple[int, ...]) -> tuple[Pair, ...]:
    """Return every pair short of a whole over ``denominators``, worked out once for each."""
    found: list[Pair] = []
    for first, second in combinations(sorted(denominators), 2):
        shared = gcd(first, second)
        for bottom in range(2, shared + 1):
            if shared % bottom:
                continue
            for top in range(1, bottom):
                if gcd(top, bottom) == 1:
                    found.append(
                        (
                            UnreducedFraction(top * first // bottom, first),
                            UnreducedFraction(top * second // bottom, second),
                        )
                    )
    return tuple(found)


@cache
def _whole_pairs(denominators: tuple[int, ...]) -> tuple[Pair, ...]:
    """Return every pair of wholes over ``denominators``, such as 4/4 and 8/8."""
    return tuple(
        (UnreducedFraction(first, first), UnreducedFraction(second, second))
        for first, second in combinations(sorted(denominators), 2)
    )


def _sharing_pair(denominators: Sequence[int]) -> tuple[int, int] | None:
    """Return the first two of ``denominators``, in order, that share a factor, or ``None``."""
    for first, second in combinations(sorted(denominators), 2):
        if gcd(first, second) > 1:
            return first, second
    return None
