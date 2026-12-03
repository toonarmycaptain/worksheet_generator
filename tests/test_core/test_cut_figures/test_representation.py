"""
Tests for what a cut figure question shows: its question, its answer key entry, and its
sections and piece names as choices give them.
"""

import pytest

from core.cut_figures.data import CutForm, CutQuestionData, PieceNames
from core.cut_figures.representation import (
    cut_question_text,
    cut_solution,
    piece_names_text,
    sections_text,
)
from core.figures.attributes import FigureName
from core.figures.flat import CutFigure, ShownFigure
from tests.data import RECTANGLE_SQUARE_CUT, SIX_SQUARE

RECTANGLE_SQUARE = ShownFigure(RECTANGLE_SQUARE_CUT)
# a triangle cut off one corner, leaving a pentagon
PENTAGON = ShownFigure(
    CutFigure(SIX_SQUARE, (((0, 0), (2, 0), (0, 2)), ((2, 0), (6, 0), (6, 6), (0, 6), (0, 2))))
)
# triangles cut off two opposite corners, leaving a hexagon
HEXAGON = ShownFigure(
    CutFigure(
        SIX_SQUARE,
        (
            ((0, 0), (2, 0), (0, 2)),
            ((6, 4), (6, 6), (4, 6)),
            ((2, 0), (6, 0), (6, 4), (4, 6), (0, 6), (0, 2)),
        ),
    )
)
# triangles cut off all four corners, leaving an octagon
OCTAGON = ShownFigure(
    CutFigure(
        SIX_SQUARE,
        (
            ((0, 0), (2, 0), (0, 2)),
            ((4, 0), (6, 0), (6, 2)),
            ((6, 4), (6, 6), (4, 6)),
            ((2, 6), (0, 6), (0, 4)),
            ((2, 0), (4, 0), (6, 2), (6, 4), (4, 6), (2, 6), (0, 4), (0, 2)),
        ),
    )
)


@pytest.mark.parametrize(
    ("figure", "form", "answer", "sides", "wording", "choices", "expected"),
    [
        (
            RECTANGLE_SQUARE,
            CutForm.WHICH,
            (0, 1),
            4,
            0,
            True,
            "A figure is divided into 4 sections, as shown. Which 2 sections are quadrilaterals?",
        ),
        (
            RECTANGLE_SQUARE,
            CutForm.WHICH,
            (0, 1),
            4,
            1,
            False,
            "Which 2 sections of this figure are quadrilaterals? Write their numbers.",
        ),
        (
            RECTANGLE_SQUARE,
            CutForm.WHICH,
            (2, 3),
            3,
            0,
            False,
            "A figure is divided into 4 sections, as shown. "
            "Write the numbers of the 2 sections that are triangles.",
        ),
        (
            OCTAGON,
            CutForm.WHICH,
            (0, 1, 2, 3),
            3,
            1,
            True,
            "Which 4 sections of this figure are triangles?",
        ),
        # one section asked about is asked for alone
        (
            HEXAGON,
            CutForm.WHICH,
            (2,),
            6,
            1,
            True,
            "Which section of this figure is a hexagon?",
        ),
        (
            PENTAGON,
            CutForm.WHICH,
            (1,),
            5,
            0,
            True,
            "A figure is divided into 2 sections, as shown. Which section is a pentagon?",
        ),
        (
            PENTAGON,
            CutForm.WHICH,
            (1,),
            5,
            1,
            False,
            "Which section of this figure is a pentagon? Write its number.",
        ),
        (
            OCTAGON,
            CutForm.WHICH,
            (4,),
            8,
            0,
            False,
            "A figure is divided into 5 sections, as shown. "
            "Write the number of the section that is an octagon.",
        ),
        # a how many question is worded the same with choices or without
        (
            OCTAGON,
            CutForm.HOW_MANY,
            (0, 1, 2, 3),
            3,
            0,
            True,
            "A figure is divided into 5 sections, as shown. How many of the sections are "
            "triangles?",
        ),
        (
            OCTAGON,
            CutForm.HOW_MANY,
            (0, 1, 2, 3),
            3,
            0,
            False,
            "A figure is divided into 5 sections, as shown. How many of the sections are "
            "triangles?",
        ),
        (
            HEXAGON,
            CutForm.HOW_MANY,
            (),
            5,
            1,
            False,
            "How many sections of this figure are pentagons?",
        ),
        (
            RECTANGLE_SQUARE,
            CutForm.NAMES,
            (0, 1),
            4,
            0,
            True,
            "A puzzle has 4 pieces, as shown. Which answer choice best describes the 2 "
            "quadrilaterals that are pieces of the puzzle?",
        ),
        (
            RECTANGLE_SQUARE,
            CutForm.NAMES,
            (0, 1),
            4,
            1,
            True,
            "The 4 pieces of a puzzle are shown. Which names best describe the 2 pieces that "
            "are quadrilaterals?",
        ),
        (
            RECTANGLE_SQUARE,
            CutForm.NAMES,
            (0, 1),
            4,
            0,
            False,
            "A puzzle has 4 pieces, as shown. Write the name that best describes each of the 2 "
            "quadrilaterals that are pieces of the puzzle.",
        ),
        (
            RECTANGLE_SQUARE,
            CutForm.NAMES,
            (0, 1),
            4,
            1,
            False,
            "The 4 pieces of a puzzle are shown. Write the best name for each of the 2 pieces "
            "that are quadrilaterals.",
        ),
        # the wordings repeat past the last
        (
            RECTANGLE_SQUARE,
            CutForm.NAMES,
            (0, 1),
            4,
            2,
            False,
            "A puzzle has 4 pieces, as shown. Write the name that best describes each of the 2 "
            "quadrilaterals that are pieces of the puzzle.",
        ),
    ],
)
def test_cut_question_text(
    figure: ShownFigure,
    form: CutForm,
    answer: tuple[int, ...],
    sides: int,
    wording: int,
    choices: bool,
    expected: str,
) -> None:
    """A cut figure question gives its sections' number and asks, by the sides' polygon name,
    which sections, which one, or how many, or for a puzzle's quadrilaterals' names."""
    data = CutQuestionData(figure, form, answer, wording, sides)
    assert cut_question_text(data, choices) == expected


