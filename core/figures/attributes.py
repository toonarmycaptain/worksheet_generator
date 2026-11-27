"""
A flat figure's attributes and name, worked out from its corners: its sides and vertices,
whether its sides are all the same length, its right angles, pairs of parallel sides, dents and
curves. And whether a polygon is clear: nothing about it nearly something it isn't, such as two
sides almost parallel, so a student judging by eye sees what it is.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from itertools import combinations
from math import atan2, degrees, dist

from core.figures.flat import Curve, CurvedShape, Figure, LatticePolygon, RegularPolygon
from core.figures.lattice import Corner, Lattice, cross, dot, on_page, squared_length

# How near a polygon comes to something it isn't, judged by eye, before it isn't clear
NEAREST_PARALLEL = 12  # degrees between two sides that aren't parallel
NEAREST_RIGHT = 10  # degrees from a right angle, at a corner that isn't one
FLATTEST_CORNER = 20  # degrees from a straight line, at a corner, either way
SHARPEST_CORNER = 15  # degrees, at a corner
EQUAL_LOOK = 1.3  # the longest side over the shortest, when they aren't all the same length
LONGEST_OVER_SHORTEST = 6  # the most the longest side is of the shortest


class FigureName(StrEnum):
    """
    What a figure is called. A quadrilateral's is the most particular name it has: a square,
    not a rectangle, and a quadrilateral only when it's none of the others. Values are stable
    identifiers for the API and storage, and the words a question uses.
    """

    TRIANGLE = "triangle"
    SQUARE = "square"
    RECTANGLE = "rectangle"
    RHOMBUS = "rhombus"
    PARALLELOGRAM = "parallelogram"
    TRAPEZOID = "trapezoid"
    QUADRILATERAL = "quadrilateral"
    PENTAGON = "pentagon"
    HEXAGON = "hexagon"
    HEPTAGON = "heptagon"
    OCTAGON = "octagon"
    POLYGON = "polygon"  # more than 8 sides
    CIRCLE = "circle"
    OVAL = "oval"


# A polygon's name from how many sides it has
POLYGON_NAMES = {
    3: FigureName.TRIANGLE,
    4: FigureName.QUADRILATERAL,
    5: FigureName.PENTAGON,
    6: FigureName.HEXAGON,
    7: FigureName.HEPTAGON,
    8: FigureName.OCTAGON,
}

# Curved shapes whose edges have no corners; the others' corners aren't counted as vertices
_NO_CORNERS = frozenset({Curve.CIRCLE, Curve.OVAL, Curve.BEAN})


@dataclass(frozen=True)
class FigureAttributes:
    """
    A figure's attributes. A polygon's ``sides`` and ``vertices`` are counts. A curved shape's
    are ``None``, except its vertices are 0 when its edge has no corners, such as a circle's: a
    half circle's corners, where its curve meets its straight side, aren't counted as vertices
    or as not. ``right_angles`` and ``parallel_pairs``, the pairs of sides that are parallel,
    are 0 for a curved shape, and ``dents``, the corners pointing inwards, are a polygon's.
    """

    polygon: bool
    sides: int | None
    vertices: int | None
    congruent_sides: bool  # all the same length
    right_angles: int
    parallel_pairs: int
    dents: int
    curved: bool


def attributes(figure: Figure) -> FigureAttributes:
    """Return ``figure``'s attributes."""
    match figure:
        case CurvedShape():
            vertices = 0 if figure.curve in _NO_CORNERS else None
            return FigureAttributes(False, None, vertices, False, 0, 0, 0, True)
        case RegularPolygon():
            sides = figure.sides
            right_angles = 4 if sides == 4 else 0
            parallel_pairs = sides // 2 if sides % 2 == 0 else 0
            return FigureAttributes(
                True, sides, sides, True, right_angles, parallel_pairs, 0, False
            )
        case LatticePolygon():
            return _polygon_attributes(figure)


def _polygon_attributes(polygon: LatticePolygon) -> FigureAttributes:
    """Return a lattice polygon's attributes, from its corners."""
    corners, lattice = polygon.corners, polygon.lattice
    count = len(corners)
    sides = list(zip(corners, (*corners[1:], corners[0]), strict=True))
    lengths = {squared_length(start, end, lattice) for start, end in sides}
    angles = _angles([on_page(corner, lattice) for corner in corners])
    right_angles = sum(
        angle < 180
        and dot(corner, corners[index - 1], corner, corners[(index + 1) % count], lattice) == 0
        for index, (corner, angle) in enumerate(zip(corners, angles, strict=True))
    )
    parallel_pairs = sum(_parallel(side, other) for side, other in combinations(sides, 2))
    return FigureAttributes(
        True, count, count, len(lengths) == 1, right_angles, parallel_pairs, polygon.dents, False
    )


