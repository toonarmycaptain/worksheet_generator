"""
Tests for unit fractions' pictures: wholes cut into equal parts and groups, the lines that cut
them, wholes cut into unequal parts, and models of the same whole.

Where it's scripted, ``random.choice`` returns the last item, ``random.sample`` takes the first
items, so nothing is shuffled, and ``random.random`` returns the case's number.
"""

from fractions import Fraction

import pytest

from core.drawn_objects import DrawnObject
from core.fraction_models.area_models import (
    Circle,
    Grid,
    RadialPartition,
    RegularPolygon,
    SlicedCircle,
    Split,
    Strip,
    uneven_sizes,
)
from core.fraction_models.object_groups import ObjectGroup
from core.unit_fractions.data import Representation
from core.unit_fractions.pictures import (
    can_cut_unequally,
    can_pair,
    can_show,
    cut_lines,
    equal_splits,
    grid_shapes,
    per_row,
    picture,
    same_whole_models,
    two_rows,
    unequal_split,
    wide_grid,
)
from tests.helpers import choose_last, random_always_returns, sample_first

STRIP, GRID, CIRCLE, OTHER, GROUP, NONE = Representation
THREE_UNEVEN = (Fraction(2, 9), Fraction(1, 3), Fraction(4, 9))


def _equal(parts: int) -> tuple[Fraction, ...]:
    """Return ``parts`` equal sizes."""
    return (Fraction(1, parts),) * parts


@pytest.mark.parametrize(
    ("rep", "parts", "expected"),
    [
        (STRIP, 7, [Strip(_equal(7))]),
        (STRIP, 25, []),  # too many for one of two side by side
        (GRID, 12, [Grid(2, 6), Grid(3, 4)]),  # no more rows than columns
        (GRID, 7, []),  # a prime makes no grid of 2 rows or more
        (CIRCLE, 5, [RadialPartition(Circle(), _equal(5))]),
        (CIRCLE, 17, []),
        (GROUP, 4, []),  # not an area representation
        (NONE, 4, []),
        (STRIP, 1, []),  # fewer than 2 parts
    ],
)
def test_equal_splits(rep: Representation, parts: int, expected: list[Split]) -> None:
    """The ways each area representation cuts a whole into equal parts."""
    assert equal_splits(rep, parts) == expected


def test_equal_splits_other_shapes() -> None:
    """Other shapes cut into 7 equal parts: each one of them cut so."""
    assert [split.parts for split in equal_splits(OTHER, 7)] == [7, 7, 7, 7]


@pytest.mark.parametrize(
    ("parts", "expected"),
    [(4, [(2, 2)]), (8, [(2, 4)]), (16, [(2, 8), (4, 4)]), (7, []), (25, [])],
)
def test_grid_shapes(parts: int, expected: list[tuple[int, int]]) -> None:
    """Grids of 2 rows or more, no more rows than columns, small enough for a choice."""
    assert grid_shapes(parts) == expected


@pytest.mark.parametrize(
    ("rep", "parts", "expected"),
    [
        (GROUP, 2, True),
        (GROUP, 24, True),
        (GROUP, 25, False),
        (GROUP, 1, False),
        (GRID, 7, False),
        (GRID, 6, True),
        (NONE, 4, False),
    ],
)
def test_can_show(rep: Representation, parts: int, expected: bool) -> None:
    """A representation shows a whole of that many equal parts, or a group of that many."""
    assert can_show(rep, parts) == expected


