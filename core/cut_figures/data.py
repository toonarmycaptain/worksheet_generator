"""
Data for cut figure questions: which of a figure's sections have a number of sides, how many do,
or what a puzzle's quadrilateral pieces are called, and the choices such a question gives.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from core.figures.attributes import FigureName
from core.figures.cuts import QUADRILATERAL, section_name
from core.figures.flat import CutFigure, ShownFigure
from core.question import QuestionData


class CutForm(StrEnum):
    """How a cut figure question is asked. Values are stable identifiers for the API and
    storage."""

    WHICH = "which"  # which sections have the sides asked about, their number given
    HOW_MANY = "how_many"  # how many sections have them
    NAMES = "names"  # a puzzle's pieces: the names of the quadrilaterals, their number given


@dataclass(frozen=True)
class CutQuestionData(QuestionData[tuple[int, ...]]):
    """
    Shows ``figure``, a cut figure with numbered sections, and asks in ``form`` which sections
    have ``sides`` sides, how many do, or what the quadrilaterals are called: ``answer`` holds
    their positions, in order. A names question's figure is a puzzle, its sections called
    pieces, and its ``sides`` 4.
    """

    figure: ShownFigure
    form: CutForm
    answer: tuple[int, ...]
    wording: int = 0
    sides: int = QUADRILATERAL


@dataclass(frozen=True)
class Sections:
    """A choice of a cut figure's sections, by their positions, in order."""

    positions: tuple[int, ...]


@dataclass(frozen=True)
class PieceNames:
    """A choice of names for a puzzle's quadrilateral pieces, in ``NAME_ORDER``, the same name
    more than once when pieces share it."""

    names: tuple[FigureName, ...]


# A quadrilateral's best names, the five, then "quadrilateral" when none of them fits
PIECE_NAMES = (
    FigureName.SQUARE,
    FigureName.RECTANGLE,
    FigureName.RHOMBUS,
    FigureName.PARALLELOGRAM,
    FigureName.TRAPEZOID,
    FigureName.QUADRILATERAL,
)
# Names in the order a choice of piece names lists them: the best names, then other polygons'
NAME_ORDER = (
    *PIECE_NAMES,
    FigureName.TRIANGLE,
    FigureName.PENTAGON,
    FigureName.HEXAGON,
    FigureName.HEPTAGON,
    FigureName.OCTAGON,
)


def ordered(names: Sequence[FigureName]) -> PieceNames:
    """Return ``names`` as a choice of piece names lists them, in ``NAME_ORDER``."""
    return PieceNames(tuple(sorted(names, key=NAME_ORDER.index)))


def cut_of(data: CutQuestionData) -> CutFigure:
    """Return a cut figure question's figure."""
    cut = data.figure.figure
    assert isinstance(cut, CutFigure)  # a cut figure question shows one
    return cut


def piece_names(data: CutQuestionData) -> PieceNames:
    """Return the names of a cut figure question's quadrilateral sections."""
    cut = cut_of(data)
    return ordered([section_name(cut, index) for index in data.answer])
