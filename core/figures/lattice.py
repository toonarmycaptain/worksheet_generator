"""
Exact plane geometry for shapes whose corners are measured on a lattice: which side of a line a
point is on, areas, side lengths, right angles and where two lines cross, all worked out in
fractions, without rounding.
"""

from collections.abc import Sequence
from enum import StrEnum
from fractions import Fraction
from itertools import pairwise
from math import sqrt


class Lattice(StrEnum):
    """How a shape's corners are measured. Values are stable identifiers for the API and
    storage."""

    SQUARE = "square"  # across, and down at a right angle
    # across, and down a line 60 degrees from across, so whole numbers make triangles with equal
    # sides: rhombuses, hexagons and trapezoids made of them have corners at whole numbers
    TRIANGLE = "triangle"


# A corner: how far across from the left, and how far down from the top, on a lattice
type Corner = tuple[Fraction | int, Fraction | int]


def cross(origin: Corner, first: Corner, second: Corner) -> Fraction:
    """Return the cross product of the lines from ``origin`` to ``first`` and to ``second``:
    positive, negative or 0 as ``second`` is to one side of the first line, the other, or on it."""
    (x, y), (x1, y1), (x2, y2) = origin, first, second
    return Fraction(x1 - x) * Fraction(y2 - y) - Fraction(y1 - y) * Fraction(x2 - x)


def signed_area(corners: Sequence[Corner]) -> Fraction:
    """Return the area inside ``corners``, in order round a shape: positive one way round,
    negative the other."""
    origin = corners[0]
    return (
        sum(
            (cross(origin, first, second) for first, second in pairwise(corners[1:])),
            Fraction(0),
        )
        / 2
    )


def area(corners: Sequence[Corner]) -> Fraction:
    """Return the area inside ``corners``, in order round a piece, either way round."""
    return abs(signed_area(corners))


def crossing(start: Corner, end: Corner, other_start: Corner, other_end: Corner) -> Corner:
    """Return where the line from ``start`` to ``end`` crosses the one from ``other_start`` to
    ``other_end``."""
    (x, y), (x2, y2), (u, v), (u2, v2) = start, end, other_start, other_end
    run, rise = Fraction(x2 - x), Fraction(y2 - y)
    other_run, other_rise = Fraction(u2 - u), Fraction(v2 - v)
    along = (Fraction(u - x) * other_rise - Fraction(v - y) * other_run) / (
        run * other_rise - rise * other_run
    )
    return x + along * run, y + along * rise


def dot(
    start: Corner, end: Corner, other_start: Corner, other_end: Corner, lattice: Lattice
) -> Fraction:
    """
    Return the dot product of the line from ``start`` to ``end`` and the one from
    ``other_start`` to ``other_end``, measured on ``lattice``: 0 when they're at a right angle.
    On the triangle lattice, one step down is half a step across and some way down the page.
    """
    across, down = Fraction(end[0] - start[0]), Fraction(end[1] - start[1])
    other_across = Fraction(other_end[0] - other_start[0])
    other_down = Fraction(other_end[1] - other_start[1])
    product = across * other_across + down * other_down
    if lattice is Lattice.TRIANGLE:
        product += (across * other_down + down * other_across) / 2
    return product


def squared_length(start: Corner, end: Corner, lattice: Lattice) -> Fraction:
    """Return the square of the length from ``start`` to ``end``, measured on ``lattice``:
    two sides are the same length when these are equal."""
    return dot(start, end, start, end, lattice)


def on_page(corner: Corner, lattice: Lattice) -> tuple[float, float]:
    """Return ``corner`` as how far across and down the page it is, in lattice steps: a step
    down the triangle lattice is half a step across and the height of a triangle with equal sides
    down."""
    across, down = float(corner[0]), float(corner[1])
    if lattice is Lattice.TRIANGLE:
        return across + down / 2, down * sqrt(3) / 2
    return across, down
