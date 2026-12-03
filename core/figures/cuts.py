"""
Figures cut into numbered sections: two drawn by hand, a triangle cut into 7 sections and a
square puzzle of 7 pieces, and outlines cut at random, freely or as puzzles on a grid.

A random cut is a straight line across one section, from a corner or a point a simple fraction
of the way along one of its sides to another such point, so every line meets a side at a
corner, a half, a third or a quarter of the way along, and never close beside a corner where
lines already meet. A puzzle's cuts instead run from dot to dot of the grid, across, down or
corner to corner of its squares, so its pieces are triangles, squares, rectangles,
parallelograms and trapezoids more often than not. Every section is a polygon with no dents and
clear, with room for its number, so the cuts that would make one that isn't are never chosen:
each cut is chosen from all those that are allowed, and none is tried and undone.
"""

import random
from collections import Counter
from collections.abc import Collection, Sequence
from fractions import Fraction
from itertools import combinations, product
from math import dist, gcd

from core.figures.attributes import FigureName, figure_name, is_clear
from core.figures.flat import CutFigure, LatticePolygon, straightened
from core.figures.lattice import Corner, Lattice, on_page

# How far along a side a cut can end: at its first corner, or a simple fraction of the way along
CUT_SHARES = (
    Fraction(0),
    Fraction(1, 4),
    Fraction(1, 3),
    Fraction(1, 2),
    Fraction(2, 3),
    Fraction(3, 4),
)
# The least room in a section, twice its area over its edge's length, as a share of the
# outline's: about the radius of the largest circle inside it. A cut takes the first that some
# section can be cut with, so a figure is cut into many sections only when it must be.
LEAST_ROOMS = (Fraction(1, 4), Fraction(1, 5), Fraction(1, 6))
# The least distance from a cut's end to a corner where lines already meet, unless it ends there,
# as a share of the outline's longest side
LEAST_GAP = Fraction(1, 8)
MOST_SECTIONS = 8
QUADRILATERAL = 4  # the sides of the sections a cut is steered at, unless told otherwise

# A triangle cut into 7 sections: a triangle at the top, a hexagon under it, then a triangle, a
# pentagon, a rectangle, a quadrilateral and a triangle along the bottom
TRIANGLE_IN_SEVEN = CutFigure(
    LatticePolygon(((12, 0), (24, 20), (0, 20))),
    (
        ((12, 0), (16, Fraction(20, 3)), (8, Fraction(20, 3))),
        ((8, Fraction(20, 3)), (16, Fraction(20, 3)), (18, 10), (15, 14), (9, 14), (6, 10)),
        ((0, 20), (4, Fraction(40, 3)), (4, 20)),
        ((4, Fraction(40, 3)), (6, 10), (9, 14), (9, 20), (4, 20)),
        ((9, 14), (15, 14), (15, 20), (9, 20)),
        ((18, 10), (20, Fraction(40, 3)), (15, 20), (15, 14)),
        ((20, Fraction(40, 3)), (24, 20), (15, 20)),
    ),
)

# A square puzzle of 7 pieces: 5 triangles, 2 large, 1 middle-sized and 2 small, a square
# standing on a corner and a parallelogram
SQUARE_PUZZLE = CutFigure(
    LatticePolygon(((0, 0), (4, 0), (4, 4), (0, 4))),
    (
        ((0, 0), (4, 0), (2, 2)),
        ((0, 0), (2, 2), (0, 4)),
        ((4, 2), (4, 4), (2, 4)),
        ((4, 0), (4, 2), (3, 1)),
        ((3, 1), (4, 2), (3, 3), (2, 2)),
        ((2, 2), (3, 3), (1, 3)),
        ((1, 3), (3, 3), (2, 4), (0, 4)),
    ),
)

# The triangle cut into 6 sections: the 7 with the triangle and the pentagon at the bottom left
# made one, a quadrilateral, so it has 3 quadrilaterals to the 7's 2
TRIANGLE_IN_SIX = CutFigure(
    TRIANGLE_IN_SEVEN.outline,
    (
        *TRIANGLE_IN_SEVEN.sections[:2],
        ((0, 20), (6, 10), (9, 14), (9, 20)),
        *TRIANGLE_IN_SEVEN.sections[4:],
    ),
)

CUT_BANK = (TRIANGLE_IN_SEVEN, SQUARE_PUZZLE, TRIANGLE_IN_SIX)

