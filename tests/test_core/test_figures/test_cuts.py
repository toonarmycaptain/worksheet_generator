"""Tests for figures cut into numbered sections: the two drawn by hand, and random cuts."""

import random
from fractions import Fraction

import pytest

from core.figures.attributes import FigureName, figure_name, is_clear
from core.figures.cuts import (
    CUT_OUTLINES,
    SQUARE_PUZZLE,
    TRIANGLE_IN_SEVEN,
    cut_at_random,
    random_cut,
    renumbered,
)
from core.figures.flat import CutFigure, LatticePolygon
from tests.helpers import LAST, choice_returns, choose_last, sample_first, sample_returns

SQUARE = CUT_OUTLINES[0]  # 12 across and down
# the square, cut by the last allowed cut: from 2/3 of the way along its bottom, from the right,
# to 3/4 of the way up its left side
SQUARE_IN_TWO = CutFigure(
    SQUARE,
    (((4, 12), (0, 12), (0, 3)), ((0, 3), (0, 0), (12, 0), (12, 12), (4, 12))),
)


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
