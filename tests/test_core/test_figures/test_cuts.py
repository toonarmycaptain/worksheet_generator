"""
Tests for figures cut into numbered sections: those drawn by hand, random cuts, and puzzles cut
on a grid, steered to a count of quadrilaterals, names among them, and triangles besides.
"""

import random
from collections.abc import Sequence
from fractions import Fraction
from typing import Any

import pytest

from core.figures import cuts
from core.figures.attributes import FigureName, figure_name, is_clear
from core.figures.cuts import (
    CUT_OUTLINES,
    PUZZLE_OUTLINES,
    SQUARE_PUZZLE,
    TRIANGLE_IN_SEVEN,
    TRIANGLE_IN_SIX,
    _cuts,
    _grid_shares,
    _kept,
    _out_of_reach,
    cut_at_random,
    quadrilateral_sections,
    random_cut,
    random_puzzle,
    renumbered,
    section_name,
)
from core.figures.flat import CutFigure, LatticePolygon
from core.figures.lattice import Corner, Lattice, area
from tests.helpers import (
    LAST,
    choice_indexes,
    choice_returns,
    choose_last,
    sample_first,
    sample_returns,
)

SQUARE = CUT_OUTLINES[0]  # 12 across and down
# the square, cut by the last allowed cut: from 2/3 of the way along its bottom, from the right,
# to 3/4 of the way up its left side
SQUARE_IN_TWO = CutFigure(
    SQUARE,
    (((4, 12), (0, 12), (0, 3)), ((0, 3), (0, 0), (12, 0), (12, 12), (4, 12))),
)
# the square cut down the middle, then the right half across: the left half has a corner on a
# straight line where the second cut ends, so it's a rectangle
STRAIGHT_CORNER = CutFigure(
    SQUARE,
    (
        ((0, 0), (6, 0), (6, 6), (6, 12), (0, 12)),
        ((6, 0), (12, 0), (12, 6), (6, 6)),
        ((6, 6), (12, 6), (12, 12), (6, 12)),
    ),
)
# on the triangle lattice, a figure with four equal sides and no right angles is a rhombus
RHOMBUSES_IN_TWO = CutFigure(
    LatticePolygon(((0, 0), (12, 0), (12, 6), (0, 6)), Lattice.TRIANGLE),
    (((0, 0), (6, 0), (6, 6), (0, 6)), ((6, 0), (12, 0), (12, 6), (6, 6))),
)
SIX_SQUARE = PUZZLE_OUTLINES[0]  # 6 across and down
EIGHT_BY_SIX = PUZZLE_OUTLINES[2]
# pieces, by their corners
SQUARE_PIECE = ((0, 0), (2, 0), (2, 2), (0, 2))
RECTANGLE_PIECE = ((0, 0), (4, 0), (4, 2), (0, 2))
PARALLELOGRAM_PIECE = ((0, 0), (2, 0), (3, 1), (1, 1))
TRAPEZOID_PIECE = ((0, 0), (4, 0), (3, 2), (1, 2))
DART_PIECE = ((0, 0), (2, 1), (4, 0), (2, 4))
TRIANGLE_PIECE = ((0, 0), (2, 0), (0, 2))
PENTAGON_PIECE = ((0, 0), (2, 0), (3, 1), (2, 2), (0, 2))


