"""
Tests for the pictures equivalent fractions questions show: one shape for all of a question's
pictures, larger parts in whole columns or rows, and wholes drawn to scale.

``random.choice`` returns the last item: the last outline that fits, the last kind of object,
and the last way to mark a number line, a dot.
"""

from collections.abc import Collection

import pytest

from core.drawn_objects import DrawnObject
from core.equivalent_fractions.pictures import (
    Drawer,
    can_draw,
    drawer,
    hexagon,
    larger_fits,
    larger_grid,
    larger_group,
    larger_layouts,
    larger_shaded,
    line,
    per_row,
    sizes_for,
    squares,
    starred_line,
    to_scale,
    unshaded,
)
from core.fraction_models.area_models import (
    AreaModel,
    Circle,
    ConcaveOctagon,
    Grid,
    RadialPartition,
    RegularPolygon,
    Strip,
    equal_sizes,
)
from core.fraction_models.number_lines import FractionLine, LengthUnit, LinePoint, Mark, TickLabels
from core.fraction_models.object_groups import ObjectGroup
from core.fraction_models.pictures import Picture, Representation
from core.written_numbers import UnreducedFraction
from tests.helpers import choose_last

STRIP, GRID, CIRCLE, OTHER, GROUP, LINE, WALL, NONE = Representation
HEXAGON = RegularPolygon(6)


def _f(numerator: int, denominator: int) -> UnreducedFraction:
    """Return a fraction as written."""
    return UnreducedFraction(numerator, denominator)


@pytest.mark.parametrize(
    ("drawing", "parts", "expected"),
    [
        (Drawer(OTHER, outline=HEXAGON), 6, True),
        (Drawer(OTHER, outline=HEXAGON), 4, True),
        (Drawer(OTHER, outline=HEXAGON), 18, False),  # more than a choice of shapes shows
        (Drawer(STRIP), 24, True),
        (Drawer(STRIP), 25, False),
    ],
)
def test_drawer_fits(drawing: Drawer, parts: int, expected: bool) -> None:
    assert drawing.fits(parts) is expected


@pytest.mark.parametrize(
    ("drawing", "fraction", "expected"),
    [
        (
            Drawer(OTHER, outline=HEXAGON),
            _f(2, 6),
            AreaModel(RadialPartition(HEXAGON, equal_sizes(6)), frozenset(range(2))),
        ),
        # a group of the first kind unless one is given
        (
            Drawer(GROUP, per_row=4),
            _f(3, 8),
            ObjectGroup(DrawnObject.AMERICAN_FOOTBALL, 8, 4, frozenset(range(3))),
        ),
        (
            Drawer(LINE, marking="bar", unit=LengthUnit.MILE),
            _f(3, 4),
            FractionLine(4, unit=LengthUnit.MILE, bar_to=3),
        ),
        (Drawer(GRID), _f(3, 6), AreaModel(Grid(2, 3), frozenset(range(3)))),
    ],
)
def test_drawer_draw(drawing: Drawer, fraction: UnreducedFraction, expected: Picture) -> None:
    assert drawing.draw(fraction) == expected


@pytest.mark.parametrize(
    ("drawing", "fractions", "expected"),
    [
        # every group's rows as long as the largest needs
        (
            Drawer(GROUP, kind=DrawnObject.APPLE),
            (_f(1, 2), _f(5, 10)),
            (
                ObjectGroup(DrawnObject.APPLE, 2, 5, frozenset(range(1))),
                ObjectGroup(DrawnObject.APPLE, 10, 5, frozenset(range(5))),
            ),
        ),
        (
            Drawer(STRIP),
            (_f(1, 2), _f(2, 4)),
            (
                AreaModel(Strip(equal_sizes(2)), frozenset(range(1))),
                AreaModel(Strip(equal_sizes(4)), frozenset(range(2))),
            ),
        ),
    ],
)
def test_drawer_draw_all(
    drawing: Drawer, fractions: tuple[UnreducedFraction, ...], expected: tuple[Picture, ...]
) -> None:
    assert drawing.draw_all(fractions) == expected