# Outlines to cut at random, each with no dents
CUT_OUTLINES = (
    LatticePolygon(((0, 0), (12, 0), (12, 12), (0, 12))),  # a square
    LatticePolygon(((0, 0), (18, 0), (18, 12), (0, 12))),  # a rectangle
    LatticePolygon(((12, 0), (24, 20), (0, 20))),  # a triangle with two sides the same length
    LatticePolygon(((0, 0), (20, 16), (0, 16))),  # a triangle with a right angle
    LatticePolygon(((6, 0), (18, 0), (24, 12), (0, 12))),  # a trapezoid
    LatticePolygon(((6, 0), (24, 0), (18, 12), (0, 12))),  # a parallelogram
    LatticePolygon(((9, 0), (18, 8), (18, 20), (0, 20), (0, 8))),  # a house
    LatticePolygon(  # a hexagon with equal sides
        ((6, 0), (12, 0), (12, 6), (6, 12), (0, 12), (0, 6)), Lattice.TRIANGLE
    ),
)


# Outlines to cut as puzzles, on the square lattice: squares, a rectangle, and a triangle with a
# right angle and two sides the same length, each large enough that seven pieces fit
PUZZLE_OUTLINES = (
    LatticePolygon(((0, 0), (6, 0), (6, 6), (0, 6))),
    LatticePolygon(((0, 0), (8, 0), (8, 8), (0, 8))),
    LatticePolygon(((0, 0), (8, 0), (8, 6), (0, 6))),
    LatticePolygon(((0, 0), (8, 8), (0, 8))),
)


def renumbered(cut: CutFigure) -> CutFigure:
    """Return ``cut`` with its sections numbered in a random order."""
    return CutFigure(cut.outline, tuple(random.sample(cut.sections, len(cut.sections))))


def random_cut(
    sections: int, quadrilaterals: Collection[int] = (), *, sides: int = QUADRILATERAL
) -> CutFigure:
    """
    Return one of the outlines to cut, at random, cut at random into ``sections`` sections, with
    one of ``quadrilaterals`` sections that have ``sides`` sides, quadrilaterals unless given,
    if given, as ``cut_at_random`` steers.

    Raises ``ValueError`` for fewer than 2 sections or more than 8.
    """
    return cut_at_random(random.choice(CUT_OUTLINES), sections, quadrilaterals, sides=sides)


def random_puzzle(
    sections: int,
    quadrilaterals: Collection[int] = (),
    names: Collection[FigureName] = (),
    only_triangles: bool = False,
) -> CutFigure:
    """
    Return one of the puzzle outlines, at random, cut at random on its grid into ``sections``
    pieces, with one of ``quadrilaterals`` pieces that are quadrilaterals, if given,
    quadrilaterals called ``names`` among them, if given, and with ``only_triangles``, every
    other piece a triangle, as ``cut_at_random`` steers.

    Raises ``ValueError`` for fewer than 2 pieces or more than 8, or when the outline can't be
    cut into so many.
    """
    return cut_at_random(
        random.choice(PUZZLE_OUTLINES),
        sections,
        quadrilaterals,
        grid=True,
        names=names,
        only_triangles=only_triangles,
    )


def quadrilateral_sections(cut: CutFigure) -> tuple[int, ...]:
    """Return the positions of ``cut``'s sections that are quadrilaterals, in order."""
    return sections_with(cut, QUADRILATERAL)


def sections_with(cut: CutFigure, sides: int) -> tuple[int, ...]:
    """Return the positions of ``cut``'s sections that have ``sides`` sides, in order."""
    return tuple(
        index for index, section in enumerate(cut.sections) if len(straightened(section)) == sides
    )


def section_name(cut: CutFigure, index: int) -> FigureName:
    """Return what ``cut``'s section at position ``index`` is called: a quadrilateral's most
    particular name."""
    polygon = LatticePolygon(straightened(cut.sections[index]), cut.outline.lattice)
    name = figure_name(polygon)
    assert name is not None  # a polygon always has a name
    return name


