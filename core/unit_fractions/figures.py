"""
Figures for equal shares questions: squares, rectangles, triangles, hexagons and circles, the
ways each is cut into equal parts, what those parts are called, and ways of cutting it into
unequal parts that look as if they might be equal.

Two figures of a kind are drawn alike, whichever way each is cut, so that two the same size are
congruent on the page: every way of cutting a square or a rectangle is a cut shape of the same
outline, and every way of cutting a triangle, a hexagon or a circle keeps its outline.
"""

import random
from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction
from functools import cache
from itertools import pairwise

from core.fraction_models.area_models import (
    SLICED_CIRCLE_LIMITS,
    Circle,
    CutShape,
    RadialPartition,
    RegularPolygon,
    SlicedCircle,
    Split,
    TriangleGrid,
    equal_sizes,
    halved_by_diagonal,
    quartered_by_diagonals,
    rectangle,
    tiled,
    uneven_sizes,
)
from core.unit_fractions.data import Representation

MOST_PARTS = 8  # the most parts of a figure, one of two side by side in one of four choices


class FigureKind(StrEnum):
    """A kind of figure. Values are stable identifiers for the API and storage."""

    SQUARE = "square"
    RECTANGLE = "rectangle"  # twice as wide as it's high
    TRIANGLE = "triangle"  # with equal sides, pointing up
    HEXAGON = "hexagon"  # with equal sides, flat at the top and bottom
    CIRCLE = "circle"


# What each kind is called, singular and plural
FIGURE_NAMES = {
    FigureKind.SQUARE: ("square", "squares"),
    FigureKind.RECTANGLE: ("rectangle", "rectangles"),
    FigureKind.TRIANGLE: ("triangle", "triangles"),
    FigureKind.HEXAGON: ("hexagon", "hexagons"),
    FigureKind.CIRCLE: ("circle", "circles"),
}
# The representations that draw each kind: a rectangle cut into rows or columns is a strip
FIGURE_REPRESENTATIONS = {
    FigureKind.SQUARE: (Representation.GRID, Representation.STRIP),
    FigureKind.RECTANGLE: (Representation.GRID, Representation.STRIP),
    FigureKind.TRIANGLE: (Representation.OTHER_SHAPE,),
    FigureKind.HEXAGON: (Representation.OTHER_SHAPE,),
    FigureKind.CIRCLE: (Representation.CIRCLE,),
}

_SQUARE = rectangle(1, 1)
_RECTANGLE = rectangle(2, 1)
_TRIANGLE = RegularPolygon(3)
_HEXAGON = RegularPolygon(6)


@dataclass(frozen=True)
class Way:
    """
    A way of cutting a figure into equal parts: ``split``; ``part``, what each part is called, as
    in "each triangular part", or ``None`` when the parts aren't all one shape; and how the cuts
    go, ``description``, as an answer key says it: "4 triangles, along both diagonals".
    """

    split: Split
    part: str | None
    description: str


def figure_kinds(reps: tuple[Representation, ...] | list[Representation]) -> list[FigureKind]:
    """Return the kinds of figure ``reps`` draw, in the order of ``FigureKind``."""
    return [kind for kind in FigureKind if any(rep in reps for rep in FIGURE_REPRESENTATIONS[kind])]


@cache  # a cut shape works out its areas exactly when it's made, which is slow
def ways(kind: FigureKind, parts: int) -> tuple[Way, ...]:
    """
    Return the ways a figure of ``kind`` is cut into ``parts`` equal parts, from 2 to
    ``MOST_PARTS``; none outside that.

    A square or a rectangle is cut into rows and columns, a square into 2 or 4 triangles along
    its diagonals, or into 8, 4 small squares each cut along a diagonal; a rectangle into 2
    triangles along a diagonal, 4 along both, of two shapes but equal areas, or 8, its two
    squares each cut along both diagonals. A triangle is cut from its centre to its corners or
    to its sides' middles, from a corner to the opposite side's middle, or into 4 small triangles;
    a hexagon from its centre to its corners or to its sides' middles; a circle from its centre.
    """
    if not 2 <= parts <= MOST_PARTS:
        return ()
    match kind:
        case FigureKind.SQUARE:
            found = _grid_ways(1, 1, parts)
            if parts == 2:
                found.append(
                    Way(halved_by_diagonal(_SQUARE), "triangular", "2 triangles, along a diagonal")
                )
            if parts == 4:
                found.append(
                    Way(
                        quartered_by_diagonals(_SQUARE),
                        "triangular",
                        "4 triangles, along both diagonals",
                    )
                )
            if parts == 8:
                found.append(
                    Way(
                        tiled(halved_by_diagonal(_SQUARE), 2, 2),
                        "triangular",
                        "4 small squares, each cut along a diagonal",
                    )
                )
            return tuple(found)
        case FigureKind.RECTANGLE:
            found = _grid_ways(2, 1, parts)
            if parts == 2:
                found.append(
                    Way(
                        halved_by_diagonal(_RECTANGLE),
                        "triangular",
                        "2 triangles, along a diagonal",
                    )
                )
            if parts == 4:
                found.append(
                    Way(
                        quartered_by_diagonals(_RECTANGLE),
                        None,
                        "4 triangles, along both diagonals",
                    )
                )
            if parts == 8:
                found.append(
                    Way(
                        tiled(quartered_by_diagonals(_SQUARE), 2, 1),
                        "triangular",
                        "2 squares, each cut along both diagonals",
                    )
                )
            return tuple(found)
        case FigureKind.TRIANGLE:
            return _triangle_ways(parts)
        case FigureKind.HEXAGON:
            return _hexagon_ways(parts)
        case _:
            split = RadialPartition(Circle(), equal_sizes(parts))
            return (Way(split, "wedge-shaped", f"{parts} parts, from the centre"),)


