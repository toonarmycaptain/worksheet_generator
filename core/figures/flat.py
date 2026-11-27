"""
Flat figures: polygons with corners on a lattice, regular polygons, curved shapes, figures cut
into numbered sections and dot grids, and how each is turned on the page.

A figure is described upright and unturned, its corners exact, so its attributes are worked out
from them; ``Pose`` turns or mirrors it only where it's drawn.
"""

from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction
from itertools import combinations
from math import cos, radians, sin

from core.figures.lattice import Corner, Lattice, area, cross, signed_area


@dataclass(frozen=True)
class Pose:
    """
    How a figure is turned on the page: flipped left to right first, if ``mirrored``, then
    turned ``turn`` degrees anticlockwise about its middle.

    Raises ``ValueError`` for a turn outside 0 to 359.
    """

    turn: int = 0
    mirrored: bool = False

    def __post_init__(self) -> None:
        if not 0 <= self.turn < 360:
            raise ValueError(f"A turn is 0 to 359 degrees, not {self.turn}.")


def _turns(corners: tuple[Corner, ...]) -> list[Fraction]:
    """Return the cross product at each corner of ``corners``, from its neighbours before and
    after it: 0 where the corner is on a straight line between them."""
    return [
        cross(corners[index - 1], corner, corners[(index + 1) % len(corners)])
        for index, corner in enumerate(corners)
    ]


def _segments_meet(start: Corner, end: Corner, other_start: Corner, other_end: Corner) -> bool:
    """Whether the side from ``start`` to ``end`` touches or crosses the one from
    ``other_start`` to ``other_end``."""

    def between(first: Corner, middle: Corner, last: Corner) -> bool:  # on a line, inside it
        return min(first[0], last[0]) <= middle[0] <= max(first[0], last[0]) and min(
            first[1], last[1]
        ) <= middle[1] <= max(first[1], last[1])

    sides = (
        cross(start, end, other_start),
        cross(start, end, other_end),
        cross(other_start, other_end, start),
        cross(other_start, other_end, end),
    )
    if (sides[0] > 0) != (sides[1] > 0) and (sides[2] > 0) != (sides[3] > 0) and 0 not in sides:
        return True
    touches = (
        (sides[0], start, other_start, end),
        (sides[1], start, other_end, end),
        (sides[2], other_start, start, other_end),
        (sides[3], other_start, end, other_end),
    )
    return any(side == 0 and between(first, middle, last) for side, first, middle, last in touches)


@dataclass(frozen=True)
class LatticePolygon:
    """
    A polygon: its ``corners`` in order round it, measured on ``lattice``. It can have dents.
    Every corner is a vertex, never on a straight line between its neighbours, and sides meet
    only where neighbours share a corner.

    Raises ``ValueError`` for fewer than 3 corners, a corner on a straight line, or sides that
    cross or touch.
    """

    corners: tuple[Corner, ...]
    lattice: Lattice = Lattice.SQUARE

    def __post_init__(self) -> None:
        corners = self.corners
        if len(corners) < 3 or 0 in _turns(corners):
            raise ValueError(
                f"A polygon needs 3 or more corners, none on a straight line, not {corners}."
            )
        sides = list(zip(corners, (*corners[1:], corners[0]), strict=True))
        for (index, (start, end)), (other, (other_start, other_end)) in combinations(
            enumerate(sides), 2
        ):
            neighbours = other - index in (1, len(sides) - 1)
            if not neighbours and _segments_meet(start, end, other_start, other_end):
                raise ValueError(f"A polygon's sides don't cross or touch, unlike {corners}.")

    @property
    def sides(self) -> int:
        """How many sides the polygon has, the same as its corners."""
        return len(self.corners)

    @property
    def dents(self) -> int:
        """How many corners point inwards."""
        way = signed_area(self.corners) > 0
        return sum((turn > 0) != way for turn in _turns(self.corners))


@dataclass(frozen=True)
class RegularPolygon:
    """
    A polygon of ``sides`` equal sides and equal angles, standing on a side, ``size`` lattice
    steps across the circle through its corners. Its corners aren't on a lattice, so a pentagon
    or an octagon with equal sides is one of these.

    Raises ``ValueError`` for fewer than 3 sides or a size that isn't positive.
    """

    sides: int
    size: int = 3

    def __post_init__(self) -> None:
        if self.sides < 3 or self.size < 1:
            raise ValueError(
                f"A regular polygon has 3 or more sides and a positive size, not {self.sides} "
                f"and {self.size}."
            )