def cut_at_random(
    outline: LatticePolygon,
    sections: int,
    quadrilaterals: Collection[int] = (),
    *,
    grid: bool = False,
    names: Collection[FigureName] = (),
    only_triangles: bool = False,
    sides: int = QUADRILATERAL,
) -> CutFigure:
    """
    Return ``outline`` cut at random into ``sections`` sections, numbered in a random order.
    Each cut is across the roomiest section that can be cut, leaving the most room it can, so
    the sections come out much the same size. With ``grid``, every cut runs from dot to dot of
    the outline's lattice, across, down or corner to corner of its squares.

    With ``quadrilaterals``, each cut is chosen among those after which the cuts left could
    still make one of that many sections quadrilaterals, the last among those that do, so the
    figure nearly always has one of those counts; when no section has such a cut, among those
    that leave it nearest, and the count is whatever results (``sections_with`` tells it).
    With ``sides``, the sections counted are those with that many sides, not quadrilaterals;
    ``names`` and ``only_triangles`` are about quadrilaterals, so they take 4.

    With ``names``, the names of quadrilaterals to make, one name more than once for more
    than one, each cut is then chosen in the same way among those after which the cuts left
    could still make quadrilaterals with those names among that many; the count comes first, so
    a figure misses the names more often than the count, and its names are whatever results.
    With ``only_triangles``, each cut is then chosen in the same way among those after which the
    cuts left could still leave every section that isn't a quadrilateral a triangle, the fewest
    with more sides kept; this comes after the count and the names.

    Raises ``ValueError`` for fewer than 2 sections or more than 8, or when no section can be
    cut again before there are enough.
    """
    if not 2 <= sections <= MOST_SECTIONS:
        raise ValueError(f"A figure is cut into 2 to {MOST_SECTIONS} sections, not {sections}.")
    lattice = outline.lattice
    outline_room = _room(outline.corners, lattice)
    least_gap = float(LEAST_GAP) * max(_lengths(outline.corners, lattice))
    pieces = [outline.corners]
    while len(pieces) < sections:
        meets = {corner for piece in pieces for corner in piece}
        kept_names = _kept(pieces, names, lattice)  # cut last, so they stay
        roomiest = sorted(
            range(len(pieces)),
            key=lambda index: (index in kept_names, -_room(pieces[index], lattice)),
        )
        left = sections - len(pieces) - 1  # cuts left after this one
        # the cuts found so far that leave the count, the names, then only triangles besides,
        # nearest reach, by how far they're out of reach, then the fewest names missing and
        # sections of more sides
        found: (
            tuple[tuple[int, ...], int, list[tuple[tuple[Corner, ...], tuple[Corner, ...]]]] | None
        ) = None
        for least_room, index in product(LEAST_ROOMS, roomiest):
            piece = pieces[index]
            ends = [
                (side, share)
                for side in range(len(piece))
                for share in (_grid_shares(piece, side) if grid else CUT_SHARES)
                if _apart(_point(piece, side, share), meets, lattice, least_gap)
            ]
            cuts = _cuts(piece, ends, lattice, float(least_room) * outline_room, grid)
            if not cuts:
                continue
            others = [each for position, each in enumerate(pieces) if position != index]
            outs = [
                _out_of_reach(
                    [*others, *cut], left, quadrilaterals, names, only_triangles, lattice, sides
                )
                for cut in cuts
            ]
            nearest = min(outs)
            if found is None or nearest < found[0]:
                kept = [cut for cut, out in zip(cuts, outs, strict=True) if out == nearest]
                found = (nearest, index, kept)
            if nearest[:3] == (0, 0, 0):
                break
        if found is None:
            raise ValueError(f"No section of {outline} can be cut into {sections} clear sections.")
        _, index, cuts = found
        pieces[index : index + 1] = random.choice(cuts)
    return CutFigure(outline, tuple(random.sample(pieces, len(pieces))))


def _out_of_reach(
    pieces: Sequence[tuple[Corner, ...]],
    left: int,
    wanted: Collection[int],
    names: Collection[FigureName],
    only_triangles: bool,
    lattice: Lattice,
    sides: int = QUADRILATERAL,
) -> tuple[int, int, int, int, int]:
    """
    Return how far ``pieces`` are from having one of ``wanted`` sections with ``sides`` sides,
    quadrilaterals unless given, from having one
    of ``wanted`` with quadrilaterals called ``names`` among them, and with ``only_triangles``,
    from having no other section that isn't a triangle, beyond the ``left`` more cuts that
    could change it, each 0 when nothing is wanted; then how many of ``names`` are missing, and
    how many sections have more than 4 sides when only triangles are wanted besides. A cut takes
    away at most the section it cuts and makes at most two, but rarely two, so one each is what
    steers: each name missing takes a cut, which can make a quadrilateral or replace one, and
    each quadrilateral too many, or section of more sides, takes another.
    """
    count = sum(len(piece) == sides for piece in pieces)
    missing = len(names) - len(_kept(pieces, names, lattice))
    count_out = min((max(abs(count - each) - left, 0) for each in wanted), default=0)
    names_out = min(
        (
            max((count - each + missing if count > each else max(missing, each - count)) - left, 0)
            for each in wanted
        ),
        default=max(missing - left, 0),
    )
    more_sides = sum(len(piece) > 4 for piece in pieces) if only_triangles else 0
    return count_out, names_out, max(more_sides - left, 0), missing, more_sides