def _angles(points: Sequence[tuple[float, float]]) -> list[float]:
    """Return the angle inside a polygon at each of its corners, ``points`` on the page in order
    round it, in degrees: more than 180 at a dent."""
    turns = []
    for index, (x, y) in enumerate(points):
        before_x, before_y = points[index - 1]
        after_x, after_y = points[(index + 1) % len(points)]
        run, rise = x - before_x, y - before_y
        next_run, next_rise = after_x - x, after_y - y
        turns.append(
            degrees(atan2(run * next_rise - rise * next_run, run * next_run + rise * next_rise))
        )
    way = 1 if sum(turns) > 0 else -1
    return [180 - way * turn for turn in turns]


def is_regular(figure: Figure) -> bool:
    """Whether ``figure`` is a regular polygon: its sides all the same length and its angles all
    the same size, such as a square or a triangle with equal sides."""
    match figure:
        case CurvedShape():
            return False
        case RegularPolygon():
            return True
        case LatticePolygon():
            if figure.dents or not attributes(figure).congruent_sides:
                return False
            angles = _angles([on_page(corner, figure.lattice) for corner in figure.corners])
            return max(angles) - min(angles) < 1e-6


def figure_name(figure: Figure) -> FigureName | None:
    """Return what ``figure`` is called, or ``None`` for a curved shape without a name: a bean,
    a crescent, a half circle or an arc band."""
    match figure:
        case CurvedShape():
            return {Curve.CIRCLE: FigureName.CIRCLE, Curve.OVAL: FigureName.OVAL}.get(figure.curve)
        case RegularPolygon():
            if figure.sides == 4:
                return FigureName.SQUARE
            return POLYGON_NAMES.get(figure.sides, FigureName.POLYGON)
        case LatticePolygon():
            if figure.sides != 4 or figure.dents:
                return POLYGON_NAMES.get(figure.sides, FigureName.POLYGON)
            return _quadrilateral_name(attributes(figure))


def _quadrilateral_name(found: FigureAttributes) -> FigureName:
    """Return the most particular name of a quadrilateral with no dents, from its attributes."""
    if found.parallel_pairs == 2:
        if found.right_angles == 4:
            return FigureName.SQUARE if found.congruent_sides else FigureName.RECTANGLE
        return FigureName.RHOMBUS if found.congruent_sides else FigureName.PARALLELOGRAM
    if found.parallel_pairs == 1:
        return FigureName.TRAPEZOID
    return FigureName.QUADRILATERAL


def is_clear(corners: Sequence[Corner], lattice: Lattice) -> bool:
    """
    Whether nothing about the polygon with ``corners``, in order round it on ``lattice``, is
    nearly something it isn't, judged by eye: no two sides almost parallel, no corner almost a
    right angle, almost straight or very sharp, and its sides neither almost all the same length
    nor one many times another. Exact sums are done only for what's near a limit.
    """
    points = [on_page(corner, lattice) for corner in corners]
    count = len(corners)
    sides = [(index, (index + 1) % count) for index in range(count)]
    directions = [
        degrees(atan2(points[end][1] - points[start][1], points[end][0] - points[start][0]))
        for start, end in sides
    ]
    for (side, direction), (other, other_direction) in combinations(
        zip(sides, directions, strict=True), 2
    ):
        apart = abs(direction - other_direction) % 180
        if min(apart, 180 - apart) < NEAREST_PARALLEL and not _parallel(
            (corners[side[0]], corners[side[1]]), (corners[other[0]], corners[other[1]])
        ):
            return False
    for index, angle in enumerate(_angles(points)):
        if abs(angle - 180) < FLATTEST_CORNER or angle < SHARPEST_CORNER:
            return False
        corner, before, after = corners[index], corners[index - 1], corners[(index + 1) % count]
        if (
            min(abs(angle - 90), abs(angle - 270)) < NEAREST_RIGHT
            and dot(corner, before, corner, after, lattice) != 0
        ):
            return False
    lengths = [dist(points[start], points[end]) for start, end in sides]
    if max(lengths) > LONGEST_OVER_SHORTEST * min(lengths):
        return False
    return not (
        max(lengths) < EQUAL_LOOK * min(lengths)
        and len({squared_length(corners[start], corners[end], lattice) for start, end in sides}) > 1
    )


def _parallel(side: tuple[Corner, Corner], other: tuple[Corner, Corner]) -> bool:
    """Whether two sides, each from its start to its end, are parallel."""
    (start, end), (first, last) = side, other
    return (
        cross(
            (0, 0), (end[0] - start[0], end[1] - start[1]), (last[0] - first[0], last[1] - first[1])
        )
        == 0
    )
