"""
The pictures unit fractions questions show: a whole cut into equal parts, or a group of objects;
a whole cut into unequal parts that looks as if it might show a unit fraction, for the claims and
statements that need one; and two or three models of the same whole, cut equally and not.

Every picture is small enough to be one of two side by side.
"""

import random
from fractions import Fraction
from math import ceil

from core.drawn_objects import DrawnObject
from core.fraction_models.area_models import (
    CIRCLE_LIMITS,
    EQUILATERAL_TRIANGLE,
    GRID_LIMITS,
    HALF_HEXAGON,
    REGULAR_HEXAGON,
    SLICED_CIRCLE_LIMITS,
    STRIP_LIMITS,
    STRIPED_SHAPE_LIMITS,
    AreaModel,
    Circle,
    ConcaveOctagon,
    CutShape,
    Grid,
    Polygon,
    RadialPartition,
    Rectangle,
    RegularPolygon,
    SlicedCircle,
    Split,
    Strip,
    equal_sizes,
    same_shape_parts,
    striped,
    uneven_sizes,
)
from core.fraction_models.object_groups import GROUP_LIMITS, ObjectGroup
from core.fraction_models.pictures import GROUP_KINDS
from core.fraction_models.splits import POLYGONS, other_shape_splits
from core.unit_fractions.data import Picture, Representation

GROUP_ROW = 8  # the most objects in a row of a group
UNEQUAL_MOST_PARTS = 12  # unequal parts stay easy to tell apart, and to count, up to this many
# A rectangle twice as wide as it's high, which a grid of equal parts and one of unequal parts
# both cut, so that the two are the same size
_WIDE = Polygon(((0, 0), (2, 0), (2, 1), (0, 1)))
# Shapes whose stripes, parallel to a side and evenly spaced, are unequal but look as if they
# might not be
_UNEQUAL_STRIPED = (EQUILATERAL_TRIANGLE, HALF_HEXAGON, REGULAR_HEXAGON)


def equal_splits(rep: Representation, parts: int) -> list[Split]:
    """
    Return the ways ``rep``, an area representation, cuts a whole into ``parts`` equal parts,
    small enough to be one of two pictures side by side: a strip, a grid of at least 2 rows and
    2 columns, a circle cut from its centre, or any of the other shapes in
    ``core.fraction_models.splits``. None for fewer than 2 parts.
    """
    if parts < 2:
        return []
    match rep:
        case Representation.STRIP:
            return [Strip(equal_sizes(parts))] if parts <= STRIP_LIMITS.in_a_choice else []
        case Representation.GRID:
            return [Grid(rows, columns) for rows, columns in grid_shapes(parts)]
        case Representation.CIRCLE:
            if parts > CIRCLE_LIMITS.in_a_choice:
                return []
            return [RadialPartition(Circle(), equal_sizes(parts))]
        case Representation.OTHER_SHAPE:
            return list(other_shape_splits(parts, in_a_choice=True))
        case _:
            return []


