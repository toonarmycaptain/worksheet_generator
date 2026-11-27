"""Tests for flat figures' attributes and names, and whether a polygon is clear."""

import pytest

from core.figures.attributes import (
    FigureAttributes,
    FigureName,
    attributes,
    figure_name,
    is_clear,
    is_regular,
)
from core.figures.flat import Curve, CurvedShape, Figure, LatticePolygon, RegularPolygon
from core.figures.lattice import Corner, Lattice

SQUARE = LatticePolygon(((0, 0), (2, 0), (2, 2), (0, 2)))
TURNED_SQUARE = LatticePolygon(((1, 0), (3, 1), (2, 3), (0, 2)))
RECTANGLE = LatticePolygon(((0, 0), (3, 0), (3, 1), (0, 1)))
RHOMBUS = LatticePolygon(((1, 0), (2, 2), (1, 4), (0, 2)))
PARALLELOGRAM = LatticePolygon(((0, 0), (3, 0), (4, 2), (1, 2)))
TRAPEZOID = LatticePolygon(((1, 0), (3, 0), (4, 2), (0, 2)))
RIGHT_TRAPEZOID = LatticePolygon(((0, 0), (2, 0), (3, 2), (0, 2)))
KITE = LatticePolygon(((1, 0), (2, 1), (1, 3), (0, 1)))
DART = LatticePolygon(((1, 0), (2, 3), (1, 1), (0, 3)))
RIGHT_TRIANGLE = LatticePolygon(((0, 0), (4, 0), (0, 3)))
HOUSE = LatticePolygon(((0, 1), (1, 0), (2, 1), (2, 3), (0, 3)))
L_SHAPE = LatticePolygon(((0, 0), (1, 0), (1, 1), (2, 1), (2, 2), (0, 2)))
ARROW = LatticePolygon(((0, 1), (1, 1), (1, 0), (2, 2), (1, 4), (1, 3), (0, 3)))
U_SHAPE = LatticePolygon(((0, 0), (1, 0), (1, 1), (2, 1), (2, 0), (3, 0), (3, 2), (0, 2)))
PLUS = LatticePolygon(
    (
        (1, 0),
        (2, 0),
        (2, 1),
        (3, 1),
        (3, 2),
        (2, 2),
        (2, 3),
        (1, 3),
        (1, 2),
        (0, 2),
        (0, 1),
        (1, 1),
    )
)
HEXAGON = LatticePolygon(((1, 0), (2, 0), (2, 1), (1, 2), (0, 2), (0, 1)), Lattice.TRIANGLE)


@pytest.mark.parametrize(
    ("figure", "expected"),
    [
        (SQUARE, FigureAttributes(True, 4, 4, True, 4, 2, 0, False)),
        (RECTANGLE, FigureAttributes(True, 4, 4, False, 4, 2, 0, False)),
        (RHOMBUS, FigureAttributes(True, 4, 4, True, 0, 2, 0, False)),
        (PARALLELOGRAM, FigureAttributes(True, 4, 4, False, 0, 2, 0, False)),
        (TRAPEZOID, FigureAttributes(True, 4, 4, False, 0, 1, 0, False)),
        (RIGHT_TRAPEZOID, FigureAttributes(True, 4, 4, False, 2, 1, 0, False)),
        (DART, FigureAttributes(True, 4, 4, False, 0, 0, 1, False)),
        (RIGHT_TRIANGLE, FigureAttributes(True, 3, 3, False, 1, 0, 0, False)),
        # 5 right angles, not the dent's; 3 sides across and 3 down, 3 pairs of each
        (L_SHAPE, FigureAttributes(True, 6, 6, False, 5, 6, 1, False)),
        (HEXAGON, FigureAttributes(True, 6, 6, True, 0, 3, 0, False)),
        (RegularPolygon(4), FigureAttributes(True, 4, 4, True, 4, 2, 0, False)),
        (RegularPolygon(5), FigureAttributes(True, 5, 5, True, 0, 0, 0, False)),
        (RegularPolygon(8), FigureAttributes(True, 8, 8, True, 0, 4, 0, False)),
        (CurvedShape(Curve.CIRCLE), FigureAttributes(False, None, 0, False, 0, 0, 0, True)),
        (CurvedShape(Curve.BEAN), FigureAttributes(False, None, 0, False, 0, 0, 0, True)),
        (
            CurvedShape(Curve.HALF_CIRCLE),
            FigureAttributes(False, None, None, False, 0, 0, 0, True),
        ),
        (CurvedShape(Curve.CRESCENT), FigureAttributes(False, None, None, False, 0, 0, 0, True)),
    ],
)
def test_attributes(figure: Figure, expected: FigureAttributes) -> None:
    """A polygon's attributes come from its corners; a curved shape's corners aren't counted."""
    assert attributes(figure) == expected