def _grid_ways(width: int, height: int, parts: int) -> list[Way]:
    """Return the ways rows and columns cut a rectangle ``width`` across and ``height`` down into
    ``parts`` equal parts: a row or a column of them, or rows of several, each part at least an
    eighth of the rectangle's longer side across."""
    found = []
    for rows in range(1, parts + 1):
        if parts % rows:
            continue
        columns = parts // rows
        cell_width, cell_height = Fraction(width, columns), Fraction(height, rows)
        if min(cell_width, cell_height) < Fraction(max(width, height), MOST_PARTS):
            continue  # too thin to see: a rectangle's 8 rows
        part = "square" if cell_width == cell_height else "rectangular"
        if rows == 1:
            description = f"{parts} columns"
        elif columns == 1:
            description = f"{parts} rows"
        else:
            description = f"{rows} rows of {columns}"
        found.append(Way(_grid_cut(width, height, rows, columns), part, description))
    return found


def _grid_cut(width: int, height: int, rows: int, columns: int) -> CutShape:
    """Return a rectangle ``width`` across and ``height`` down cut into ``rows`` rows of
    ``columns`` equal parts, numbered along each row from the top left."""
    across, down = Fraction(width, columns), Fraction(height, rows)
    return CutShape(
        rectangle(width, height),
        tuple(
            (
                (column * across, row * down),
                ((column + 1) * across, row * down),
                ((column + 1) * across, (row + 1) * down),
                (column * across, (row + 1) * down),
            )
            for row in range(rows)
            for column in range(columns)
        ),
    )


def _triangle_ways(parts: int) -> tuple[Way, ...]:
    """Return the ways a triangle is cut into ``parts`` equal parts of one shape."""
    match parts:
        case 2:
            return (
                Way(
                    RadialPartition(_TRIANGLE, equal_sizes(2)),
                    "triangular",
                    "2 triangles, from a corner to the middle of the opposite side",
                ),
            )
        case 3:
            return (
                Way(
                    RadialPartition(_TRIANGLE, equal_sizes(3)),
                    "triangular",
                    "3 triangles, from the centre to each corner",
                ),
                Way(
                    RadialPartition(_TRIANGLE, equal_sizes(3), Fraction(1, 6)),
                    "four-sided",
                    "3 four-sided parts, from the centre to the middle of each side",
                ),
            )
        case 4:
            return (
                Way(TriangleGrid(2), "triangular", "4 triangles, joining the middles of the sides"),
            )
        case 6:
            return (
                Way(
                    RadialPartition(_TRIANGLE, equal_sizes(6)),
                    "triangular",
                    "6 triangles, from the centre to each corner and the middle of each side",
                ),
            )
        case _:
            return ()


def _hexagon_ways(parts: int) -> tuple[Way, ...]:
    """Return the ways a hexagon is cut from its centre into ``parts`` equal parts of one shape:
    to its corners, then to its sides' middles."""
    side_middle = Fraction(1, 12)
    match parts:
        case 2:
            return (
                Way(
                    RadialPartition(_HEXAGON, equal_sizes(2)),
                    "four-sided",
                    "2 four-sided parts, from corner to opposite corner",
                ),
                Way(
                    RadialPartition(_HEXAGON, equal_sizes(2), side_middle),
                    "five-sided",
                    "2 five-sided parts, from one side's middle to the opposite side's middle",
                ),
            )
        case 3:
            return (
                Way(
                    RadialPartition(_HEXAGON, equal_sizes(3)),
                    "four-sided",
                    "3 four-sided parts, from the centre to every other corner",
                ),
                Way(
                    RadialPartition(_HEXAGON, equal_sizes(3), side_middle),
                    "five-sided",
                    "3 five-sided parts, from the centre to the middle of every other side",
                ),
            )
        case 6:
            return (
                Way(
                    RadialPartition(_HEXAGON, equal_sizes(6)),
                    "triangular",
                    "6 triangles, from the centre to each corner",
                ),
                Way(
                    RadialPartition(_HEXAGON, equal_sizes(6), side_middle),
                    "four-sided",
                    "6 four-sided parts, from the centre to the middle of each side",
                ),
            )
        case _:
            return ()