@pytest.mark.parametrize(
    ("rep", "parts", "expected"),
    [
        (STRIP, 3, Strip(_equal(3))),
        (GROUP, 3, ObjectGroup(DrawnObject.XYLOPHONE, 3, 3, frozenset({0}))),
    ],
)
def test_picture(
    rep: Representation, parts: int, expected: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A whole cut a way ``equal_splits`` allows, or a group of a kind drawn at random."""
    choose_last(monkeypatch)

    shown = picture(rep, parts, frozenset({0}))

    assert (shown if isinstance(shown, ObjectGroup) else shown.split) == expected


@pytest.mark.parametrize(
    ("count", "expected"),
    [(5, 5), (8, 8), (9, 5), (16, 8), (17, 6), (24, 8)],
)
def test_per_row(count: int, expected: int) -> None:
    """One row of up to 8, else rows as even as they can be."""
    assert per_row(count) == expected


@pytest.mark.parametrize(
    ("split", "expected"),
    [
        (Strip(_equal(6)), 5),  # lines across a strip
        (Grid(2, 3), 3),  # 1 across and 2 down
        (RadialPartition(Circle(), _equal(6)), 3),  # lines through the middle
        (RadialPartition(Circle(), _equal(5)), None),  # an odd number of parts
        (RadialPartition(RegularPolygon(3), _equal(6)), None),  # no cut meets one opposite
        (RadialPartition(RegularPolygon(6), _equal(6)), 3),
        (RadialPartition(Circle(), THREE_UNEVEN), None),
        (SlicedCircle(4), None),
    ],
)
def test_cut_lines(split: Split, expected: int | None) -> None:
    """The straight lines a student might count instead of the parts."""
    assert cut_lines(split) == expected


@pytest.mark.parametrize(
    ("rep", "parts", "expected"),
    [
        (STRIP, 2, True),
        (STRIP, 12, True),
        (STRIP, 13, False),
        (GRID, 2, False),  # two rows of one part each are halves
        (GRID, 3, True),
        (GROUP, 4, False),
        (NONE, 4, False),
    ],
)
def test_can_cut_unequally(rep: Representation, parts: int, expected: bool) -> None:
    """Every area representation up to 12 parts, but a grid needs 3."""
    assert can_cut_unequally(rep, parts) == expected


@pytest.mark.parametrize(
    ("rep", "parts", "expected"),
    [
        (STRIP, 3, Strip(THREE_UNEVEN)),
        # a circle of 3 to 6 parts can be sliced across, the last way
        (CIRCLE, 3, SlicedCircle(3, horizontal=False)),
        (CIRCLE, 7, RadialPartition(Circle(), uneven_sizes(7))),
        # a rectangle of two rows: its top row the largest number of parts but half
        (GRID, 4, two_rows(3, 1)),
    ],
)
def test_unequal_split(
    rep: Representation, parts: int, expected: Split, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A whole cut into unequal parts, one of several ways."""
    choose_last(monkeypatch)
    sample_first(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    assert unequal_split(rep, parts) == expected


def test_unequal_split_shapes(monkeypatch: pytest.MonkeyPatch) -> None:
    """Another shape cut unequally: a hexagon in stripes, the last way, or from its centre."""
    choose_last(monkeypatch)
    sample_first(monkeypatch)

    found = unequal_split(OTHER, 3)

    assert (found.parts, found.equal_parts) == (3, False)


@pytest.mark.parametrize(
    ("top", "bottom", "equal"),
    [(3, 1, False), (2, 2, True), (1, 2, False)],
)
def test_two_rows(top: int, bottom: int, equal: bool) -> None:
    """Two rows of a rectangle cut into different numbers of parts are unequal."""
    cut = two_rows(top, bottom)

    assert (cut.parts, cut.equal_parts) == (top + bottom, equal)


def test_wide_grid() -> None:
    """Rows of equal parts of the rectangle ``two_rows`` cuts."""
    assert wide_grid(2, 3).sizes == _equal(6)


@pytest.mark.parametrize(
    ("rep", "parts", "expected"),
    [
        (STRIP, 2, True),
        (CIRCLE, 12, True),
        (GRID, 3, False),  # unequal, but no grid of equal thirds
        (GRID, 4, True),
        (OTHER, 7, False),  # no outline cuts into 7 parts of one shape
        (OTHER, 6, True),
        (OTHER, 13, False),  # more unequal parts than are easy to tell apart
        (GROUP, 4, False),
    ],
)
def test_can_pair(rep: Representation, parts: int, expected: bool) -> None:
    """Two models of one whole, one cut equally and one not."""
    assert can_pair(rep, parts) == expected


@pytest.mark.parametrize(
    ("rep", "parts", "equal", "unequal", "expected"),
    [
        (
            # the same equal strip twice; the unequal sizes turned
            STRIP,
            3,
            2,
            1,
            ((Strip(_equal(3)), Strip(_equal(3))), (Strip(THREE_UNEVEN),)),
        ),
        (
            # two unequal strips, each order of sizes different
            STRIP,
            3,
            1,
            2,
            (
                (Strip(_equal(3)),),
                (
                    Strip(THREE_UNEVEN),
                    Strip((Fraction(1, 3), Fraction(4, 9), Fraction(2, 9))),
                ),
            ),
        ),
        (
            # a circle's second unequal cut sliced across
            CIRCLE,
            3,
            1,
            2,
            (
                (RadialPartition(Circle(), _equal(3)),),
                (RadialPartition(Circle(), THREE_UNEVEN), SlicedCircle(3, horizontal=True)),
            ),
        ),
        (
            # grids of each shape in turn; rectangles of two rows split differently
            GRID,
            4,
            1,
            2,
            ((wide_grid(2, 2),), (two_rows(1, 3), two_rows(3, 1))),
        ),
    ],
)
def test_same_whole_models(
    rep: Representation,
    parts: int,
    equal: int,
    unequal: int,
    expected: tuple[tuple[Split, ...], tuple[Split, ...]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Models of one whole, equal and unequal, no two unequal ones cut alike."""
    choose_last(monkeypatch)
    sample_first(monkeypatch)
    random_always_returns(monkeypatch, 0.0)

    assert same_whole_models(rep, parts, equal, unequal) == expected
