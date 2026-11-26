"""
The pictures equivalent fractions questions show, all of a question's in one shape: the same
outline cut into each fraction's parts, groups of one kind of object, or number lines marked the
same way. A ``Drawer`` fixes the shape for a question, so that every picture it draws matches.

Every picture shades its parts from the first, as compared models are, unless it shows the larger
parts its shading makes: whole columns or rows of a grid or a group.
"""

import random
from collections.abc import Collection, Sequence
from dataclasses import dataclass, replace
from math import ceil

from core.drawn_objects import DrawnObject
from core.fraction_models.area_models import (
    CIRCLE_LIMITS,
    GRID_LIMITS,
    AreaModel,
    ConcaveOctagon,
    Grid,
    RadialPartition,
    RegularPolygon,
    equal_sizes,
    same_shape_parts,
)
from core.fraction_models.number_lines import (
    LABELLED_LINE_LIMITS,
    LINE_LIMITS,
    FractionLine,
    LengthUnit,
    LinePoint,
    Mark,
    TickLabels,
)
from core.fraction_models.object_groups import GROUP_LIMITS, ObjectGroup
from core.fraction_models.pictures import (
    GROUP_KINDS,
    GROUP_ROW,
    OTHER_OUTLINES,
    Picture,
    Representation,
    blank,
    can_show,
    show,
)
from core.written_numbers import UnreducedFraction

# The representations that draw a whole as an area model
AREA_REPRESENTATIONS = (
    Representation.STRIP,
    Representation.GRID,
    Representation.CIRCLE,
    Representation.OTHER_SHAPE,
)
# The representations that draw one picture for each fraction
PICTURED = (*AREA_REPRESENTATIONS, Representation.GROUP, Representation.LINE)
MARKINGS = ("jumps", "bar", "dot")  # how a number line shows a fraction
LARGER_MOST = 8  # the most columns or rows a grid or a group shows larger parts with
# Wholes drawn to scale, in squares of one size: (columns, rows) of each, different sizes
DIFFERENT_SIZES = (
    ((2, 1), (2, 2)),
    ((2, 1), (4, 2)),
    ((2, 2), (4, 2)),
    ((2, 2), (4, 4)),
    ((4, 1), (4, 2)),
    ((4, 1), (8, 2)),
    ((3, 1), (3, 2)),
    ((4, 2), (4, 4)),
)
# The same size: the same rectangle turned, or another shape with as many squares
SAME_SIZES = (
    ((4, 1), (1, 4)),
    ((4, 2), (2, 4)),
    ((3, 2), (2, 3)),
    ((4, 1), (2, 2)),
    ((8, 2), (4, 4)),
    ((8, 1), (4, 2)),
    ((6, 1), (3, 2)),
    ((6, 2), (4, 3)),
)


@dataclass(frozen=True)
class Drawer:
    """
    How a question's pictures are drawn, so that they match: as ``rep``, cut from the centre of
    ``outline`` for other shapes, groups of ``kind``, ``per_row`` to a row, and number lines in
    ``unit`` marked with ``marking``.
    """

    rep: Representation
    outline: RegularPolygon | ConcaveOctagon | None = None
    kind: DrawnObject | None = None
    per_row: int = 1
    marking: str = "dot"
    unit: LengthUnit | None = None

    def fits(self, parts: int) -> bool:
        """Return whether a picture of ``parts`` equal parts fits among the others."""
        if self.outline is not None:
            return parts <= CIRCLE_LIMITS.in_a_choice and parts in same_shape_parts(self.outline)
        return can_show(self.rep, [parts])

    def draw(self, fraction: UnreducedFraction) -> Picture:
        """Return a picture of ``fraction``, shaded or marked from the first part."""
        if self.outline is not None:
            return AreaModel(
                RadialPartition(self.outline, equal_sizes(fraction.denominator)),
                frozenset(range(fraction.numerator)),
            )
        if self.rep is Representation.GROUP:
            kind = self.kind or GROUP_KINDS[0]
            return ObjectGroup(
                kind, fraction.denominator, self.per_row, frozenset(range(fraction.numerator))
            )
        if self.rep is Representation.LINE:
            return line(fraction, self.marking, self.unit)
        return show(self.rep, [fraction])[0]

    def draw_all(self, fractions: Sequence[UnreducedFraction]) -> tuple[Picture, ...]:
        """Return a picture of each of ``fractions``, a group's rows as long as the largest
        group needs, so that every object is the same size."""
        drawer = self
        if self.rep is Representation.GROUP:
            drawer = replace(self, per_row=per_row(max(each.denominator for each in fractions)))
        return tuple(drawer.draw(each) for each in fractions)

    def divided(self, parts: int) -> Picture:
        """Return a whole cut into ``parts`` equal parts, a group of as many objects, or a
        number line divided into them, nothing shaded or marked."""
        if self.rep is Representation.LINE:
            return FractionLine(parts, unit=self.unit)
        return unshaded(self.draw(UnreducedFraction(0, parts)))

    def uncut(self, parts: Collection[int]) -> Picture:
        """Return a whole uncut, for the student to divide into one of ``parts``, or a number
        line showing only 0 and 1."""
        if self.outline is not None:
            return AreaModel(RadialPartition(self.outline, equal_sizes(1)))
        return blank(self.rep, parts)


