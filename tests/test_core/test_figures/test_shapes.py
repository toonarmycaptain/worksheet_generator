"""Tests for the pools of random flat figures and random poses."""

from collections.abc import Callable

import pytest

from core.figures.attributes import FigureName, figure_name, is_clear, is_regular
from core.figures.flat import Curve, CurvedShape, Figure, LatticePolygon, Pose, RegularPolygon
from core.figures.lattice import Lattice
from core.figures.shapes import (
    CURVED_SHAPES,
    TURNS,
    figures_named,
    polygons_with_sides,
    random_curved_shape,
    random_figure,
    random_polygon,
    random_pose,
    resting_pose,
)
from tests.helpers import LAST, choice_indexes, choice_returns, random_returns


@pytest.mark.parametrize(
    ("name", "count"),
    [
        (FigureName.TRIANGLE, 43),
        (FigureName.SQUARE, 4),
        (FigureName.RECTANGLE, 7),
        (FigureName.RHOMBUS, 6),
        (FigureName.PARALLELOGRAM, 27),
        (FigureName.TRAPEZOID, 58),
        (FigureName.QUADRILATERAL, 96),
        (FigureName.PENTAGON, 81),
        (FigureName.HEXAGON, 62),
        (FigureName.HEPTAGON, 9),
        (FigureName.OCTAGON, 50),
        (FigureName.POLYGON, 14),
        (FigureName.CIRCLE, 3),
        (FigureName.OVAL, 3),
    ],
)
def test_figures_named(name: FigureName, count: int) -> None:
    """Each pool holds one of each shape with its name, clear, turned or mirrored."""
    pool = figures_named(name)
    assert len(pool) == count
    assert all(
        figure_name(figure) is name
        and (not isinstance(figure, LatticePolygon) or is_clear(figure.corners, figure.lattice))
        for figure in pool
    )


@pytest.mark.parametrize(
    ("sides", "count"),
    [(3, 43), (4, 198), (5, 81), (6, 62), (7, 9), (8, 50), (9, 3), (10, 3), (11, 3), (12, 5)],
)
def test_polygons_with_sides(sides: int, count: int) -> None:
    """Every polygon in the pools with that many sides, a regular one among them."""
    pool = polygons_with_sides(sides)
    assert len(pool) == count
    assert all(
        isinstance(figure, LatticePolygon | RegularPolygon) and figure.sides == sides
        for figure in pool
    )


@pytest.mark.parametrize("sides", [2, 13])
def test_polygons_with_sides_out_of_range(sides: int) -> None:
    """The pools' polygons have 3 to 12 sides."""
    with pytest.raises(ValueError) as error:
        polygons_with_sides(sides)
    assert str(error.value) == f"Polygons in the pools have 3 to 12 sides, not {sides}."


def test_random_figure(monkeypatch: pytest.MonkeyPatch) -> None:
    """A random figure is one choice from the pool with its name."""
    offered = choice_returns(monkeypatch, [LAST])
    assert random_figure(FigureName.RHOMBUS) == figures_named(FigureName.RHOMBUS)[-1]
    assert offered == [figures_named(FigureName.RHOMBUS)]


def test_random_polygon(monkeypatch: pytest.MonkeyPatch) -> None:
    """A random polygon is one choice from the pool with its sides."""
    offered = choice_returns(monkeypatch, [RegularPolygon(9, 4)])
    assert random_polygon(9) == RegularPolygon(9, 4)
    assert offered == [polygons_with_sides(9)]


REGULAR = {(True, False)}
IRREGULAR = {(False, False), (False, True)}  # with dents and without


@pytest.mark.parametrize(
    ("pick", "drawn", "count", "kinds"),
    [
        (lambda: random_figure(FigureName.PENTAGON), [0.2], 78, IRREGULAR),
        (lambda: random_figure(FigureName.PENTAGON), [0.3], 3, REGULAR),
        (lambda: random_figure(FigureName.PENTAGON, 0.5), [0.3], 78, IRREGULAR),
        (lambda: random_figure(FigureName.PENTAGON, 0.0), [0.0], 3, REGULAR),
        (lambda: random_figure(FigureName.PENTAGON, dents=False), [0.2], 67, {(False, False)}),
        (lambda: random_figure(FigureName.POLYGON), [0.1], 2, {(False, True)}),
        # every heptagon without dents is regular: no chance drawn
        (lambda: random_figure(FigureName.HEPTAGON, dents=False), [], 3, REGULAR),
        # triangles and quadrilaterals aren't split
        (lambda: random_figure(FigureName.TRIANGLE), [], 43, {(True, False), (False, False)}),
        (lambda: random_polygon(8), [0.1], 47, IRREGULAR),
        (lambda: random_polygon(8), [0.9], 3, REGULAR),
        (lambda: random_polygon(8, dents=False), [0.1], 3, {(False, False)}),
        (lambda: random_polygon(4), [], 198, {(True, False), *IRREGULAR}),
        (lambda: random_polygon(4, dents=False), [], 189, {(True, False), (False, False)}),
    ],
)
def test_regular_or_irregular(
    monkeypatch: pytest.MonkeyPatch,
    pick: Callable[[], Figure],
    drawn: list[float],
    count: int,
    kinds: set[tuple[bool, bool]],
) -> None:
    """A polygon of 5 or more sides is picked irregular by chance, from the figures with dents
    unless they're left out."""
    random_returns(monkeypatch, drawn)
    offered = choice_indexes(monkeypatch, [0])
    pick()
    assert len(offered[0]) == count
    assert {
        (is_regular(figure), isinstance(figure, LatticePolygon) and bool(figure.dents))
        for figure in offered[0]
    } == kinds


