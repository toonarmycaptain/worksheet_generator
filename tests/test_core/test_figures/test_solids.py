"""Tests for solids: their names and their attributes."""

from collections.abc import Callable
from typing import Any

import pytest

from core.figures.attributes import FigureName
from core.figures.flat import LatticePolygon, RegularPolygon
from core.figures.lattice import Lattice
from core.figures.solids import (
    Cone,
    Cylinder,
    Prism,
    Pyramid,
    Solid,
    SolidAttributes,
    SolidKind,
    SolidName,
    Sphere,
    solid_attributes,
    solid_name,
)

SQUARE = LatticePolygon(((0, 0), (2, 0), (2, 2), (0, 2)))
TURNED_SQUARE = LatticePolygon(((1, 0), (3, 1), (2, 3), (0, 2)))  # sides the root of 5 long
RECTANGLE = LatticePolygon(((0, 0), (1, 0), (1, 2), (0, 2)))
PARALLELOGRAM = LatticePolygon(((0, 0), (3, 0), (4, 2), (1, 2)))
RIGHT_TRIANGLE = LatticePolygon(((0, 0), (2, 0), (0, 2)))
EQUAL_TRIANGLE = LatticePolygon(((2, 0), (2, 2), (0, 2)), Lattice.TRIANGLE)
DART = LatticePolygon(((1, 0), (2, 3), (1, 1), (0, 3)))


@pytest.mark.parametrize(
    ("make", "arguments", "message"),
    [
        (
            Prism,
            (DART, 2),
            "A prism's base has no dents, unlike ((1, 0), (2, 3), (1, 1), (0, 3)).",
        ),
        (Prism, (SQUARE, 0), "A prism's height is positive, not 0."),
        (
            Pyramid,
            (DART, 2),
            "A pyramid's base has no dents, unlike ((1, 0), (2, 3), (1, 1), (0, 3)).",
        ),
        (Pyramid, (SQUARE, -1), "A pyramid's height is positive, not -1."),
        (Cylinder, (0, 3), "A cylinder's diameter and height are positive, not 0 and 3."),
        (Cone, (2, 0), "A cone's diameter and height are positive, not 2 and 0."),
        (Sphere, (0,), "A sphere's diameter is positive, not 0."),
    ],
)
def test_invalid_solids(make: Callable[..., Any], arguments: tuple[Any, ...], message: str) -> None:
    """A solid that can't be built as described is refused, saying why."""
    with pytest.raises(ValueError) as error:
        make(*arguments)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("solid", "expected"),
    [
        (
            Prism(SQUARE, 2),
            SolidAttributes(
                SolidKind.PRISM, 6, 12, 8, 6, 0, 2, FigureName.SQUARE, (FigureName.SQUARE,) * 6
            ),
        ),
        (
            Prism(SQUARE, 3),
            SolidAttributes(
                SolidKind.PRISM,
                6,
                12,
                8,
                6,
                0,
                2,
                FigureName.SQUARE,
                (FigureName.SQUARE,) * 2 + (FigureName.RECTANGLE,) * 4,
            ),
        ),
        # side faces 1 and 2 wide, 2 tall: rectangles and squares in turn
        (
            Prism(RECTANGLE, 2),
            SolidAttributes(
                SolidKind.PRISM,
                6,
                12,
                8,
                6,
                0,
                2,
                FigureName.RECTANGLE,
                (FigureName.RECTANGLE,) * 2 + (FigureName.RECTANGLE, FigureName.SQUARE) * 2,
            ),
        ),
        (
            Prism(RIGHT_TRIANGLE, 2),
            SolidAttributes(
                SolidKind.PRISM,
                5,
                9,
                6,
                5,
                0,
                2,
                FigureName.TRIANGLE,
                (
                    FigureName.TRIANGLE,
                    FigureName.TRIANGLE,
                    FigureName.SQUARE,
                    FigureName.RECTANGLE,
                    FigureName.SQUARE,
                ),
            ),
        ),
        # a regular hexagon 4 across has sides 2 long, as long as the prism is tall
        (
            Prism(RegularPolygon(6, 4), 2),
            SolidAttributes(
                SolidKind.PRISM,
                8,
                18,
                12,
                8,
                0,
                2,
                FigureName.HEXAGON,
                (FigureName.HEXAGON,) * 2 + (FigureName.SQUARE,) * 6,
            ),
        ),
        (
            Pyramid(SQUARE, 3),
            SolidAttributes(
                SolidKind.PYRAMID,
                5,
                8,
                5,
                5,
                0,
                1,
                FigureName.SQUARE,
                (FigureName.SQUARE,) + (FigureName.TRIANGLE,) * 4,
            ),
        ),
        (
            Pyramid(RegularPolygon(5), 2),
            SolidAttributes(
                SolidKind.PYRAMID,
                6,
                10,
                6,
                6,
                0,
                1,
                FigureName.PENTAGON,
                (FigureName.PENTAGON,) + (FigureName.TRIANGLE,) * 5,
            ),
        ),
        (
            Cylinder(2, 3),
            SolidAttributes(
                SolidKind.CYLINDER,
                None,
                None,
                0,
                2,
                1,
                2,
                FigureName.CIRCLE,
                (FigureName.CIRCLE, FigureName.CIRCLE),
            ),
        ),
        (
            Cone(2, 3),
            SolidAttributes(
                SolidKind.CONE, None, None, 1, 1, 1, 1, FigureName.CIRCLE, (FigureName.CIRCLE,)
            ),
        ),
        (Sphere(2), SolidAttributes(SolidKind.SPHERE, None, None, 0, 0, 1, 0, None, ())),
    ],
)
def test_solid_attributes(solid: Solid, expected: SolidAttributes) -> None:
    """A solid's counts and shapes; a curved solid's faces and edges aren't counted."""
    assert solid_attributes(solid) == expected


