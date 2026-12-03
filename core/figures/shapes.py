"""
Random flat figures for questions to show, by name or by how many sides they have, and random
poses to turn them in.

Each pick comes from a pool of figures built once, every one clear, so no figure is
nearly something it isn't, and every polygon on the square lattice at least 2 steps across or
down. Triangles and quadrilaterals without dents are every one with corners on a small grid;
pentagons and hexagons without dents are every one on a smaller grid. Families add the rest:
rhombuses, figures with dents (darts, notched pentagons, L shapes, chevrons, arrows, U and T
shapes and pluses), houses, octagons with cut corners, figures on the triangle lattice
(triangles with equal sides, rhombuses, parallelograms, trapezoids and hexagons made of them),
regular polygons that aren't on a lattice, and curved shapes. A pool keeps one of each shape,
turned or mirrored, since a pose turns and mirrors it. A polygon of 5 or more sides is picked
regular most of the time and irregular by chance, and a pick can leave out figures with dents.
A pose turns a figure at random, or stands it on a side.
"""

import random
from collections.abc import Collection, Iterator, Sequence
from fractions import Fraction
from functools import cache
from itertools import combinations, product
from math import atan2, degrees

from core.figures.attributes import FigureName, figure_name, is_clear, is_regular
from core.figures.flat import Curve, CurvedShape, Figure, LatticePolygon, Pose, RegularPolygon
from core.figures.lattice import Corner, Lattice, cross, on_page, squared_length

GRID_ACROSS, GRID_DOWN = 5, 4  # triangles' and quadrilaterals' corners: 0 to 4 across, 0 to 3 down
SMALL_GRID = 4  # pentagons' and hexagons' corners: 0 to 3 across and down
SIZES = (2, 3, 4)  # regular polygons' and curved shapes' sizes, in lattice steps
MOST_SIDES = 12
TURNS = tuple(range(0, 360, 15))  # a pose's turns, in degrees
# A polygon with this many sides or more is regular, unless it's picked irregular
REGULAR_FROM_SIDES = 5
IRREGULAR_SHARE = 0.25  # how often such a polygon is picked irregular, when it can be either

type _Points = tuple[tuple[int, int], ...]


def random_figure(
    name: FigureName, irregular_share: float = IRREGULAR_SHARE, dents: bool = True
) -> Figure:
    """
    Return a random figure called ``name``, never one with a dent unless ``dents``. A polygon
    named by its sides, a pentagon or more, is irregular ``irregular_share`` of the time and
    regular the rest, when its pool has both.

    Raises ``IndexError`` for a name no figure without a dent has, when ``dents`` is False.
    """
    pool = figures_named(name) if dents else _without_dents(figures_named(name))
    if name in _NAMED_BY_SIDES:
        return _regular_or_not(pool, irregular_share)
    return random.choice(pool)


def random_polygon(
    sides: int,
    irregular_share: float = IRREGULAR_SHARE,
    dents: bool = True,
    taken: Collection[Figure] = (),
) -> Figure:
    """
    Return a random polygon with ``sides`` sides, 3 to 12, never one with a dent unless
    ``dents``, nor one of ``taken``. One with ``REGULAR_FROM_SIDES`` or more is irregular
    ``irregular_share`` of the time and regular the rest, when its pool has both.

    Raises ``IndexError`` when every such polygon is taken.
    """
    pool = polygons_with_sides(sides) if dents else _without_dents(polygons_with_sides(sides))
    if sides >= REGULAR_FROM_SIDES:
        return _regular_or_not(pool, irregular_share, taken)
    return random.choice(_left(pool, taken))


# Names given by how many sides a polygon has, of REGULAR_FROM_SIDES or more
_NAMED_BY_SIDES = frozenset(
    {
        FigureName.PENTAGON,
        FigureName.HEXAGON,
        FigureName.HEPTAGON,
        FigureName.OCTAGON,
        FigureName.POLYGON,
    }
)


