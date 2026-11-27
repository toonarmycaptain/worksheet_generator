"""Tests for flat figures: poses, polygons, regular polygons, curved shapes, cut figures and dot
grids."""

from collections.abc import Callable
from fractions import Fraction
from typing import Any

import pytest

from core.figures.flat import (
    Curve,
    CurvedShape,
    CutFigure,
    DotGrid,
    LatticePolygon,
    Pose,
    RegularPolygon,
    straightened,
)
from core.figures.lattice import Corner, Lattice

HALF = Fraction(1, 2)
SQUARE = LatticePolygon(((0, 0), (4, 0), (4, 4), (0, 4)))
DART = ((1, 0), (2, 3), (1, 1), (0, 3))


@pytest.mark.parametrize(
    ("make", "arguments", "message"),
    [
        (Pose, (360,), "A turn is 0 to 359 degrees, not 360."),
        (Pose, (-15,), "A turn is 0 to 359 degrees, not -15."),
        (
            LatticePolygon,
            (((0, 0), (1, 0)),),
            "A polygon needs 3 or more corners, none on a straight line, not ((0, 0), (1, 0)).",
        ),
        (
            LatticePolygon,
            (((0, 0), (1, 0), (2, 0), (1, 1)),),
            "A polygon needs 3 or more corners, none on a straight line, not "
            "((0, 0), (1, 0), (2, 0), (1, 1)).",
        ),
        # two sides cross in the middle, a bow tie
        (
            LatticePolygon,
            (((0, 0), (2, 0), (0, 2), (2, 2)),),
            "A polygon's sides don't cross or touch, unlike ((0, 0), (2, 0), (0, 2), (2, 2)).",
        ),
        # the corner at (3, 0) touches the first side
        (
            LatticePolygon,
            (((0, 0), (6, 0), (6, 4), (3, 0), (0, 4)),),
            "A polygon's sides don't cross or touch, unlike "
            "((0, 0), (6, 0), (6, 4), (3, 0), (0, 4)).",
        ),
        (
            RegularPolygon,
            (2,),
            "A regular polygon has 3 or more sides and a positive size, not 2 and 3.",
        ),
        (
            RegularPolygon,
            (5, 0),
            "A regular polygon has 3 or more sides and a positive size, not 5 and 0.",
        ),
        (CurvedShape, (Curve.OVAL, 0), "A curved shape's size is positive, not 0."),
        (
            CutFigure,
            (LatticePolygon(DART), ()),
            "A cut figure's outline has no dents, unlike ((1, 0), (2, 3), (1, 1), (0, 3)).",
        ),
        (
            CutFigure,
            (SQUARE, (((0, 0), (1, 0)),)),
            "A section needs 3 or more corners round some area, not ((0, 0), (1, 0)).",
        ),
        (
            CutFigure,
            (SQUARE, (((0, 0), (1, 0), (2, 0)),)),
            "A section needs 3 or more corners round some area, not ((0, 0), (1, 0), (2, 0)).",
        ),
        (
            CutFigure,
            (SQUARE, (DART,)),
            "A section has no dents, unlike ((1, 0), (2, 3), (1, 1), (0, 3)).",
        ),
        (
            CutFigure,
            (SQUARE, (((0, 0), (5, 0), (0, 5)),)),
            "A section's corners are in the outline, unlike ((0, 0), (5, 0), (0, 5))'s.",
        ),
        (
            CutFigure,
            (SQUARE, (((0, 0), (4, 0), (4, 4)),)),
            "The sections' areas add up to more or less than the outline's.",
        ),
        (DotGrid, (1, 6), "A dot grid has 2 or more columns and rows, not 1 by 6."),
        (DotGrid, (6, 1), "A dot grid has 2 or more columns and rows, not 6 by 1."),
    ],
)
def test_invalid_figures(
    make: Callable[..., Any], arguments: tuple[Any, ...], message: str
) -> None:
    """A figure that can't be drawn as described is refused, saying why."""
    with pytest.raises(ValueError) as error:
        make(*arguments)
    assert str(error.value) == message


@pytest.mark.parametrize(
    "drawn",
    [
        LatticePolygon(((0, 0), (2, 0), (0, 2)), Lattice.TRIANGLE),
        LatticePolygon(((0, 0), (HALF, 0), (0, 2))),  # a corner between two dots
        LatticePolygon(((0, 0), (6, 0), (0, 2))),  # a corner past the last column
        LatticePolygon(((0, 0), (2, 0), (0, -1))),  # a corner above the first row
    ],
)
def test_dot_grid_off_its_dots(drawn: LatticePolygon) -> None:
    """A polygon drawn on a dot grid has its corners on the grid's dots."""
    with pytest.raises(ValueError) as error:
        DotGrid(drawn=drawn)
    assert str(error.value) == f"A drawn polygon's corners are the grid's dots, unlike {drawn}."


def test_dot_grid_drawn_on_its_dots() -> None:
    """A polygon's corners can be any of the dots, to the last row and column."""
    kite = LatticePolygon(((2, 0), (4, 1), (2, 5), (0, 1)))
    assert DotGrid(drawn=kite).drawn == kite


@pytest.mark.parametrize(
    ("corners", "sides", "dents"),
    [
        (((0, 0), (2, 0), (0, 1)), 3, 0),
        (SQUARE.corners, 4, 0),
        (DART, 4, 1),
        (DART[::-1], 4, 1),  # the other way round
        (((0, 0), (1, 0), (1, 1), (2, 1), (2, 2), (0, 2)), 6, 1),  # an L shape
        (((0, 0), (1, 0), (1, 1), (2, 1), (2, 0), (3, 0), (3, 2), (0, 2)), 8, 2),  # a U shape
    ],
)
def test_polygon_sides_and_dents(corners: tuple[Corner, ...], sides: int, dents: int) -> None:
    """A polygon has a side for each corner, and a dent at each corner pointing inwards."""
    polygon = LatticePolygon(corners)
    assert (polygon.sides, polygon.dents) == (sides, dents)


@pytest.mark.parametrize(
    ("corners", "vertices"),
    [
        (((0, 0), (1, 0), (2, 0), (2, 2), (0, 2)), ((0, 0), (2, 0), (2, 2), (0, 2))),
        (((0, 0), (2, 0), (2, 1), (2, 2)), ((0, 0), (2, 0), (2, 2))),
        (((0, 0), (2, 0), (0, 2)), ((0, 0), (2, 0), (0, 2))),
    ],
)
def test_straightened(corners: tuple[Corner, ...], vertices: tuple[Corner, ...]) -> None:
    """A corner on a straight line between its neighbours isn't a vertex."""
    assert straightened(corners) == vertices


def test_section_figures() -> None:
    """A section with a corner on a straight side, where another section's cut ends, is a
    polygon of its vertices."""
    cut = CutFigure(
        LatticePolygon(((0, 0), (2, 0), (2, 2), (0, 2))),
        (((0, 0), (1, 0), (2, 0), (2, 2)), ((0, 0), (2, 2), (0, 2))),
    )
    assert cut.section_figures == (
        LatticePolygon(((0, 0), (2, 0), (2, 2))),
        LatticePolygon(((0, 0), (2, 2), (0, 2))),
    )