@pytest.mark.parametrize(
    ("figure", "form", "answer", "sides", "expected"),
    [
        (HEXAGON, CutForm.HOW_MANY, (), 5, "0 (no section has 5 sides)"),
        (OCTAGON, CutForm.HOW_MANY, (4,), 8, "1 (section 5)"),
        (OCTAGON, CutForm.HOW_MANY, (0, 1, 2, 3), 3, "4 (sections 1, 2, 3, and 4)"),
        (HEXAGON, CutForm.WHICH, (2,), 6, "Section 3 (it has 6 sides)"),
        (RECTANGLE_SQUARE, CutForm.WHICH, (0, 1), 4, "Sections 1 and 2 (each has 4 sides)"),
        (RECTANGLE_SQUARE, CutForm.WHICH, (2, 3), 3, "Sections 3 and 4 (each has 3 sides)"),
        # the pieces' names in the order choices give them, the square first
        (RECTANGLE_SQUARE, CutForm.NAMES, (0, 1), 4, "square and rectangle (pieces 1 and 2)"),
    ],
)
def test_cut_solution(
    figure: ShownFigure, form: CutForm, answer: tuple[int, ...], sides: int, expected: str
) -> None:
    """A cut figure question's key gives the sections with their sides, how many with which, or
    the pieces' names with which pieces."""
    data = CutQuestionData(figure, form, answer, sides=sides)
    assert cut_solution(data) == expected


@pytest.mark.parametrize(
    ("positions", "expected"),
    [
        ((3,), "Section 4"),
        ((4, 5), "Sections 5 and 6"),
        ((0, 3, 5), "Sections 1, 4, and 6"),
    ],
)
def test_sections_text(positions: tuple[int, ...], expected: str) -> None:
    """Sections are listed by number: one, two joined by "and", or more with commas."""
    assert sections_text(positions) == expected


@pytest.mark.parametrize(
    ("names", "expected"),
    [
        ((FigureName.TRAPEZOID,), "Trapezoid"),
        ((FigureName.SQUARE, FigureName.PARALLELOGRAM), "Square and parallelogram"),
        (
            (FigureName.SQUARE, FigureName.TRAPEZOID, FigureName.TRAPEZOID),
            "Square and 2 trapezoids",
        ),
        ((FigureName.RHOMBUS, FigureName.RHOMBUS), "2 rhombuses"),
        (
            (FigureName.SQUARE, FigureName.RECTANGLE, FigureName.PARALLELOGRAM),
            "Square, rectangle, and parallelogram",
        ),
        ((FigureName.QUADRILATERAL, FigureName.TRIANGLE), "Quadrilateral and triangle"),
    ],
)
def test_piece_names_text(names: tuple[FigureName, ...], expected: str) -> None:
    """Piece names are listed as a choice gives them, a shared name counted and made plural."""
    assert piece_names_text(PieceNames(names)) == expected