def _regular_or_not(
    pool: tuple[Figure, ...], irregular_share: float, taken: Collection[Figure] = ()
) -> Figure:
    """Return a random figure from ``pool``, not one of ``taken``: an irregular one
    ``irregular_share`` of the time and a regular one the rest, or any one when what's left has
    only one kind."""
    regular, irregular = (_left(part, taken) for part in _split_regular(pool))
    if regular and irregular:
        return random.choice(irregular if random.random() < irregular_share else regular)
    return random.choice(_left(pool, taken))


def _left(pool: tuple[Figure, ...], taken: Collection[Figure]) -> tuple[Figure, ...]:
    """Return ``pool``'s figures that aren't in ``taken``: ``pool`` itself when none is."""
    return tuple(figure for figure in pool if figure not in taken) if taken else pool


@cache
def _without_dents(pool: tuple[Figure, ...]) -> tuple[Figure, ...]:
    """Return ``pool``'s figures that have no dents."""
    return tuple(
        figure for figure in pool if not (isinstance(figure, LatticePolygon) and figure.dents)
    )


@cache
def _split_regular(pool: tuple[Figure, ...]) -> tuple[tuple[Figure, ...], tuple[Figure, ...]]:
    """Return ``pool``'s regular polygons, then the rest."""
    return (
        tuple(figure for figure in pool if is_regular(figure)),
        tuple(figure for figure in pool if not is_regular(figure)),
    )


def random_curved_shape(taken: Collection[Figure] = ()) -> CurvedShape:
    """Return a random curved shape, of a random size, not one of ``taken``."""
    return random.choice(
        tuple(shape for shape in CURVED_SHAPES if shape not in taken) if taken else CURVED_SHAPES
    )


def random_pose() -> Pose:
    """Return a random pose: a turn in steps of 15 degrees, mirrored or not."""
    return Pose(random.choice(TURNS), random.choice((False, True)))


def resting_pose(figure: Figure) -> Pose:
    """
    Return the pose that stands ``figure`` on a side, unmirrored: a polygon on its longest side
    with the whole figure on one side of it, a trapezoid on the longer of its parallel sides, so
    a rectangle lies long side down. The turn is to the nearest degree. A regular polygon and a
    curved shape already stand so.
    """
    if not isinstance(figure, LatticePolygon):
        return Pose()
    corners, lattice = figure.corners, figure.lattice
    count = len(corners)
    sides = [(corners[index], corners[(index + 1) % count]) for index in range(count)]
    outer = [
        (start, end)
        for start, end in sides
        if len({cross(start, end, corner) > 0 for corner in corners if corner not in (start, end)})
        == 1
    ]
    if figure_name(figure) is FigureName.TRAPEZOID:
        outer = [
            side
            for side in outer
            if any(
                other != side and _direction_cross(side, other) == 0
                for other in sides  # parallel to another side
            )
        ]
    start, end = max(outer, key=lambda side: squared_length(side[0], side[1], lattice))
    (start_x, start_down), (end_x, end_down) = on_page(start, lattice), on_page(end, lattice)
    # across and up, as the figure is drawn: the side's direction, then the turn that lays it
    # flat with the figure above it
    direction = degrees(atan2(start_down - end_down, end_x - start_x))
    middle = [on_page(corner, lattice) for corner in corners]
    middle_x = sum(x for x, _ in middle) / count
    middle_up = -sum(down for _, down in middle) / count
    above = (end_x - start_x) * (middle_up + start_down) - (start_down - end_down) * (
        middle_x - start_x
    ) > 0
    return Pose(round(-direction if above else 180 - direction) % 360)


def _direction_cross(side: tuple[Corner, Corner], other: tuple[Corner, Corner]) -> Fraction:
    """Return the cross product of two sides' directions: 0 when they're parallel."""
    (start, end), (first, last) = side, other
    return cross(
        (0, 0), (end[0] - start[0], end[1] - start[1]), (last[0] - first[0], last[1] - first[1])
    )


CURVED_SHAPES = tuple(CurvedShape(curve, size) for curve in Curve for size in SIZES)


@cache
def figures_named(name: FigureName) -> tuple[Figure, ...]:
    """Return every figure in the pools called ``name``."""
    return tuple(figure for figure in _all_figures() if figure_name(figure) is name)