def drawer(rep: Representation, parts: Collection[int], unit: LengthUnit | None = None) -> Drawer:
    """
    Return a drawer for ``rep`` that fits every one of ``parts``: other shapes on an outline cut
    into each, chosen at random, a group of objects of a kind chosen at random, its rows as long
    as the largest group needs, and number lines marked one way, chosen at random. ``rep`` must
    ``can_show`` them.
    """
    match rep:
        case Representation.OTHER_SHAPE:
            fitting = [
                outline
                for outline in OTHER_OUTLINES
                if max(parts) <= CIRCLE_LIMITS.in_a_choice
                and all(each in same_shape_parts(outline) for each in parts)
            ]
            return Drawer(rep, outline=random.choice(fitting))
        case Representation.GROUP:
            return Drawer(rep, kind=random.choice(GROUP_KINDS), per_row=per_row(max(parts)))
        case Representation.LINE:
            return Drawer(rep, marking=random.choice(MARKINGS), unit=unit)
        case _:
            return Drawer(rep)


def can_draw(rep: Representation, parts: Collection[int]) -> bool:
    """Return whether ``rep`` shows a picture of each of ``parts`` equal parts, all in one
    shape. No picture and a fraction wall draw none."""
    return rep in PICTURED and can_show(rep, parts)


def line(
    fraction: UnreducedFraction,
    marking: str,
    unit: LengthUnit | None = None,
    letter: str | None = None,
) -> FractionLine:
    """Return a number line in ``fraction``'s parts, showing it with ``marking``: jumps from 0,
    a shaded bar from 0, or a dot, lettered ``letter`` if there is one."""
    parts, count = fraction.denominator, fraction.numerator
    match marking:
        case "jumps":
            return FractionLine(parts, unit=unit, jumps=count)
        case "bar":
            return FractionLine(parts, unit=unit, bar_to=count)
        case _:
            return FractionLine(parts, unit=unit, points=(LinePoint(count, letter),))


def starred_line(fraction: UnreducedFraction) -> FractionLine:
    """Return a number line in ``fraction``'s parts with a star at it, every tick labelled when
    there's room, as a line read for its fraction is."""
    labels = (
        TickLabels.EVERY_TICK
        if fraction.denominator <= LABELLED_LINE_LIMITS.in_a_choice
        else TickLabels.WHOLES
    )
    return FractionLine(
        fraction.denominator,
        labels=labels,
        points=(LinePoint(fraction.numerator, mark=Mark.STAR),),
    )


def unshaded(picture: Picture) -> Picture:
    """Return ``picture`` with nothing shaded."""
    if isinstance(picture, AreaModel | ObjectGroup):
        return replace(picture, shaded=frozenset())
    return FractionLine(picture.parts, unit=picture.unit)


def per_row(count: int) -> int:
    """Return how many objects go in a row of a group of up to ``count``: one row of up to 4,
    else rows of up to ``GROUP_ROW``, as even as they can be."""
    rows = 1 if count <= 4 else max(2, ceil(count / GROUP_ROW))
    return ceil(count / rows)


# --- larger parts: a grid or a group whose shading makes whole columns or rows


def larger_layouts(fine: int, coarse: int) -> list[tuple[int, int, bool]]:
    """
    Return the ways a grid or a group of ``fine`` parts shows ``coarse`` larger parts, as
    (rows, columns, by columns): ``coarse`` columns of at least 2 rows, or ``coarse`` rows of at
    least 2 columns, neither past ``LARGER_MOST``.
    """
    if fine % coarse or fine == coarse or coarse < 2:
        return []
    other = fine // coarse
    found = []
    if coarse <= LARGER_MOST and 2 <= other <= LARGER_MOST:
        found.append((other, coarse, True))
        found.append((coarse, other, False))
    return found


