"""Tests for the quadrilaterals question data: which statements are true, and the order a choice
lists a puzzle's piece names in."""

import pytest

from core.cut_figures.data import CutForm, CutQuestionData, PieceNames, ordered, piece_names
from core.figures.attributes import FigureName
from core.figures.cuts import SQUARE_PUZZLE, TRIANGLE_IN_SIX
from core.figures.flat import CutFigure, ShownFigure
from core.quadrilaterals.data import (
    Statement,
    StatementKind,
)


@pytest.mark.parametrize(
    ("kind", "name", "expected"),
    [
        (StatementKind.IS_QUADRILATERAL, FigureName.TRAPEZOID, True),
        (StatementKind.EVERY_QUADRILATERAL, FigureName.SQUARE, False),
        (StatementKind.NOT_EVERY_QUADRILATERAL, FigureName.RECTANGLE, True),
        (StatementKind.FOUR_VERTICES, FigureName.PARALLELOGRAM, True),
        (StatementKind.FIVE_SIDES, FigureName.RHOMBUS, False),
        # every square and every rhombus has all sides congruent; not every other one
        (StatementKind.CONGRUENT, FigureName.SQUARE, True),
        (StatementKind.CONGRUENT, FigureName.RHOMBUS, True),
        (StatementKind.CONGRUENT, FigureName.RECTANGLE, False),
        (StatementKind.CONGRUENT, FigureName.TRAPEZOID, False),
        (StatementKind.NOT_QUADRILATERAL, FigureName.SQUARE, False),
    ],
)
def test_statement_true(kind: StatementKind, name: FigureName, expected: bool) -> None:
    """Whether a statement about one of the five names is true."""
    assert Statement(kind, name).true is expected


@pytest.mark.parametrize(
    ("names", "expected"),
    [
        (
            (FigureName.TRIANGLE, FigureName.TRAPEZOID, FigureName.SQUARE),
            (FigureName.SQUARE, FigureName.TRAPEZOID, FigureName.TRIANGLE),
        ),
        # the best names first, "quadrilateral" last of them, then other polygons
        (
            (FigureName.OCTAGON, FigureName.QUADRILATERAL, FigureName.PENTAGON, FigureName.RHOMBUS),
            (FigureName.RHOMBUS, FigureName.QUADRILATERAL, FigureName.PENTAGON, FigureName.OCTAGON),
        ),
        (
            (FigureName.PARALLELOGRAM, FigureName.RECTANGLE, FigureName.PARALLELOGRAM),
            (FigureName.RECTANGLE, FigureName.PARALLELOGRAM, FigureName.PARALLELOGRAM),
        ),
    ],
)
def test_ordered(names: tuple[FigureName, ...], expected: tuple[FigureName, ...]) -> None:
    """A choice of piece names lists them in the word list's order, then other polygons'."""
    assert ordered(names) == PieceNames(expected)


@pytest.mark.parametrize(
    ("cut", "answer", "expected"),
    [
        (SQUARE_PUZZLE, (4, 6), (FigureName.SQUARE, FigureName.PARALLELOGRAM)),
        (
            TRIANGLE_IN_SIX,
            (2, 3, 4),
            (FigureName.SQUARE, FigureName.TRAPEZOID, FigureName.QUADRILATERAL),
        ),
    ],
)
def test_piece_names(
    cut: CutFigure, answer: tuple[int, ...], expected: tuple[FigureName, ...]
) -> None:
    """The names of a cut figure question's quadrilateral sections, in order."""
    data = CutQuestionData(ShownFigure(cut), CutForm.NAMES, answer)
    assert piece_names(data) == PieceNames(expected)
