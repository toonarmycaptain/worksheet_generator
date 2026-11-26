"""
Tests for the figures equal shares questions cut: the ways each kind is cut into equal parts,
which representations draw each kind, uncut figures, and figures cut into unequal parts.
"""

from fractions import Fraction

import pytest

from core.fraction_models.area_models import Circle, RadialPartition, RegularPolygon, Split
from core.unit_fractions.data import Representation
from core.unit_fractions.figures import (
    FigureKind,
    can_cut_unequally,
    figure_kinds,
    uncut,
    unequal,
    ways,
)
from tests.helpers import choose_last, sample_first

STRIP, GRID, CIRCLE, OTHER, GROUP, NONE = Representation
SQUARE, RECTANGLE, TRIANGLE, HEXAGON, CIRCLE_FIGURE = FigureKind


@pytest.mark.parametrize(
    ("kind", "parts", "expected"),
    [
        (SQUARE, 2, ["2 columns", "2 rows", "2 triangles, along a diagonal"]),
        (SQUARE, 4, ["4 columns", "2 rows of 2", "4 rows", "4 triangles, along both diagonals"]),
        (
            SQUARE,
            8,
            [
                "8 columns",
                "2 rows of 4",
                "4 rows of 2",
                "8 rows",
                "4 small squares, each cut along a diagonal",
            ],
        ),
        # a rectangle's rows of fifths, sevenths and eighths are too thin to see
        (RECTANGLE, 5, ["5 columns"]),
        (RECTANGLE, 6, ["6 columns", "2 rows of 3", "3 rows of 2"]),
        (
            RECTANGLE,
            8,
            ["8 columns", "2 rows of 4", "4 rows of 2", "2 squares, each cut along both diagonals"],
        ),
        (TRIANGLE, 2, ["2 triangles, from a corner to the middle of the opposite side"]),
        (
            TRIANGLE,
            3,
            [
                "3 triangles, from the centre to each corner",
                "3 four-sided parts, from the centre to the middle of each side",
            ],
        ),
        (TRIANGLE, 5, []),
        (
            HEXAGON,
            6,
            [
                "6 triangles, from the centre to each corner",
                "6 four-sided parts, from the centre to the middle of each side",
            ],
        ),
        (HEXAGON, 4, []),
        (CIRCLE_FIGURE, 7, ["7 parts, from the centre"]),
        (SQUARE, 1, []),  # outside 2 to 8
        (SQUARE, 9, []),
    ],
)
def test_ways(kind: FigureKind, parts: int, expected: list[str]) -> None:
    """Each way a figure is cut into equal parts, as the answer key describes it."""
    found = ways(kind, parts)

    assert [way.description for way in found] == expected
    assert all(way.split.parts == parts and way.split.equal_parts for way in found)


@pytest.mark.parametrize(
    ("kind", "parts", "expected"),
    [
        (SQUARE, 4, ["rectangular", "square", "rectangular", "triangular"]),
        (RECTANGLE, 4, ["rectangular", "rectangular", "rectangular", None]),  # two shapes
        (HEXAGON, 3, ["four-sided", "five-sided"]),
    ],
)
def test_ways_name_their_parts(kind: FigureKind, parts: int, expected: list[str | None]) -> None:
    """What each part is called, or nothing when the parts aren't all one shape."""
    assert [way.part for way in ways(kind, parts)] == expected


@pytest.mark.parametrize(
    ("reps", "expected"),
    [
        ([STRIP], [SQUARE, RECTANGLE]),
        ([GRID], [SQUARE, RECTANGLE]),
        ([OTHER], [TRIANGLE, HEXAGON]),
        ([CIRCLE], [CIRCLE_FIGURE]),
        ([GROUP, NONE], []),
        ([CIRCLE, STRIP], [SQUARE, RECTANGLE, CIRCLE_FIGURE]),  # in the order of the kinds
    ],
)
def test_figure_kinds(reps: list[Representation], expected: list[FigureKind]) -> None:
    """Squares and rectangles for Strips or Grids, triangles and hexagons for Other shapes,
    circles for Circles."""
    assert figure_kinds(reps) == expected


@pytest.mark.parametrize(
    ("kind", "expected"),
    [
        (TRIANGLE, RadialPartition(RegularPolygon(3), (Fraction(1),))),
        (HEXAGON, RadialPartition(RegularPolygon(6), (Fraction(1),))),
        (CIRCLE_FIGURE, RadialPartition(Circle(), (Fraction(1),))),
    ],
)
def test_uncut(kind: FigureKind, expected: Split) -> None:
    """A figure in one piece."""
    assert uncut(kind) == expected


@pytest.mark.parametrize("kind", [SQUARE, RECTANGLE])
def test_uncut_rectangles(kind: FigureKind) -> None:
    """A square or a rectangle in one piece, drawn as its ways are."""
    found = uncut(kind)

    assert (found.parts, found.outline) == (1, ways(kind, 2)[0].split.outline)


@pytest.mark.parametrize(("parts", "expected"), [(1, False), (2, True), (8, True), (9, False)])
def test_can_cut_unequally(parts: int, expected: bool) -> None:
    """From 2 to 8 parts."""
    assert can_cut_unequally(SQUARE, parts) == expected


@pytest.mark.parametrize(
    ("kind", "parts", "sizes"),
    [
        # a square of 8 from two rectangles of 2 squares, each cut corner to corner
        (SQUARE, 8, (Fraction(1, 16), Fraction(3, 16), Fraction(3, 16), Fraction(1, 16)) * 2),
        # a square cut from a point off its centre to its 4 corners
        (SQUARE, 4, (Fraction(1, 4), Fraction(1, 3), Fraction(1, 4), Fraction(1, 6))),
        # a rectangle of 2 squares cut along its diagonal and between the squares
        (RECTANGLE, 4, (Fraction(1, 8), Fraction(3, 8), Fraction(3, 8), Fraction(1, 8))),
        # columns of different widths
        (RECTANGLE, 3, (Fraction(2, 9), Fraction(1, 3), Fraction(4, 9))),
        # from the centre
        (HEXAGON, 3, (Fraction(2, 9), Fraction(1, 3), Fraction(4, 9))),
    ],
)
def test_unequal(
    kind: FigureKind, parts: int, sizes: tuple[Fraction, ...], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The last of a figure's unequal ways, its sizes unshuffled."""
    choose_last(monkeypatch)
    sample_first(monkeypatch)

    found = unequal(kind, parts)

    assert (found.parts, found.equal_parts, tuple(found.sizes)) == (parts, False, sizes)