@pytest.mark.parametrize(
    ("cut", "names"),
    [
        (
            TRIANGLE_IN_SEVEN,
            (
                FigureName.TRIANGLE,
                FigureName.HEXAGON,
                FigureName.TRIANGLE,
                FigureName.PENTAGON,
                FigureName.SQUARE,
                FigureName.TRAPEZOID,
                FigureName.TRIANGLE,
            ),
        ),
        (
            SQUARE_PUZZLE,
            (
                FigureName.TRIANGLE,
                FigureName.TRIANGLE,
                FigureName.TRIANGLE,
                FigureName.TRIANGLE,
                FigureName.SQUARE,
                FigureName.TRIANGLE,
                FigureName.PARALLELOGRAM,
            ),
        ),
        (
            # the 7 with its bottom left triangle and pentagon made one quadrilateral
            TRIANGLE_IN_SIX,
            (
                FigureName.TRIANGLE,
                FigureName.HEXAGON,
                FigureName.QUADRILATERAL,
                FigureName.SQUARE,
                FigureName.TRAPEZOID,
                FigureName.TRIANGLE,
            ),
        ),
    ],
)
def test_cut_bank(cut: CutFigure, names: tuple[FigureName, ...]) -> None:
    """The figures drawn by hand have sections of these kinds, in order."""
    assert tuple(figure_name(section) for section in cut.section_figures) == names


def test_renumbered(monkeypatch: pytest.MonkeyPatch) -> None:
    """Renumbering puts the same sections in a random order."""
    sections = list(SQUARE_PUZZLE.sections[::-1])
    sample_returns(monkeypatch, [sections])
    assert renumbered(SQUARE_PUZZLE) == CutFigure(SQUARE_PUZZLE.outline, tuple(sections))


@pytest.mark.parametrize(
    ("sections", "expected"),
    [
        (2, SQUARE_IN_TWO),
        # the pentagon is the roomier, so it's cut: 1/3 of the way along its bottom, from the
        # right, to 3/4 of the way along the first cut, from the bottom
        (
            3,
            CutFigure(
                SQUARE,
                (
                    ((4, 12), (0, 12), (0, 3)),
                    ((Fraction(28, 3), 12), (4, 12), (1, Fraction(21, 4))),
                    (
                        (1, Fraction(21, 4)),
                        (0, 3),
                        (0, 0),
                        (12, 0),
                        (12, 12),
                        (Fraction(28, 3), 12),
                    ),
                ),
            ),
        ),
    ],
)
def test_cut_at_random(monkeypatch: pytest.MonkeyPatch, sections: int, expected: CutFigure) -> None:
    """Each cut is the chosen one of those allowed, across the roomiest section."""
    choose_last(monkeypatch)
    sample_first(monkeypatch)
    assert cut_at_random(SQUARE, sections) == expected


@pytest.mark.parametrize(
    ("outline", "sections", "message"),
    [
        (SQUARE, 1, "A figure is cut into 2 to 8 sections, not 1."),
        (SQUARE, 9, "A figure is cut into 2 to 8 sections, not 9."),
        # every section would have a corner sharper than 15 degrees
        (
            LatticePolygon(((0, 0), (12, 0), (0, 1))),
            2,
            "No section of LatticePolygon(corners=((0, 0), (12, 0), (0, 1)), "
            "lattice=<Lattice.SQUARE: 'square'>) can be cut into 2 clear sections.",
        ),
    ],
)
def test_cut_at_random_refused(outline: LatticePolygon, sections: int, message: str) -> None:
    """A figure is cut into 2 to 8 sections, each clear."""
    with pytest.raises(ValueError) as error:
        cut_at_random(outline, sections)
    assert str(error.value) == message


def test_random_cut(monkeypatch: pytest.MonkeyPatch) -> None:
    """A random cut is of one of the outlines to cut."""
    offered = choice_returns(monkeypatch, [SQUARE, LAST])
    sample_first(monkeypatch)
    assert random_cut(2) == SQUARE_IN_TWO
    assert offered[0] == CUT_OUTLINES


@pytest.mark.parametrize("outline", CUT_OUTLINES)
def test_seven_clear_sections(outline: LatticePolygon) -> None:
    """Every outline can be cut at random into 7 sections, each a clear polygon."""
    random.seed(0)
    cut = cut_at_random(outline, 7)
    assert len(cut.sections) == 7
    assert all(is_clear(section.corners, section.lattice) for section in cut.section_figures)