REGULAR_OCTAGONS = tuple(each for each in polygons_with_sides(8) if is_regular(each))


@pytest.mark.parametrize(
    ("pick", "drawn", "count"),
    [
        # 43 triangles, one taken
        (lambda: random_polygon(3, taken={polygons_with_sides(3)[0]}), [], 42),
        # 47 irregular octagons, one taken
        (lambda: random_polygon(8, taken={polygons_with_sides(8)[0]}), [0.1], 46),
        # every regular octagon taken: any of the rest, with no chance drawn
        (lambda: random_polygon(8, taken=set(REGULAR_OCTAGONS)), [], 47),
        (lambda: random_curved_shape({CURVED_SHAPES[0], CURVED_SHAPES[1]}), [], 16),
    ],
)
def test_taken_figures_are_left_out(
    monkeypatch: pytest.MonkeyPatch, pick: Callable[[], Figure], drawn: list[float], count: int
) -> None:
    """A pick never offers a figure already taken."""
    random_returns(monkeypatch, drawn)
    offered = choice_indexes(monkeypatch, [0])
    pick()
    assert len(offered[0]) == count


def test_random_curved_shape(monkeypatch: pytest.MonkeyPatch) -> None:
    """A random curved shape is one choice from every curve in every size."""
    offered = choice_returns(monkeypatch, [CurvedShape(Curve.CRESCENT, 2)])
    assert random_curved_shape() == CurvedShape(Curve.CRESCENT, 2)
    assert offered == [CURVED_SHAPES]


def test_random_pose(monkeypatch: pytest.MonkeyPatch) -> None:
    """A random pose is a turn in steps of 15 degrees, mirrored or not."""
    offered = choice_returns(monkeypatch, [345, True])
    assert random_pose() == Pose(345, True)
    assert offered == [TURNS, (False, True)]


@pytest.mark.parametrize(
    ("figure", "expected"),
    [
        # a rectangle standing on a short side lies down on a long one
        (LatticePolygon(((0, 0), (1, 0), (1, 3), (0, 3))), Pose(270)),
        # a square on its corner turns to the nearest degree: its side rises 26.57 degrees
        (LatticePolygon(((1, 0), (3, 1), (2, 3), (0, 2))), Pose(207)),
        # a trapezoid whose longest side is a leg stands on its longer parallel side, already down
        (LatticePolygon(((0, 0), (1, 0), (4, 3), (0, 3))), Pose()),
        # a dart stands on a long outer side, never a side of its dent
        (LatticePolygon(((1, 0), (2, 3), (1, 1), (0, 3))), Pose(252)),
        # a triangle hanging from its longest side turns over
        (LatticePolygon(((0, 0), (4, 0), (2, 2))), Pose(180)),
        # of a parallelogram's two longest sides, the first, at the top
        (LatticePolygon(((0, 0), (3, 0), (4, 2), (1, 2))), Pose(180)),
        # on the triangle lattice: a triangle with equal sides onto its first side
        (LatticePolygon(((2, 0), (2, 2), (0, 2)), Lattice.TRIANGLE), Pose(240)),
        # a trapezoid already on its longer parallel side
        (LatticePolygon(((1, 0), (2, 0), (2, 1), (0, 1)), Lattice.TRIANGLE), Pose()),
        # already standing on a side
        (RegularPolygon(5, 3), Pose()),
        (CurvedShape(Curve.OVAL, 3), Pose()),
    ],
)
def test_resting_pose(figure: Figure, expected: Pose) -> None:
    """A resting pose stands a polygon on its longest outer side, a trapezoid on its longer
    parallel side, unmirrored, turned to the nearest degree."""
    assert resting_pose(figure) == expected