@pytest.mark.parametrize(
    ("picture", "expected"),
    [
        (Drawer(LINE, unit=LengthUnit.FOOT).divided(4), FractionLine(4, unit=LengthUnit.FOOT)),
        (Drawer(CIRCLE).divided(4), AreaModel(RadialPartition(Circle(), equal_sizes(4)))),
        # uncut: an outline whole, a blank whole, or a line showing only 0 and 1
        (
            Drawer(OTHER, outline=ConcaveOctagon()).uncut([8]),
            AreaModel(RadialPartition(ConcaveOctagon(), equal_sizes(1))),
        ),
        (Drawer(STRIP).uncut([8]), AreaModel(Strip(equal_sizes(1)))),
        (Drawer(LINE).uncut([8]), FractionLine(1)),
    ],
)
def test_drawer_divided_and_uncut(picture: Picture, expected: Picture) -> None:
    assert picture == expected


@pytest.mark.parametrize(
    ("rep", "parts", "unit", "expected"),
    [
        # the last outline cut into each: a hexagon cut into 3 and 6, the star into 4 and 8
        (OTHER, (3, 6), None, Drawer(OTHER, outline=RegularPolygon(6, on_corner=True))),
        (OTHER, (4, 8), None, Drawer(OTHER, outline=ConcaveOctagon())),
        (GROUP, (4, 8), None, Drawer(GROUP, kind=DrawnObject.XYLOPHONE, per_row=4)),
        (LINE, (4, 8), LengthUnit.MILE, Drawer(LINE, unit=LengthUnit.MILE)),  # a dot
        (GRID, (4, 8), None, Drawer(GRID)),
    ],
)
def test_drawer(
    rep: Representation,
    parts: Collection[int],
    unit: LengthUnit | None,
    expected: Drawer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    choose_last(monkeypatch)
    assert drawer(rep, parts, unit) == expected


@pytest.mark.parametrize(
    ("rep", "parts", "expected"),
    [
        (STRIP, (4, 8), True),
        (STRIP, (4, 30), False),
        (WALL, (4, 8), False),  # draws no picture of each
        (NONE, (4, 8), False),
    ],
)
def test_can_draw(rep: Representation, parts: Collection[int], expected: bool) -> None:
    assert can_draw(rep, parts) is expected


@pytest.mark.parametrize(
    ("marking", "unit", "letter", "expected"),
    [
        ("jumps", None, None, FractionLine(4, jumps=3)),
        ("bar", LengthUnit.FOOT, None, FractionLine(4, unit=LengthUnit.FOOT, bar_to=3)),
        ("dot", None, "A", FractionLine(4, points=(LinePoint(3, "A"),))),
    ],
)
def test_line(
    marking: str, unit: LengthUnit | None, letter: str | None, expected: FractionLine
) -> None:
    assert line(_f(3, 4), marking, unit, letter) == expected


@pytest.mark.parametrize(
    ("fraction", "expected"),
    [
        (
            _f(3, 4),
            FractionLine(4, labels=TickLabels.EVERY_TICK, points=(LinePoint(3, mark=Mark.STAR),)),
        ),
        # too many ticks to label each
        (_f(9, 12), FractionLine(12, points=(LinePoint(9, mark=Mark.STAR),))),
    ],
)
def test_starred_line(fraction: UnreducedFraction, expected: FractionLine) -> None:
    assert starred_line(fraction) == expected


@pytest.mark.parametrize(
    ("picture", "expected"),
    [
        (AreaModel(Strip(equal_sizes(2)), frozenset({0})), AreaModel(Strip(equal_sizes(2)))),
        (
            ObjectGroup(DrawnObject.APPLE, 8, 4, frozenset({0, 1, 2})),
            ObjectGroup(DrawnObject.APPLE, 8, 4),
        ),
        (FractionLine(4, unit=LengthUnit.FOOT, bar_to=3), FractionLine(4, unit=LengthUnit.FOOT)),
    ],
)
def test_unshaded(picture: Picture, expected: Picture) -> None:
    assert unshaded(picture) == expected


@pytest.mark.parametrize(
    ("count", "expected"),
    [(3, 3), (4, 4), (5, 3), (8, 4), (9, 5), (16, 8), (17, 6), (24, 8)],
)
def test_per_row(count: int, expected: int) -> None:
    """One row of up to 4, else rows of up to 8, as even as they can be."""
    assert per_row(count) == expected


@pytest.mark.parametrize(
    ("fine", "coarse", "expected"),
    [
        (8, 4, [(2, 4, True), (4, 2, False)]),
        (8, 2, [(4, 2, True), (2, 4, False)]),
        (8, 8, []),  # no larger parts
        (8, 3, []),  # doesn't divide evenly
        (12, 1, []),
        (20, 2, []),  # columns of 10
        (18, 9, []),  # 9 columns
    ],
)
def test_larger_layouts(fine: int, coarse: int, expected: list[tuple[int, int, bool]]) -> None:
    assert larger_layouts(fine, coarse) == expected


@pytest.mark.parametrize(
    ("by_columns", "expected"),
    [(True, frozenset({0, 4})), (False, frozenset({0, 1, 2, 3}))],
)
def test_larger_shaded(by_columns: bool, expected: frozenset[int]) -> None:
    """The first column of 2 rows of 4, or the first row."""
    assert larger_shaded(2, 4, by_columns, 1) == expected


def test_larger_grid_and_group() -> None:
    """2/8 as the first of 4 columns, and 4/8 of a group as the first 2 of 4 rows."""
    assert (
        larger_grid(_f(2, 8), (2, 4, True)),
        larger_group(_f(4, 8), (4, 2, False), DrawnObject.APPLE),
    ) == (
        AreaModel(Grid(2, 4), frozenset({0, 4})),
        ObjectGroup(DrawnObject.APPLE, 8, 2, frozenset(range(4))),
    )


@pytest.mark.parametrize(
    ("rep", "fine", "coarse", "expected"),
    [
        (GRID, 8, 4, True),
        (GRID, 8, 3, False),
        (GRID, 30, 6, False),  # too many squares for a choice
        (GROUP, 8, 2, True),
        (GROUP, 30, 6, False),
        (LINE, 24, 12, True),  # a line in the coarser parts
        (LINE, 24, 13, False),
        (STRIP, 8, 4, True),
        (CIRCLE, 30, 15, False),
        (NONE, 8, 4, False),
    ],
)
def test_larger_fits(rep: Representation, fine: int, coarse: int, expected: bool) -> None:
    assert larger_fits(rep, fine, coarse) is expected


@pytest.mark.parametrize(
    ("picture", "expected"),
    [
        (
            hexagon(3),
            AreaModel(
                RadialPartition(RegularPolygon(6, on_corner=True), equal_sizes(6)),
                frozenset(range(3)),
            ),
        ),
        # a piece of 4 triangles, the last 2 left out
        (
            hexagon(1, 4),
            AreaModel(
                RadialPartition(RegularPolygon(6, on_corner=True), equal_sizes(6)),
                frozenset({0}),
                frozenset({4, 5}),
            ),
        ),
        (squares(2, 1, 1), AreaModel(Grid(1, 2), frozenset({0}))),
        (to_scale(4, 2, _f(3, 4)), AreaModel(Grid(2, 4), frozenset(range(6)))),
    ],
)
def test_wholes_to_scale(picture: AreaModel, expected: AreaModel) -> None:
    assert picture == expected


@pytest.mark.parametrize(
    ("same", "expected"),
    [
        (True, [((3, 2), (2, 3)), ((6, 1), (3, 2)), ((6, 2), (4, 3))]),
        (False, [((3, 1), (3, 2))]),
    ],
)
def test_sizes_for(same: bool, expected: list[tuple[tuple[int, int], tuple[int, int]]]) -> None:
    """The pairs of wholes whose squares thirds shade evenly."""
    assert sizes_for(same, [3]) == expected