@cache
def polygons_with_sides(sides: int) -> tuple[Figure, ...]:
    """
    Return every polygon in the pools with ``sides`` sides.

    Raises ``ValueError`` for fewer than 3 sides or more than 12.
    """
    if not 3 <= sides <= MOST_SIDES:
        raise ValueError(f"Polygons in the pools have 3 to {MOST_SIDES} sides, not {sides}.")
    return tuple(
        figure
        for figure in _all_figures()
        if isinstance(figure, LatticePolygon | RegularPolygon) and figure.sides == sides
    )


@cache
def _all_figures() -> tuple[Figure, ...]:
    """Return every figure in the pools."""
    regular = tuple(
        RegularPolygon(sides, size)
        for sides in range(3, MOST_SIDES + 1)
        if sides not in (3, 4, 6)  # these are on a lattice
        for size in SIZES
    )
    return (*_square_lattice_polygons(), *_triangle_lattice_polygons(), *regular, *CURVED_SHAPES)


def _square_lattice_polygons() -> tuple[LatticePolygon, ...]:
    """Return one of each clear polygon from the grids and families on the square lattice."""
    grid = list(product(range(GRID_ACROSS), range(GRID_DOWN)))
    small = list(product(range(SMALL_GRID), range(SMALL_GRID)))
    found: dict[_Points, LatticePolygon] = {}
    for points in (
        *_convex(grid, 3),
        *_convex(grid, 4),
        *_convex(small, 5),
        *_convex(small, 6),
        *_families(),
    ):
        key = _canonical(points)
        if key not in found and max(_extent(key)) >= 2 and is_clear(key, Lattice.SQUARE):
            found[key] = LatticePolygon(key)
    return tuple(found.values())


def _convex(points: Sequence[tuple[int, int]], count: int) -> Iterator[_Points]:
    """Yield the corners of every polygon with no dents and ``count`` corners among
    ``points``."""
    for chosen in combinations(points, count):
        hull = _hull(chosen)
        if len(hull) == count:
            yield hull