@pytest.mark.parametrize(
    ("cut", "expected"),
    [
        (TRIANGLE_IN_SEVEN, (4, 5)),
        (SQUARE_PUZZLE, (4, 6)),
        (TRIANGLE_IN_SIX, (2, 3, 4)),
        (SQUARE_IN_TWO, ()),
        # a corner on a straight line isn't a vertex
        (STRAIGHT_CORNER, (0, 1, 2)),
    ],
)
def test_quadrilateral_sections(cut: CutFigure, expected: tuple[int, ...]) -> None:
    """The positions of the sections with 4 vertices, in order."""
    assert quadrilateral_sections(cut) == expected


@pytest.mark.parametrize(
    ("cut", "index", "expected"),
    [
        (SQUARE_IN_TWO, 0, FigureName.TRIANGLE),
        (SQUARE_IN_TWO, 1, FigureName.PENTAGON),
        (STRAIGHT_CORNER, 0, FigureName.RECTANGLE),
        (STRAIGHT_CORNER, 1, FigureName.SQUARE),
        (SQUARE_PUZZLE, 6, FigureName.PARALLELOGRAM),
        (TRIANGLE_IN_SIX, 2, FigureName.QUADRILATERAL),
        # measured on the outline's lattice
        (RHOMBUSES_IN_TWO, 0, FigureName.RHOMBUS),
    ],
)
def test_section_name(cut: CutFigure, index: int, expected: FigureName) -> None:
    """A section's most particular name, its corners on straight lines left out."""
    assert section_name(cut, index) == expected


@pytest.mark.parametrize(
    ("piece", "side", "expected"),
    [
        (
            ((0, 0), (6, 0), (6, 6), (0, 6)),
            0,
            [
                Fraction(0),
                Fraction(1, 6),
                Fraction(1, 3),
                Fraction(1, 2),
                Fraction(2, 3),
                Fraction(5, 6),
            ],
        ),
        # corner to corner of 4 squares, and back across 4
        (
            ((0, 0), (4, 4), (0, 4)),
            0,
            [Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4)],
        ),
        (
            ((0, 0), (4, 4), (0, 4)),
            1,
            [Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4)],
        ),
        # no dot between its corners
        (((0, 0), (2, 1), (0, 2)), 0, [Fraction(0)]),
    ],
)
def test_grid_shares(piece: tuple[Corner, ...], side: int, expected: list[Fraction]) -> None:
    """How far along a side each dot on it is, from its first corner, before its last."""
    assert _grid_shares(piece, side) == expected


@pytest.mark.parametrize(
    ("ends", "grid", "expected"),
    [
        (
            # halfway along the bottom, a third of the way up the right side, halfway along the
            # top and halfway up the left side: on a grid, only the cut down the middle and the
            # two corner to corner of its squares
            [(0, Fraction(1, 2)), (1, Fraction(1, 3)), (2, Fraction(1, 2)), (3, Fraction(1, 2))],
            True,
            [
                (((3, 0), (6, 0), (6, 6), (3, 6)), ((3, 6), (0, 6), (0, 0), (3, 0))),
                (((3, 0), (6, 0), (6, 6), (0, 6), (0, 3)), ((0, 3), (0, 0), (3, 0))),
                (((3, 6), (0, 6), (0, 3)), ((0, 3), (0, 0), (6, 0), (6, 6), (3, 6))),
            ],
        ),
        ([(0, Fraction(1, 2)), (1, Fraction(1, 3))], True, []),
        (
            [(0, Fraction(1, 2)), (1, Fraction(1, 3))],
            False,
            [(((3, 0), (6, 0), (6, 2)), ((6, 2), (6, 6), (0, 6), (0, 0), (3, 0)))],
        ),
    ],
)
def test_cuts(
    ends: list[tuple[int, Fraction]],
    grid: bool,
    expected: list[tuple[tuple[Corner, ...], tuple[Corner, ...]]],
) -> None:
    """The two sections each allowed cut across a 6 by 6 square makes, between two of its ends;
    with ``grid``, only cuts across, down or corner to corner of the lattice's squares."""
    assert _cuts(((0, 0), (6, 0), (6, 6), (0, 6)), ends, Lattice.SQUARE, 0.0, grid) == expected