def larger_shaded(rows: int, columns: int, by_columns: bool, count: int) -> frozenset[int]:
    """Return the parts, numbered along each row from the top left, of the first ``count``
    whole columns, or with ``by_columns`` false, rows."""
    if by_columns:
        return frozenset(row * columns + column for row in range(rows) for column in range(count))
    return frozenset(row * columns + column for row in range(count) for column in range(columns))


def larger_grid(fine: UnreducedFraction, layout: tuple[int, int, bool]) -> AreaModel:
    """Return a grid in ``layout`` showing ``fine`` as whole columns or rows."""
    rows, columns, by_columns = layout
    larger = columns if by_columns else rows
    count = fine.numerator * larger // fine.denominator
    return AreaModel(Grid(rows, columns), larger_shaded(rows, columns, by_columns, count))


def larger_group(
    fine: UnreducedFraction, layout: tuple[int, int, bool], kind: DrawnObject
) -> ObjectGroup:
    """Return a group of ``kind`` in ``layout`` showing ``fine`` as whole columns or rows."""
    rows, columns, by_columns = layout
    larger = columns if by_columns else rows
    count = fine.numerator * larger // fine.denominator
    return ObjectGroup(
        kind, rows * columns, columns, larger_shaded(rows, columns, by_columns, count)
    )


def larger_fits(rep: Representation, fine: int, coarse: int) -> bool:
    """Return whether ``rep`` shows a fraction in ``fine`` parts that's also one in ``coarse``
    parts: a grid or a group in whole columns or rows, a number line in either one's parts, and
    other area models in ``fine`` parts, whose shaded parts make larger ones."""
    match rep:
        case Representation.GRID:
            return fine <= GRID_LIMITS.in_a_choice and bool(larger_layouts(fine, coarse))
        case Representation.GROUP:
            return fine <= GROUP_LIMITS.in_a_choice and bool(larger_layouts(fine, coarse))
        case Representation.LINE:
            return min(fine, coarse) <= LINE_LIMITS.in_a_choice
        case Representation.STRIP | Representation.CIRCLE | Representation.OTHER_SHAPE:
            return can_show(rep, [fine])
        case _:
            return False


# --- wholes drawn to scale


# A hexagon pointed at the top and bottom, cut from its centre into 6 triangles
HEXAGON = RegularPolygon(6, on_corner=True)
TRIANGLES = 6
PIECES = (2, 3, 4)  # the triangles a piece of a hexagon keeps


def hexagon(shaded: int, kept: int = TRIANGLES) -> AreaModel:
    """Return a hexagon cut into 6 triangles from its centre, with only its first ``kept``
    triangles, the rest left out, and its first ``shaded`` shaded: a piece of a hexagon is drawn
    where it would be in the whole and at its size, so its triangles match the whole's."""
    return AreaModel(
        RadialPartition(HEXAGON, equal_sizes(TRIANGLES)),
        frozenset(range(shaded)),
        frozenset(range(kept, TRIANGLES)),
    )


def squares(columns: int, rows: int, shaded: int) -> AreaModel:
    """Return a rectangle of ``columns`` by ``rows`` equal squares, its first ``shaded`` shaded
    from the top left."""
    return AreaModel(Grid(rows, columns), frozenset(range(shaded)))


def to_scale(columns: int, rows: int, fraction: UnreducedFraction) -> AreaModel:
    """Return a rectangle of ``columns`` by ``rows`` equal squares, ``fraction`` of them shaded
    from the top left."""
    count = columns * rows * fraction.numerator // fraction.denominator
    return AreaModel(Grid(rows, columns), frozenset(range(count)))


def sizes_for(same: bool, bottoms: Sequence[int]) -> list[tuple[tuple[int, int], tuple[int, int]]]:
    """Return the pairs of wholes to scale, the same size or not, that a fraction over one of
    ``bottoms`` can shade both of in whole squares."""
    return [
        pair
        for pair in (SAME_SIZES if same else DIFFERENT_SIZES)
        if any(all((columns * rows) % bottom == 0 for columns, rows in pair) for bottom in bottoms)
    ]
