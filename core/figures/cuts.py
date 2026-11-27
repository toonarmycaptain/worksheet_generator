"""
Figures cut into numbered sections: two drawn by hand, a triangle cut into 7 sections and a
square puzzle of 7 pieces, and outlines cut at random.

A random cut is a straight line across one section, from a corner or a point a simple fraction
of the way along one of its sides to another such point, so every line meets a side at a
corner, a half, a third or a quarter of the way along, and never close beside a corner where
lines already meet. Every section is a polygon with no dents and clear, with room for its
number, so the cuts that would make one that isn't are never chosen: each cut is chosen from all
those that are allowed, and none is tried and undone.
"""

import random
from fractions import Fraction
from itertools import combinations, product
from math import dist

from core.figures.attributes import is_clear
from core.figures.flat import CutFigure, LatticePolygon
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

CUT_BANK = (TRIANGLE_IN_SEVEN, SQUARE_PUZZLE)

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


def renumbered(cut: CutFigure) -> CutFigure:
    """Return ``cut`` with its sections numbered in a random order."""
    return CutFigure(cut.outline, tuple(random.sample(cut.sections, len(cut.sections))))


def random_cut(sections: int) -> CutFigure:
    """
    Return one of the outlines to cut, at random, cut at random into ``sections`` sections.

    Raises ``ValueError`` for fewer than 2 sections or more than 8.
    """
    return cut_at_random(random.choice(CUT_OUTLINES), sections)


def cut_at_random(outline: LatticePolygon, sections: int) -> CutFigure:
    """
    Return ``outline`` cut at random into ``sections`` sections, numbered in a random order.
    Each cut is across the roomiest section that can be cut, leaving the most room it can, so
    the sections come out much the same size.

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
        roomiest = sorted(range(len(pieces)), key=lambda index: -_room(pieces[index], lattice))
        cuts: list[tuple[tuple[Corner, ...], tuple[Corner, ...]]] = []
        for least_room, index in product(LEAST_ROOMS, roomiest):
            ends = [
                (side, share)
                for side in range(len(pieces[index]))
                for share in CUT_SHARES
                if _apart(_point(pieces[index], side, share), meets, lattice, least_gap)
            ]
            cuts = _cuts(pieces[index], ends, lattice, float(least_room) * outline_room)
            if cuts:
                break
        if not cuts:
            raise ValueError(f"No section of {outline} can be cut into {sections} clear sections.")
        pieces[index : index + 1] = random.choice(cuts)
    return CutFigure(outline, tuple(random.sample(pieces, len(pieces))))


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
) -> list[tuple[tuple[Corner, ...], tuple[Corner, ...]]]:
    """Return the two sections each allowed cut across ``piece`` makes, between two of
    ``ends``, each a side and a share of the way along it."""
    found = []
    for (side, share), (other_side, other_share) in combinations(ends, 2):
        if side == other_side:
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