def regular_corners(polygon: RegularPolygon) -> list[tuple[float, float]]:
    """Return ``polygon``'s corners, across and up from its middle in lattice steps, in order
    anticlockwise from the left end of the side it stands on."""
    sides, radius = polygon.sides, polygon.size / 2
    first = -90 - 180 / sides  # the left corner of the side it stands on
    return [
        (
            radius * cos(radians(first + 360 * index / sides)),
            radius * sin(radians(first + 360 * index / sides)),
        )
        for index in range(sides)
    ]


class Curve(StrEnum):
    """A shape with a curved edge. Values are stable identifiers for the API and storage."""

    CIRCLE = "circle"
    OVAL = "oval"
    HALF_CIRCLE = "half circle"
    BEAN = "bean"  # curved all round, with a dent in one side
    CRESCENT = "crescent"  # two curves meeting at two points
    ARC_BAND = "arc band"  # a curved band, a rainbow's shape, with straight ends


@dataclass(frozen=True)
class CurvedShape:
    """
    A shape with a curved edge, ``curve``, ``size`` lattice steps across, unturned: a
    crescent's is its height, across the circle its outer curve is part of.

    Raises ``ValueError`` for a size that isn't positive.
    """

    curve: Curve
    size: int = 3

    def __post_init__(self) -> None:
        if self.size < 1:
            raise ValueError(f"A curved shape's size is positive, not {self.size}.")


type Figure = LatticePolygon | RegularPolygon | CurvedShape


def straightened(corners: tuple[Corner, ...]) -> tuple[Corner, ...]:
    """Return ``corners`` without any corner on a straight line between its neighbours, which
    isn't a vertex."""
    return tuple(corner for corner, turn in zip(corners, _turns(corners), strict=True) if turn != 0)


@dataclass(frozen=True)
class CutFigure:
    """
    A polygon, ``outline``, cut by straight lines into ``sections``, each given by its corners
    in order round it, measured as the outline's are. The sections are numbered from 1 in the
    order given. A cut that ends on another section's side leaves that side straight, so the
    section's vertices are its corners that aren't on a straight line.

    The outline and every section have no dents, so a section's middle is inside it.

    Raises ``ValueError`` for an outline with a dent, a section with fewer than 3 corners, no
    area, a dent or a corner outside the outline, or sections whose areas don't add up to the
    outline's.
    """

    outline: LatticePolygon
    sections: tuple[tuple[Corner, ...], ...]

    def __post_init__(self) -> None:
        outline = self.outline.corners
        if self.outline.dents:
            raise ValueError(f"A cut figure's outline has no dents, unlike {outline}.")
        way = signed_area(outline) > 0
        sides = list(zip(outline, (*outline[1:], outline[0]), strict=True))
        for section in self.sections:
            if len(section) < 3 or area(section) == 0:
                raise ValueError(
                    f"A section needs 3 or more corners round some area, not {section}."
                )
            section_way = signed_area(section) > 0
            if any(turn != 0 and (turn > 0) != section_way for turn in _turns(section)):
                raise ValueError(f"A section has no dents, unlike {section}.")
            if not all(
                cross(start, end, corner) == 0 or (cross(start, end, corner) > 0) == way
                for corner in section
                for start, end in sides
            ):
                raise ValueError(f"A section's corners are in the outline, unlike {section}'s.")
        if sum(area(section) for section in self.sections) != area(outline):
            raise ValueError("The sections' areas add up to more or less than the outline's.")

    @property
    def section_figures(self) -> tuple[LatticePolygon, ...]:
        """Each section as a polygon of its vertices, in order."""
        return tuple(
            LatticePolygon(straightened(section), self.outline.lattice) for section in self.sections
        )


@dataclass(frozen=True)
class ShownFigure:
    """A figure or a cut figure, ``figure``, as it's turned on the page, ``pose``."""

    figure: Figure | CutFigure
    pose: Pose = Pose()


@dataclass(frozen=True)
class DotGrid:
    """
    A grid of dots, ``columns`` across and ``rows`` down, to draw on, with a polygon, ``drawn``,
    through some of its dots: its corners count dots across and down from the top-left one.

    Raises ``ValueError`` for fewer than 2 columns or rows, or a drawn polygon that isn't on the
    square lattice or has a corner that isn't a dot.
    """

    columns: int = 6
    rows: int = 6
    drawn: LatticePolygon | None = None

    def __post_init__(self) -> None:
        if self.columns < 2 or self.rows < 2:
            raise ValueError(
                f"A dot grid has 2 or more columns and rows, not {self.columns} by {self.rows}."
            )
        if self.drawn is not None and (
            self.drawn.lattice is not Lattice.SQUARE
            or not all(
                Fraction(x).denominator == 1
                and Fraction(y).denominator == 1
                and 0 <= x < self.columns
                and 0 <= y < self.rows
                for x, y in self.drawn.corners
            )
        ):
            raise ValueError(f"A drawn polygon's corners are the grid's dots, unlike {self.drawn}.")