def _kept(
    pieces: Sequence[tuple[Corner, ...]], names: Collection[FigureName], lattice: Lattice
) -> set[int]:
    """Return the positions of ``pieces`` that are quadrilaterals called one of ``names``, as
    many of each name as ``names`` holds, the first found: the names found, and the sections to
    cut last."""
    wanted = Counter(names)
    kept = set()
    for position, piece in enumerate(pieces):
        if wanted and len(piece) == 4:
            name = figure_name(LatticePolygon(piece, lattice))
            if name is not None and wanted[name] > 0:
                wanted[name] -= 1
                kept.add(position)
    return kept


def _grid_shares(piece: tuple[Corner, ...], side: int) -> list[Fraction]:
    """Return how far along ``piece``'s side from corner ``side`` each dot of the square lattice
    on it is, from its first corner, before its last."""
    (x, y), (end_x, end_y) = piece[side], piece[(side + 1) % len(piece)]
    steps = gcd(int(end_x - x), int(end_y - y))
    return [Fraction(step, steps) for step in range(steps)]


def _apart(point: Corner, meets: set[Corner], lattice: Lattice, least_gap: float) -> bool:
    """Whether ``point`` is one of ``meets``, the corners where lines already meet, or at least
    ``least_gap`` from every one, on the page."""
    if point in meets:
        return True
    spot = on_page(point, lattice)
    return all(dist(spot, on_page(meet, lattice)) >= least_gap for meet in meets)


def _cuts(
    piece: tuple[Corner, ...],
    ends: list[tuple[int, Fraction]],
    lattice: Lattice,
    least_room: float,
    grid: bool = False,
) -> list[tuple[tuple[Corner, ...], tuple[Corner, ...]]]:
    """Return the two sections each allowed cut across ``piece`` makes, between two of
    ``ends``, each a side and a share of the way along it: with ``grid``, only cuts across, down
    or corner to corner of the lattice's squares."""
    found = []
    for (side, share), (other_side, other_share) in combinations(ends, 2):
        if side == other_side:
            continue
        if grid:
            (x, y), (end_x, end_y) = (
                _point(piece, side, share),
                _point(piece, other_side, other_share),
            )
            if x != end_x and y != end_y and abs(end_x - x) != abs(end_y - y):
                continue
        ring = _with_points(piece, (side, share), (other_side, other_share))
        start = ring.index(_point(piece, side, share))
        end = ring.index(_point(piece, other_side, other_share))
        # neither section has a corner on a straight line: a cut across a section with no dents
        # from one side to another leaves every corner a vertex
        first = tuple(ring[start : end + 1])
        second = (*ring[end:], *ring[: start + 1])
        if all(_allowed(section, lattice, least_room) for section in (first, second)):
            found.append((first, second))
    return found


def _point(piece: tuple[Corner, ...], side: int, share: Fraction) -> Corner:
    """Return the point ``share`` of the way along ``piece``'s side from corner ``side``."""
    (x, y), (end_x, end_y) = piece[side], piece[(side + 1) % len(piece)]
    return x + share * (end_x - x), y + share * (end_y - y)


def _with_points(piece: tuple[Corner, ...], *places: tuple[int, Fraction]) -> list[Corner]:
    """Return ``piece``'s corners with the points at ``places``, each a side and a share of the
    way along it, put in order round it."""
    ring: list[Corner] = []
    for side, corner in enumerate(piece):
        ring.append(corner)
        for share in sorted(share for place_side, share in places if place_side == side):
            if share:
                ring.append(_point(piece, side, share))
    return ring


def _allowed(section: tuple[Corner, ...], lattice: Lattice, least_room: float) -> bool:
    """Whether ``section`` is a clear polygon with room for its number."""
    return (
        len(section) >= 3 and _room(section, lattice) >= least_room and is_clear(section, lattice)
    )


def _lengths(corners: tuple[Corner, ...], lattice: Lattice) -> list[float]:
    """Return the length of each side round ``corners``, on the page."""
    points = [on_page(corner, lattice) for corner in corners]
    return [dist(point, points[index - 1]) for index, point in enumerate(points)]


def _room(corners: tuple[Corner, ...], lattice: Lattice) -> float:
    """Return twice the area inside ``corners`` over the length round them, on the page."""
    points = [on_page(corner, lattice) for corner in corners]
    edge = sum(_lengths(corners, lattice))
    twice_area = sum(
        x * next_y - next_x * y
        for (x, y), (next_x, next_y) in zip(points, points[1:] + points[:1], strict=True)
    )
    return abs(twice_area) / edge