@pytest.mark.parametrize(
    ("pieces", "left", "wanted", "names", "only_triangles", "expected"),
    [
        # nothing wanted
        ((SQUARE_PIECE, PENTAGON_PIECE), 0, (), (), False, (0, 0, 0, 0, 0)),
        # 1 quadrilateral of 2 or 3 wanted: 1 short, unless a cut is left
        ((SQUARE_PIECE, TRIANGLE_PIECE, TRIANGLE_PIECE), 0, (2, 3), (), False, (1, 1, 0, 0, 0)),
        ((SQUARE_PIECE, TRIANGLE_PIECE, TRIANGLE_PIECE), 1, (2, 3), (), False, (0, 0, 0, 0, 0)),
        # 4 of 2 or 3: 1 too many
        (
            (SQUARE_PIECE, SQUARE_PIECE, SQUARE_PIECE, SQUARE_PIECE, TRIANGLE_PIECE),
            0,
            (2, 3),
            (),
            False,
            (1, 1, 0, 0, 0),
        ),
        # the count, but the parallelogram missing: a cut to make it
        (
            (SQUARE_PIECE, RECTANGLE_PIECE, TRIANGLE_PIECE),
            0,
            (2,),
            (FigureName.SQUARE, FigureName.PARALLELOGRAM),
            False,
            (0, 1, 0, 1, 0),
        ),
        (
            (SQUARE_PIECE, RECTANGLE_PIECE, TRIANGLE_PIECE),
            1,
            (2,),
            (FigureName.SQUARE, FigureName.PARALLELOGRAM),
            False,
            (0, 0, 0, 1, 0),
        ),
        # both names, but a quadrilateral too many
        (
            (SQUARE_PIECE, RECTANGLE_PIECE, PARALLELOGRAM_PIECE),
            0,
            (2,),
            (FigureName.SQUARE, FigureName.PARALLELOGRAM),
            False,
            (1, 1, 0, 0, 0),
        ),
        # names with no count
        ((RECTANGLE_PIECE, TRIANGLE_PIECE), 0, (), (FigureName.SQUARE,), False, (0, 1, 0, 1, 0)),
        # one of two trapezoids missing, with 2 cuts left
        (
            (TRAPEZOID_PIECE, SQUARE_PIECE),
            2,
            (2, 3),
            (FigureName.TRAPEZOID, FigureName.TRAPEZOID),
            False,
            (0, 0, 0, 1, 0),
        ),
        # two pentagons where only triangles are wanted besides, one cut left
        (
            (SQUARE_PIECE, PARALLELOGRAM_PIECE, PENTAGON_PIECE, PENTAGON_PIECE, TRIANGLE_PIECE),
            1,
            (2,),
            (),
            True,
            (0, 0, 1, 0, 2),
        ),
        (
            (SQUARE_PIECE, PARALLELOGRAM_PIECE, PENTAGON_PIECE, PENTAGON_PIECE, TRIANGLE_PIECE),
            1,
            (2,),
            (),
            False,
            (0, 0, 0, 0, 0),
        ),
    ],
)
def test_out_of_reach(
    pieces: tuple[tuple[Corner, ...], ...],
    left: int,
    wanted: tuple[int, ...],
    names: tuple[FigureName, ...],
    only_triangles: bool,
    expected: tuple[int, int, int, int, int],
) -> None:
    """How far pieces are from the count, from the count with the names, and from only
    triangles besides, beyond the cuts left; then the names missing and the pieces of more
    sides when only triangles are wanted."""
    assert _out_of_reach(pieces, left, wanted, names, only_triangles, Lattice.SQUARE) == expected