@pytest.mark.parametrize(
    ("solid", "name"),
    [
        (Prism(SQUARE, 2), SolidName.CUBE),
        (Prism(SQUARE, 3), SolidName.RECTANGULAR_PRISM),
        (Prism(TURNED_SQUARE, 2), SolidName.RECTANGULAR_PRISM),
        (Prism(RECTANGLE, 2), SolidName.RECTANGULAR_PRISM),
        (Prism(RIGHT_TRIANGLE, 2), SolidName.TRIANGULAR_PRISM),
        (Prism(EQUAL_TRIANGLE, 2), SolidName.TRIANGULAR_PRISM),
        (Prism(RegularPolygon(5), 2), SolidName.PENTAGONAL_PRISM),
        (Prism(RegularPolygon(6), 2), SolidName.HEXAGONAL_PRISM),
        (Prism(RegularPolygon(7), 2), SolidName.HEPTAGONAL_PRISM),
        (Prism(RegularPolygon(8), 2), SolidName.OCTAGONAL_PRISM),
        (Prism(PARALLELOGRAM, 2), None),
        (Prism(RegularPolygon(9), 2), None),
        (Pyramid(SQUARE, 3), SolidName.SQUARE_PYRAMID),
        (Pyramid(RECTANGLE, 3), SolidName.RECTANGULAR_PYRAMID),
        (Pyramid(RIGHT_TRIANGLE, 3), SolidName.TRIANGULAR_PYRAMID),
        (Pyramid(RegularPolygon(5), 2), SolidName.PENTAGONAL_PYRAMID),
        (Pyramid(RegularPolygon(6), 2), SolidName.HEXAGONAL_PYRAMID),
        (Pyramid(RegularPolygon(7), 2), SolidName.HEPTAGONAL_PYRAMID),
        (Pyramid(RegularPolygon(8), 2), SolidName.OCTAGONAL_PYRAMID),
        (Pyramid(PARALLELOGRAM, 3), None),
        (Pyramid(RegularPolygon(9), 2), None),
        (Cylinder(2, 3), SolidName.CYLINDER),
        (Cone(2, 3), SolidName.CONE),
        (Sphere(2), SolidName.SPHERE),
    ],
)
def test_solid_name(solid: Solid, name: SolidName | None) -> None:
    """A prism or pyramid is named by its base; a square prism is a cube only when it's as tall
    as it's wide."""
    assert solid_name(solid) is name