def uncut(kind: FigureKind) -> Split:
    """Return a figure of ``kind``, uncut, drawn as its ways are."""
    match kind:
        case FigureKind.SQUARE | FigureKind.RECTANGLE:
            outline = _SQUARE if kind is FigureKind.SQUARE else _RECTANGLE
            return CutShape(outline, (outline.corners,))
        case FigureKind.TRIANGLE:
            return RadialPartition(_TRIANGLE, equal_sizes(1))
        case FigureKind.HEXAGON:
            return RadialPartition(_HEXAGON, equal_sizes(1))
        case _:
            return RadialPartition(Circle(), equal_sizes(1))


def can_cut_unequally(kind: FigureKind, parts: int) -> bool:
    """Return whether ``unequal`` cuts a figure of ``kind`` into ``parts`` unequal parts: from 2
    to ``MOST_PARTS``."""
    return 2 <= parts <= MOST_PARTS


def unequal(kind: FigureKind, parts: int) -> Split:
    """
    Return a figure of ``kind`` cut into ``parts`` unequal parts that look as if they might be
    equal, one way of several chosen at random: a square of 8 from 2 rectangles of 2 squares,
    each cut corner to corner; a square cut from a point off its centre to its 4 corners; a
    rectangle of 2 squares cut along its diagonal and between the squares; columns of different
    widths; a triangle, a hexagon or a circle cut from its centre into parts of different sizes;
    or a circle cut across into slices.
    """
    found: list[Split] = []
    match kind:
        case FigureKind.SQUARE | FigureKind.RECTANGLE:
            width = 1 if kind is FigureKind.SQUARE else 2
            found.append(_uneven_columns(width, parts))
            if kind is FigureKind.SQUARE and parts == 8:
                found.append(tiled(_two_squares_cut(), 2, 1))
            if kind is FigureKind.SQUARE and parts == 4:
                found.append(_off_centre())
            if kind is FigureKind.RECTANGLE and parts == 4:
                found.append(_diagonal_and_middle())
        case FigureKind.TRIANGLE | FigureKind.HEXAGON:
            outline = _TRIANGLE if kind is FigureKind.TRIANGLE else _HEXAGON
            found.append(RadialPartition(outline, _shuffled(uneven_sizes(parts))))
        case _:
            found.append(RadialPartition(Circle(), _shuffled(uneven_sizes(parts))))
            if 3 <= parts <= SLICED_CIRCLE_LIMITS.in_a_choice:
                found.append(SlicedCircle(parts, horizontal=random.random() < 0.5))
    return random.choice(found)


def _shuffled(sizes: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    """Return ``sizes`` in a random order."""
    return tuple(random.sample(sizes, len(sizes)))


def _uneven_columns(width: int, parts: int) -> CutShape:
    """Return a rectangle ``width`` across and 1 down cut into ``parts`` columns of different
    widths, in a random order."""
    edges = [Fraction(0)]
    for size in _shuffled(uneven_sizes(parts)):
        edges.append(edges[-1] + size * width)
    return CutShape(
        rectangle(width, 1),
        tuple(((left, 0), (right, 0), (right, 1), (left, 1)) for left, right in pairwise(edges)),
    )


def _two_squares_cut() -> CutShape:
    """Return a rectangle of 2 squares, one above the other, cut corner to corner and between
    the squares: 2 small triangles, each 1/8 of it, and 2 pieces 3 times as large."""
    half = Fraction(1, 2)
    return CutShape(
        rectangle(1, 2),
        (
            ((0, 0), (half, 1), (0, 1)),
            ((0, 0), (1, 0), (1, 1), (half, 1)),
            ((0, 1), (half, 1), (1, 2), (0, 2)),
            ((half, 1), (1, 1), (1, 2)),
        ),
    )


def _off_centre() -> CutShape:
    """Return a square cut from a point off its centre to its 4 corners: 4 triangles of
    different sizes."""
    point = (Fraction(1, 3), Fraction(1, 2))
    corners = _SQUARE.corners
    return CutShape(
        _SQUARE,
        tuple((corners[index], corners[(index + 1) % 4], point) for index in range(4)),
    )


def _diagonal_and_middle() -> CutShape:
    """Return a rectangle of 2 squares side by side cut along its diagonal and between the
    squares: 2 small triangles, each 1/8 of it, and 2 pieces 3 times as large."""
    half = Fraction(1, 2)
    return CutShape(
        _RECTANGLE,
        (
            ((0, 0), (1, 0), (1, half)),
            ((0, 0), (1, half), (1, 1), (0, 1)),
            ((1, 0), (2, 0), (2, 1), (1, half)),
            ((1, half), (2, 1), (1, 1)),
        ),
    )


def piece_of_hexagon() -> tuple[Split, frozenset[int]]:
    """Return a hexagon pointing up and down cut from its centre into 6 triangles, and the 2 of
    them a piece of it leaves out, so that the piece is 4 triangles."""
    return RadialPartition(RegularPolygon(6, on_corner=True), equal_sizes(6)), frozenset({4, 5})