@pytest.mark.parametrize(
    ("pieces", "names", "lattice", "expected"),
    [
        ((SQUARE_PIECE, SQUARE_PIECE, RECTANGLE_PIECE), (), Lattice.SQUARE, set()),
        # as many of a name as are wanted, the first found
        ((SQUARE_PIECE, SQUARE_PIECE, RECTANGLE_PIECE), (FigureName.SQUARE,), Lattice.SQUARE, {0}),
        (
            (SQUARE_PIECE, SQUARE_PIECE, RECTANGLE_PIECE),
            (FigureName.SQUARE, FigureName.SQUARE),
            Lattice.SQUARE,
            {0, 1},
        ),
        ((TRIANGLE_PIECE, PARALLELOGRAM_PIECE), (FigureName.PARALLELOGRAM,), Lattice.SQUARE, {1}),
        # a quadrilateral with a dent is called "quadrilateral"
        ((DART_PIECE,), (FigureName.QUADRILATERAL,), Lattice.SQUARE, {0}),
        # named on the pieces' lattice
        ((SQUARE_PIECE,), (FigureName.SQUARE,), Lattice.TRIANGLE, set()),
        ((SQUARE_PIECE,), (FigureName.RHOMBUS,), Lattice.TRIANGLE, {0}),
    ],
)
def test_kept(
    pieces: tuple[tuple[Corner, ...], ...],
    names: tuple[FigureName, ...],
    lattice: Lattice,
    expected: set[int],
) -> None:
    """The positions of the pieces that are quadrilaterals called one of ``names``."""
    assert _kept(pieces, names, lattice) == expected


def _counts(offered: Sequence[Any]) -> set[int]:
    """Return how many of the two sections each offered cut makes are quadrilaterals."""
    return {sum(len(section) == 4 for section in cut) for cut in offered}


@pytest.mark.parametrize(
    ("outline", "sections", "quadrilaterals", "expected"),
    [
        (SQUARE, 2, (), [{0, 1, 2}]),
        (SQUARE, 2, (0,), [{0}]),
        (SQUARE, 2, (1,), [{1}]),
        (SQUARE, 2, (2,), [{2}]),
        # 3 of 3: the first cut makes 2, so the second can make 2 more of one
        (SQUARE, 3, (3,), [{2}, {2}]),
        # a triangle cut once has at most 1: the nearest
        (CUT_OUTLINES[2], 2, (2,), [{1}]),
    ],
)
def test_cut_at_random_steers_the_count(
    monkeypatch: pytest.MonkeyPatch,
    outline: LatticePolygon,
    sections: int,
    quadrilaterals: tuple[int, ...],
    expected: list[set[int]],
) -> None:
    """
    Each cut is chosen among those after which the cuts left can still make one of the wanted
    counts of quadrilaterals, or failing that, those that leave it nearest.

    - ``random.choice`` takes the last cut offered, and records the cuts offered.
    - ``random.sample`` takes the sections in order.
    """
    offered = choice_indexes(monkeypatch, [-1] * (sections - 1))
    sample_first(monkeypatch)
    cut_at_random(outline, sections, quadrilaterals)
    assert [_counts(each) for each in offered] == expected