def grid_shapes(parts: int) -> list[tuple[int, int]]:
    """Return the ways ``parts`` equal parts make a grid of at least 2 rows and 2 columns, small
    enough to be one of two pictures side by side, as (rows, columns), no more rows than
    columns."""
    if parts > GRID_LIMITS.in_a_choice:
        return []
    return [
        (rows, parts // rows)
        for rows in range(2, parts + 1)
        if parts % rows == 0 and parts // rows >= rows
    ]


def can_show(rep: Representation, parts: int) -> bool:
    """Return whether ``rep`` shows a whole cut into ``parts`` equal parts, or a group of that
    many objects, small enough to be one of two pictures side by side."""
    if rep is Representation.GROUP:
        return 2 <= parts <= GROUP_LIMITS.in_a_choice
    return bool(equal_splits(rep, parts))


def picture(
    rep: Representation,
    parts: int,
    shaded: frozenset[int],
    kind: DrawnObject | None = None,
) -> Picture:
    """
    Return a picture in ``rep``, which ``can_show`` ``parts`` parts, with those numbered in
    ``shaded`` shaded: a group of objects of ``kind``, or of one drawn at random, or a whole cut
    one of the ways ``equal_splits`` allows, chosen at random.
    """
    if rep is Representation.GROUP:
        return ObjectGroup(kind or random.choice(GROUP_KINDS), parts, per_row(parts), shaded)
    return AreaModel(random.choice(equal_splits(rep, parts)), shaded)


def per_row(count: int) -> int:
    """Return how many of ``count`` objects go in a row: one row of up to ``GROUP_ROW``, else
    rows of up to that many, as even as they can be."""
    rows = ceil(count / GROUP_ROW)
    return ceil(count / rows)


def scattered(parts: int, count: int) -> frozenset[int]:
    """Return ``count`` of a picture's ``parts`` to shade, chosen at random."""
    return frozenset(random.sample(range(parts), count))


def cut_lines(split: Split) -> int | None:
    """
    Return how many straight lines cut a whole into ``split``'s parts, when that's a number a
    student might count instead of the parts: a strip's lines across, a grid's lines across and
    down, and the lines through the middle of a circle or a shape that's the same either side of
    its centre, cut into an even number of equal parts from it. ``None`` for any other cut.
    """
    if isinstance(split, Strip):
        return split.parts - 1
    if isinstance(split, Grid):
        return split.rows - 1 + split.columns - 1
    if isinstance(split, RadialPartition) and split.equal_parts and split.parts % 2 == 0:
        outline = split.outline
        if isinstance(outline, RegularPolygon) and outline.sides % 2:
            return None  # a cut to one side meets no cut on the other side
        return split.parts // 2
    return None


# --- unequal parts


def can_cut_unequally(rep: Representation, parts: int) -> bool:
    """Return whether ``rep`` shows a whole cut into ``parts`` unequal parts: every area
    representation up to ``UNEQUAL_MOST_PARTS`` parts, but a grid, which needs 3 or more."""
    if rep in (Representation.GROUP, Representation.NONE):
        return False
    smallest = 3 if rep is Representation.GRID else 2
    return smallest <= parts <= UNEQUAL_MOST_PARTS


def unequal_split(rep: Representation, parts: int) -> Split:
    """
    Return a whole in ``rep`` cut into ``parts`` unequal parts, which ``can_cut_unequally``
    allows, one of several ways chosen at random: a strip in parts of different widths; a circle
    cut from its centre into parts of different sizes, or across into slices, which look alike;
    another shape cut from its centre, or a triangle or a hexagon into stripes; or a rectangle of
    two rows cut into different numbers of parts.
    """
    match rep:
        case Representation.STRIP:
            return Strip(_shuffled(uneven_sizes(parts)))
        case Representation.CIRCLE:
            ways: list[Split] = [RadialPartition(Circle(), _shuffled(uneven_sizes(parts)))]
            if 3 <= parts <= SLICED_CIRCLE_LIMITS.in_a_choice:
                ways.append(SlicedCircle(parts, horizontal=random.random() < 0.5))
            return random.choice(ways)
        case Representation.OTHER_SHAPE:
            outline = random.choice((*POLYGONS, ConcaveOctagon()))
            ways = [RadialPartition(outline, _shuffled(uneven_sizes(parts)))]
            if parts <= STRIPED_SHAPE_LIMITS.in_a_choice:
                shape = random.choice(_UNEQUAL_STRIPED)
                stripes = striped(shape, parts, random.randrange(len(shape.corners)))
                if not stripes.equal_parts:  # a hexagon's 2 stripes are halves
                    ways.append(stripes)
            return random.choice(ways)
        case _:
            top = random.choice([each for each in range(1, parts) if 2 * each != parts])
            return two_rows(top, parts - top)


def two_rows(top: int, bottom: int) -> CutShape:
    """Return a rectangle twice as wide as it's high, cut across its middle, its top row into
    ``top`` equal parts and its bottom row into ``bottom``, numbered along the top row, then the
    bottom: unequal unless the rows have the same number."""
    pieces = []
    for count, upper, lower in ((top, Fraction(0), Fraction(1, 2)), (bottom, Fraction(1, 2), 1)):
        width = Fraction(2, count)
        for index in range(count):
            left, right = index * width, (index + 1) * width
            pieces.append(((left, upper), (right, upper), (right, lower), (left, lower)))
    return CutShape(_WIDE, tuple(pieces))


def wide_grid(rows: int, columns: int) -> CutShape:
    """Return a rectangle twice as wide as it's high, the size ``two_rows`` cuts, cut into
    ``rows`` rows of ``columns`` equal parts, numbered along each row from the top left."""
    width, height = Fraction(2, columns), Fraction(1, rows)
    return CutShape(
        _WIDE,
        tuple(
            (
                (column * width, row * height),
                ((column + 1) * width, row * height),
                ((column + 1) * width, (row + 1) * height),
                (column * width, (row + 1) * height),
            )
            for row in range(rows)
            for column in range(columns)
        ),
    )


def _shuffled(sizes: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    """Return ``sizes`` in a random order."""
    return tuple(random.sample(sizes, len(sizes)))


# --- models of the same whole


def can_pair(rep: Representation, parts: int) -> bool:
    """
    Return whether ``rep`` shows two models of the same whole, each cut into ``parts`` parts,
    one equal and one not: a strip or a circle up to ``UNEQUAL_MOST_PARTS``; another shape cut
    from its centre into parts of one shape; or a rectangle of two rows of unequal parts beside
    one of 2 or more rows of equal parts.
    """
    if not can_cut_unequally(rep, parts):
        return False
    if rep is Representation.OTHER_SHAPE:
        return bool(_pair_outlines(parts))
    if rep is Representation.GRID:
        return bool(grid_shapes(parts))
    return True


def same_whole_models(
    rep: Representation, parts: int, equal: int, unequal: int
) -> tuple[tuple[Split, ...], tuple[Split, ...]]:
    """
    Return models of the same whole in ``rep``, which ``can_pair`` allows: ``equal`` of them cut
    into ``parts`` equal parts, grids of different shapes while there are more, and ``unequal``
    of them, 1 or 2, cut into as many unequal parts, each a different way: a strip's or a
    shape's sizes in another order, a circle's too or sliced across, or a rectangle's two rows
    split differently.
    """
    sizes = _shuffled(uneven_sizes(parts))
    turned = [sizes[turn:] + sizes[:turn] for turn in range(unequal)]  # unequal sizes never match
    match rep:
        case Representation.STRIP:
            return (Strip(equal_sizes(parts)),) * equal, tuple(Strip(each) for each in turned)
        case Representation.CIRCLE:
            cuts: list[Split] = [RadialPartition(Circle(), each) for each in turned]
            if 3 <= parts <= SLICED_CIRCLE_LIMITS.in_a_choice and random.random() < 0.5:
                cuts[-1] = SlicedCircle(parts, horizontal=random.random() < 0.5)
            return (RadialPartition(Circle(), equal_sizes(parts)),) * equal, tuple(cuts)
        case Representation.OTHER_SHAPE:
            outline = random.choice(_pair_outlines(parts))
            return (
                (RadialPartition(outline, equal_sizes(parts)),) * equal,
                tuple(RadialPartition(outline, each) for each in turned),
            )
        case _:
            shapes = random.sample(grid_shapes(parts), len(grid_shapes(parts)))
            tops = random.sample([each for each in range(1, parts) if 2 * each != parts], unequal)
            return (
                tuple(wide_grid(*shapes[index % len(shapes)]) for index in range(equal)),
                tuple(two_rows(top, parts - top) for top in tops),
            )


def _pair_outlines(parts: int) -> list[RegularPolygon | Rectangle | ConcaveOctagon]:
    """Return the outlines cut from their centres into ``parts`` parts of one shape, few enough
    for one of two pictures side by side."""
    if parts > CIRCLE_LIMITS.in_a_choice:
        return []
    return [
        outline for outline in (*POLYGONS, ConcaveOctagon()) if parts in same_shape_parts(outline)
    ]