@pytest.mark.parametrize(
    ("figure", "name"),
    [
        (SQUARE, FigureName.SQUARE),
        (TURNED_SQUARE, FigureName.SQUARE),
        (RECTANGLE, FigureName.RECTANGLE),
        (RHOMBUS, FigureName.RHOMBUS),
        (PARALLELOGRAM, FigureName.PARALLELOGRAM),
        (TRAPEZOID, FigureName.TRAPEZOID),
        (RIGHT_TRAPEZOID, FigureName.TRAPEZOID),
        (KITE, FigureName.QUADRILATERAL),
        (DART, FigureName.QUADRILATERAL),
        (RIGHT_TRIANGLE, FigureName.TRIANGLE),
        (HOUSE, FigureName.PENTAGON),
        (L_SHAPE, FigureName.HEXAGON),
        (HEXAGON, FigureName.HEXAGON),
        (ARROW, FigureName.HEPTAGON),
        (U_SHAPE, FigureName.OCTAGON),
        (PLUS, FigureName.POLYGON),
        (RegularPolygon(3), FigureName.TRIANGLE),
        (RegularPolygon(4), FigureName.SQUARE),
        (RegularPolygon(5), FigureName.PENTAGON),
        (RegularPolygon(9), FigureName.POLYGON),
        (CurvedShape(Curve.CIRCLE), FigureName.CIRCLE),
        (CurvedShape(Curve.OVAL), FigureName.OVAL),
        (CurvedShape(Curve.BEAN), None),
        (CurvedShape(Curve.ARC_BAND), None),
    ],
)
def test_figure_name(figure: Figure, name: FigureName | None) -> None:
    """A quadrilateral's name is its most particular one; a polygon's is from its sides."""
    assert figure_name(figure) is name


@pytest.mark.parametrize(
    ("corners", "lattice", "clear"),
    [
        (SQUARE.corners, Lattice.SQUARE, True),
        (((0, 0), (3, 0), (3, 2), (0, 2)), Lattice.SQUARE, True),
        (((0, 0), (4, 0), (4, 3), (0, 3)), Lattice.SQUARE, True),  # 4 is more than 1.3 times 3
        (((0, 0), (6, 0), (6, 1), (0, 1)), Lattice.SQUARE, True),  # 6 times as long, the most
        (((0, 0), (6, 0), (5, 3), (1, 4)), Lattice.SQUARE, True),  # a right angle, exactly
        (TRAPEZOID.corners, Lattice.SQUARE, True),  # sides parallel, exactly
        (((1, 0), (2, 2), (1, 1), (0, 2)), Lattice.SQUARE, True),  # a dent
        (DART.corners, Lattice.SQUARE, False),  # its sides 8 degrees from parallel
        (((2, 0), (2, 2), (0, 2)), Lattice.TRIANGLE, True),  # all sides the same, exactly
        (((0, 0), (5, 0), (5, 4), (0, 4)), Lattice.SQUARE, False),  # sides almost the same
        (((0, 0), (12, 0), (12, 1), (0, 1)), Lattice.SQUARE, False),  # one 12 times another
        (((0, 0), (6, 0), (6, 4), (1, 3)), Lattice.SQUARE, False),  # sides almost parallel
        (((0, 0), (7, 0), (4, 5), (0, 2)), Lattice.SQUARE, False),  # 84 degrees: almost right
        (((0, 0), (5, 0), (3, 1), (0, 4)), Lattice.SQUARE, False),  # a dent almost straight
        (((0, 0), (10, 0), (8, 2)), Lattice.SQUARE, False),  # a corner of 14 degrees
    ],
)
def test_is_clear(corners: tuple[Corner, ...], lattice: Lattice, clear: bool) -> None:
    """A polygon is clear when nothing about it is nearly something it isn't."""
    assert is_clear(corners, lattice) is clear


@pytest.mark.parametrize(
    ("figure", "regular"),
    [
        (SQUARE, True),
        (TURNED_SQUARE, True),
        (LatticePolygon(((2, 0), (2, 2), (0, 2)), Lattice.TRIANGLE), True),
        (HEXAGON, True),
        (RegularPolygon(7), True),
        (RECTANGLE, False),  # its angles the same, its sides not
        (RHOMBUS, False),  # its sides the same, its angles not
        (RIGHT_TRIANGLE, False),
        (PLUS, False),  # its sides the same, with dents
        (CurvedShape(Curve.CIRCLE), False),
    ],
)
def test_is_regular(figure: Figure, regular: bool) -> None:
    """A regular polygon's sides are all the same length and its angles all the same size."""
    assert is_regular(figure) is regular
