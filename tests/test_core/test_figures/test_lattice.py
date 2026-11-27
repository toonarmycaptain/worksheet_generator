"""Tests for exact plane geometry on a lattice: sides of a line, areas, crossings, lengths and
right angles."""

from fractions import Fraction
from math import sqrt

import pytest

from core.figures.lattice import (
    Corner,
    Lattice,
    area,
    cross,
    crossing,
    dot,
    on_page,
    signed_area,
    squared_length,
)

HALF = Fraction(1, 2)
SQUARE = ((0, 0), (1, 0), (1, 1), (0, 1))


@pytest.mark.parametrize(
    ("origin", "first", "second", "product"),
    [
        ((0, 0), (1, 0), (0, 1), Fraction(1)),  # one side of the line
        ((0, 0), (1, 0), (0, -1), Fraction(-1)),  # the other side
        ((0, 0), (1, 0), (2, 0), Fraction(0)),  # on it
        ((1, 1), (2, 1), (HALF, 2), Fraction(1)),  # measured from the origin given
    ],
)
def test_cross(origin: Corner, first: Corner, second: Corner, product: Fraction) -> None:
    """The cross product's sign says which side of the line the second point is."""
    assert cross(origin, first, second) == product


@pytest.mark.parametrize(
    ("corners", "signed", "unsigned"),
    [
        (SQUARE, Fraction(1), Fraction(1)),
        (SQUARE[::-1], Fraction(-1), Fraction(1)),
        (((0, 0), (3, 0), (0, HALF)), Fraction(3, 4), Fraction(3, 4)),
    ],
)
def test_areas(corners: tuple[Corner, ...], signed: Fraction, unsigned: Fraction) -> None:
    """The signed area is positive one way round and negative the other; the area is either."""
    assert (signed_area(corners), area(corners)) == (signed, unsigned)


@pytest.mark.parametrize(
    ("start", "end", "other_start", "other_end", "meet"),
    [
        ((0, 0), (2, 2), (0, 2), (2, 0), (1, 1)),
        ((0, 0), (1, 0), (HALF, -1), (HALF, 1), (HALF, 0)),
        ((0, 0), (1, 0), (3, -1), (3, 1), (3, 0)),  # beyond the end of the first line
    ],
)
def test_crossing(
    start: Corner, end: Corner, other_start: Corner, other_end: Corner, meet: Corner
) -> None:
    """Two lines cross where both pass through the same point."""
    assert crossing(start, end, other_start, other_end) == meet


@pytest.mark.parametrize(
    ("end", "other_end", "lattice", "product"),
    [
        ((1, 0), (0, 1), Lattice.SQUARE, Fraction(0)),  # a right angle
        ((2, 1), (3, 4), Lattice.SQUARE, Fraction(10)),
        ((1, 0), (0, 1), Lattice.TRIANGLE, HALF),  # 60 degrees: half of 1 times 1
        ((1, 0), (-1, 2), Lattice.TRIANGLE, Fraction(0)),  # across, and straight down the page
    ],
)
def test_dot(end: Corner, other_end: Corner, lattice: Lattice, product: Fraction) -> None:
    """The dot product of two lines from the origin is 0 when they're at a right angle."""
    assert dot((0, 0), end, (0, 0), other_end, lattice) == product


@pytest.mark.parametrize(
    ("start", "end", "lattice", "squared"),
    [
        ((0, 0), (3, 4), Lattice.SQUARE, Fraction(25)),
        ((1, 1), (1, HALF), Lattice.SQUARE, Fraction(1, 4)),
        ((0, 0), (1, 0), Lattice.TRIANGLE, Fraction(1)),
        ((0, 0), (0, 1), Lattice.TRIANGLE, Fraction(1)),  # a triangle with equal sides' side
        ((0, 0), (1, 1), Lattice.TRIANGLE, Fraction(3)),  # a rhombus's long diagonal
    ],
)
def test_squared_length(start: Corner, end: Corner, lattice: Lattice, squared: Fraction) -> None:
    """A length is measured on its lattice: a step down the triangle lattice is 1 long."""
    assert squared_length(start, end, lattice) == squared


@pytest.mark.parametrize(
    ("corner", "lattice", "point"),
    [
        ((1, 2), Lattice.SQUARE, (1.0, 2.0)),
        ((HALF, 0), Lattice.SQUARE, (0.5, 0.0)),
        ((1, 2), Lattice.TRIANGLE, (2.0, sqrt(3))),
    ],
)
def test_on_page(corner: Corner, lattice: Lattice, point: tuple[float, float]) -> None:
    """A step down the triangle lattice is half a step across and a triangle's height down."""
    assert on_page(corner, lattice) == pytest.approx(point)