def _hull(points: Sequence[tuple[int, int]]) -> _Points:
    """Return the corners of the smallest polygon with no dents round ``points``, in order,
    leaving out any on a straight line."""
    ordered = sorted(points)

    def turn(origin: tuple[int, int], first: tuple[int, int], second: tuple[int, int]) -> int:
        return (first[0] - origin[0]) * (second[1] - origin[1]) - (first[1] - origin[1]) * (
            second[0] - origin[0]
        )

    def chain(along: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
        kept: list[tuple[int, int]] = []
        for point in along:
            while len(kept) >= 2 and turn(kept[-2], kept[-1], point) <= 0:
                kept.pop()
            kept.append(point)
        return kept

    lower, upper = chain(ordered), chain(ordered[::-1])
    return tuple(lower[:-1] + upper[:-1])


def _families() -> Iterator[_Points]:
    """Yield the corners of the families' polygons on the square lattice."""
    for across, down, depth in product(range(1, 4), range(2, 5), range(1, 4)):
        if depth < down:  # a dart: an arrowhead with a notch
            yield (across, 0), (2 * across, down), (across, depth), (0, down)
    for across, down in product(range(1, 4), repeat=2):
        if across != down:  # a rhombus, its diagonals across and down
            yield (across, 0), (2 * across, down), (across, 2 * down), (0, down)
    for width, height, depth in product(range(2, 5), range(2, 5), range(1, 4)):
        if depth < width and height % 2 == 0:  # a rectangle notched on one side
            yield (0, 0), (width, 0), (width, height), (0, height), (depth, height // 2)
    for half, roof, walls in product((1, 2), (1, 2), (1, 2, 3)):  # a house
        yield (0, roof), (half, 0), (2 * half, roof), (2 * half, roof + walls), (0, roof + walls)
    for step, width, upper, height in product(range(1, 4), range(2, 5), range(1, 4), range(2, 5)):
        if step < width and upper < height:  # an L shape
            yield (0, 0), (step, 0), (step, upper), (width, upper), (width, height), (0, height)
    for across, lean, half in product((1, 2), (1, 2), (1, 2)):  # a chevron
        yield (
            (0, 0),
            (across, 0),
            (across + lean, half),
            (across, 2 * half),
            (0, 2 * half),
            (lean, half),
        )
    for shaft, head, half in product((1, 2, 3), (1, 2), (2,)):  # an arrow
        yield (
            (0, 1),
            (shaft, 1),
            (shaft, 0),
            (shaft + head, half),
            (shaft, 2 * half),
            (shaft, 2 * half - 1),
            (0, 2 * half - 1),
        )
    for width, height in product((3, 4), (3, 4)):  # an octagon with cut corners
        yield (
            (1, 0),
            (width - 1, 0),
            (width, 1),
            (width, height - 1),
            (width - 1, height),
            (1, height),
            (0, height - 1),
            (0, 1),
        )
    for arm, gap, height, depth in product((1, 2), (1, 2), (2, 3, 4), (1, 2, 3)):
        width = 2 * arm + gap
        if depth < height:  # a U shape
            yield (
                (0, 0),
                (arm, 0),
                (arm, depth),
                (arm + gap, depth),
                (arm + gap, 0),
                (width, 0),
                (width, height),
                (0, height),
            )
    for side, stem, bar, height in product((1, 2), (1, 2), (1, 2), (2, 3, 4)):
        if bar < height:  # a T shape
            yield (
                (0, 0),
                (2 * side + stem, 0),
                (2 * side + stem, bar),
                (side + stem, bar),
                (side + stem, height),
                (side, height),
                (side, bar),
                (0, bar),
            )
    for arm in (1, 2):  # a plus
        yield tuple(
            (arm * x, arm * y)
            for x, y in (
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


def _canonical(points: _Points) -> _Points:
    """
    Return one way to write a polygon's corners that's the same however it's turned in quarter
    turns, mirrored or moved: of each turn and mirror, moved to touch 0 across and down,
    clockwise on the page, from its first corner in order, the least.
    """
    ways = []
    for swap, flip_x, flip_y in product((False, True), repeat=3):
        moved = [
            ((y if swap else x) * (-1 if flip_x else 1), (x if swap else y) * (-1 if flip_y else 1))
            for x, y in points
        ]
        left, top = min(x for x, _ in moved), min(y for _, y in moved)
        shifted = [(x - left, y - top) for x, y in moved]
        if _twice_area(shifted) < 0:
            shifted.reverse()
        first = shifted.index(min(shifted))
        ways.append(tuple(shifted[first:] + shifted[:first]))
    return min(ways)


def _twice_area(points: Sequence[tuple[int, int]]) -> int:
    """Return twice the signed area inside ``points``: positive clockwise on the page."""
    return sum(
        x * next_y - next_x * y
        for (x, y), (next_x, next_y) in zip(points, (*points[1:], points[0]), strict=True)
    )


def _extent(points: _Points) -> tuple[int, int]:
    """Return how far across and down ``points`` reach, from 0."""
    return max(x for x, _ in points), max(y for _, y in points)


def _triangle_lattice_polygons() -> tuple[LatticePolygon, ...]:
    """Return the clear figures made of triangles with equal sides."""
    shapes: list[_Points] = []
    for side in (2, 3):
        shapes.append(((side, 0), (side, side), (0, side)))  # a triangle with equal sides
        shapes.append(((0, 0), (side, 0), (side, side), (0, side)))  # a rhombus
    for across, down in ((3, 1), (1, 3), (3, 2), (2, 3), (4, 2)):  # a parallelogram
        shapes.append(((0, 0), (across, 0), (across, down), (0, down)))
    for top, down in ((1, 1), (1, 2), (2, 1), (2, 2), (3, 1)):  # a trapezoid
        shapes.append(((down, 0), (down + top, 0), (down + top, down), (0, down)))
    for side in (1, 2):  # a hexagon with equal sides
        shapes.append(
            ((side, 0), (2 * side, 0), (2 * side, side), (side, 2 * side), (0, 2 * side), (0, side))
        )
    return tuple(
        LatticePolygon(shape, Lattice.TRIANGLE)
        for shape in shapes
        if is_clear(shape, Lattice.TRIANGLE)
    )