@pytest.mark.parametrize(
    ("outline", "quadrilaterals", "names", "only_triangles", "expected"),
    [
        (
            EIGHT_BY_SIX,
            (2,),
            (),
            False,
            {
                (FigureName.RECTANGLE, FigureName.RECTANGLE),
                (FigureName.RECTANGLE, FigureName.SQUARE),
            },
        ),
        # cut 2 or 6 across, the 8 by 6 rectangle leaves a 6 by 6 square
        (
            EIGHT_BY_SIX,
            (2,),
            (FigureName.SQUARE,),
            False,
            {(FigureName.RECTANGLE, FigureName.SQUARE)},
        ),
        (
            EIGHT_BY_SIX,
            (),
            (FigureName.SQUARE,),
            False,
            {(FigureName.RECTANGLE, FigureName.SQUARE)},
        ),
        (
            SIX_SQUARE,
            (0,),
            (),
            False,
            {
                (FigureName.PENTAGON, FigureName.TRIANGLE),
                (FigureName.TRIANGLE, FigureName.TRIANGLE),
            },
        ),
        (SIX_SQUARE, (0,), (), True, {(FigureName.TRIANGLE, FigureName.TRIANGLE)}),
    ],
)
def test_cut_at_random_steers_the_names(
    monkeypatch: pytest.MonkeyPatch,
    outline: LatticePolygon,
    quadrilaterals: tuple[int, ...],
    names: tuple[FigureName, ...],
    only_triangles: bool,
    expected: set[tuple[FigureName, ...]],
) -> None:
    """
    A puzzle cut in two on its grid is cut by one of the cuts that make quadrilaterals with
    ``names``, and with ``only_triangles``, no section of more sides than a quadrilateral,
    after the count: the names of the two sections of each cut offered.

    - ``random.choice`` takes the last cut offered, and records the cuts offered.
    - ``random.sample`` takes the sections in order.
    """
    offered = choice_indexes(monkeypatch, [-1])
    sample_first(monkeypatch)
    cut_at_random(outline, 2, quadrilaterals, grid=True, names=names, only_triangles=only_triangles)
    assert {
        tuple(sorted(figure_name(LatticePolygon(section)) or FigureName.POLYGON for section in cut))
        for cut in offered[0]
    } == expected


def test_cut_at_random_cuts_a_piece_with_a_name_aimed_at_last(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Aimed at a square, the 8 by 6 rectangle is cut into a 6 by 6 square and a rectangle, and
    the second cut is across the rectangle, though the square is roomier, so the square stays.

    - ``random.choice`` takes the last cut offered.
    - ``random.sample`` takes the sections in order.
    """
    choose_last(monkeypatch)
    sample_first(monkeypatch)
    cut = cut_at_random(EIGHT_BY_SIX, 3, grid=True, names=(FigureName.SQUARE,))
    assert max(area(section) for section in cut.sections) == 36


def test_random_puzzle(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    A puzzle is one of the puzzle outlines cut on its grid, with the count, names and triangles
    aimed at passed on.

    - ``random.choice`` takes the last outline.
    - ``cut_at_random`` records its arguments and returns the square puzzle.
    """
    calls = []

    def recorded(*args: object, **kwargs: object) -> CutFigure:
        calls.append((args, kwargs))
        return SQUARE_PUZZLE

    choose_last(monkeypatch)
    monkeypatch.setattr(cuts, "cut_at_random", recorded)
    random_puzzle(5, (2,), (FigureName.SQUARE,), only_triangles=True)
    assert calls == [
        (
            (PUZZLE_OUTLINES[-1], 5, (2,)),
            {"grid": True, "names": (FigureName.SQUARE,), "only_triangles": True},
        )
    ]


@pytest.mark.parametrize("outline", PUZZLE_OUTLINES)
def test_puzzles_cut_on_the_grid(monkeypatch: pytest.MonkeyPatch, outline: LatticePolygon) -> None:
    """
    Every puzzle outline can be cut into 7 pieces, each a clear polygon whose corners are dots
    and whose sides run across, down or corner to corner of the grid's squares.

    - ``random.choice`` takes the last cut offered.
    - ``random.sample`` takes the sections in order.
    """
    choose_last(monkeypatch)
    sample_first(monkeypatch)
    cut = cut_at_random(outline, 7, grid=True)
    broken = [
        section
        for section in cut.sections
        if not is_clear(section, Lattice.SQUARE)
        or any(Fraction(x).denominator != 1 or Fraction(y).denominator != 1 for x, y in section)
        or any(
            x != end_x and y != end_y and abs(end_x - x) != abs(end_y - y)
            for (x, y), (end_x, end_y) in zip(section, (*section[1:], section[0]), strict=True)
        )
    ]
    assert (len(cut.sections), broken) == (7, [])
