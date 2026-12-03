"""
Data for quadrilaterals questions: which figures are quadrilaterals, the best name for one
shape or for every figure in a group, which figures appear to be none of the five names, which
set has only figures that appear to be one of them, the quadrilaterals among a cut figure's
sections, which groups a figure could be put into by their rules, drawing a quadrilateral none
of the five names fits, and riddles, reasons and statements about quadrilaterals' attributes.
"""

from dataclasses import dataclass
from enum import StrEnum

from core.cut_figures.data import CutQuestionData, PieceNames, Sections
from core.figure_groups.data import GroupClaim, GroupsQuestionData
from core.figures.attributes import FigureName
from core.figures.flat import DotGrid, LatticePolygon, ShownFigure
from core.question import FreeResponse, MultipleChoice, Question, QuestionData

# The names a quadrilateral has besides "quadrilateral", in the order a question lists them
FIVE_NAMES = (
    FigureName.RHOMBUS,
    FigureName.PARALLELOGRAM,
    FigureName.TRAPEZOID,
    FigureName.RECTANGLE,
    FigureName.SQUARE,
)
# A quadrilateral's best names: the five, and "quadrilateral" when none of them fits, in the
# order a word list shows them
BEST_NAMES = (
    FigureName.SQUARE,
    FigureName.RECTANGLE,
    FigureName.RHOMBUS,
    FigureName.PARALLELOGRAM,
    FigureName.TRAPEZOID,
    FigureName.QUADRILATERAL,
)
# A question's ``wording`` is drawn below this, a multiple of every count of wordings a
# question has, 2 or 3, so each wording comes up as often as the others
WORDINGS = 6


class QuestionType(StrEnum):
    """A kind of quadrilaterals question. Values are stable identifiers for the API and
    storage."""

    FIND = "find"  # which figures in a row are quadrilaterals, or how many
    BEST_NAME = "best_name"  # the best name for one shape
    GROUP_NAME = "group_name"  # the word that best describes every figure in a group
    NOT_NAMED = "not_named"  # which figures appear to be none of the five names
    ALL_NAMED = "all_named"  # which set has only figures that appear to be one of the five
    CUT = "cut"  # the quadrilaterals among a cut figure's sections, how many, or their names
    GROUPS = "groups"  # which groups a figure could be put into, by their rules
    DRAW = "draw"  # draw a quadrilateral none of the five names fits, or choose one
    CLUES = "clues"  # riddles, why a shape is a quadrilateral, and statements to judge


class FindForm(StrEnum):
    """How a find question is asked. Values are stable identifiers for the API and storage."""

    TWO = "two"  # five figures, two of them quadrilaterals: choose the two
    EVERY = "every"  # five figures, one to four of them quadrilaterals: choose every one
    HOW_MANY = "how_many"  # eight figures: how many are quadrilaterals


@dataclass(frozen=True)
class FindQuestionData(QuestionData[tuple[int, ...]]):
    """
    Shows ``figures`` and asks, in ``form``, which are quadrilaterals, or how many: ``answer``
    holds their positions, in order. ``wording`` picks one of the form's wordings.
    """

    figures: tuple[ShownFigure, ...]
    form: FindForm
    answer: tuple[int, ...]
    wording: int = 0


@dataclass(frozen=True)
class BestNameQuestionData(QuestionData[FigureName]):
    """Shows ``figure``, a quadrilateral, and asks for the name that best describes it,
    ``answer``: the most particular, "quadrilateral" only when none of the five fits."""

    figure: ShownFigure
    answer: FigureName
    wording: int = 0


@dataclass(frozen=True)
class GroupNameQuestionData(QuestionData[FigureName]):
    """
    Shows ``figures``, a group of quadrilaterals, and asks for the word that best describes them
    all, ``answer``: their best name when they share it, otherwise "quadrilateral", and then no
    two share a best name, nor are all of them parallelograms, so no narrower name fits them all.
    """

    figures: tuple[ShownFigure, ...]
    answer: FigureName
    wording: int = 0


@dataclass(frozen=True)
class NotNamedQuestionData(QuestionData[tuple[int, ...]]):
    """
    Shows ``figures``, quadrilaterals, lettered, and asks which appear to be none of the five
    names: ``answer`` holds their positions, in order. A trapezoid is always among the rest, the
    figure a student most often misses.
    """

    figures: tuple[ShownFigure, ...]
    answer: tuple[int, ...]
    wording: int = 0


@dataclass(frozen=True)
class AllNamedQuestionData(QuestionData[int]):
    """
    Shows ``sets`` of quadrilaterals, lettered, and asks in which every figure appears to be one
    of the five names: ``answer`` is its position. Each other set has one quadrilateral that is
    none of them.
    """

    sets: tuple[tuple[ShownFigure, ...], ...]
    answer: int
    wording: int = 0


@dataclass(frozen=True)
class DrawQuestionData(QuestionData[LatticePolygon]):
    """Asks for a quadrilateral none of the five names fits, drawn on ``grid``: ``answer`` is the
    answer key's example, through its dots, since any such quadrilateral is right."""

    grid: DotGrid
    answer: LatticePolygon
    wording: int = 0


@dataclass(frozen=True)
class DrawnChoiceQuestionData(QuestionData[int]):
    """Says ``person`` drew a quadrilateral none of the five names fits and asks which of
    ``figures`` it could be, ``answer``, its position: the others are each one of the five."""

    person: str
    figures: tuple[ShownFigure, ...]
    answer: int
    wording: int = 0


class ClueForm(StrEnum):
    """How a clues question is asked. Values are stable identifiers for the API and storage."""

    RIDDLE = "riddle"  # which shape a riddle could be about
    WHY = "why"  # why one of the five is a quadrilateral
    STATEMENTS = "statements"  # which statements are true


class CountClue(StrEnum):
    """How a riddle tells its shape has 4 sides. Values are stable identifiers for the API and
    storage."""

    SIDES = "sides"
    VERTICES = "vertices"
    BOTH = "both"
    POLYGON = "polygon"  # a polygon with 4 vertices


@dataclass(frozen=True)
class RiddleQuestionData(QuestionData[FigureName]):
    """
    A riddle about a shape with 4 sides, told by ``count``, its sides all congruent or not by
    ``congruent``, or not told when ``None``, asking which of ``names`` it could be: ``answer``,
    the only one that fits. Written, the student circles it.
    """

    count: CountClue
    congruent: bool | None
    names: tuple[FigureName, ...]
    answer: FigureName
    wording: int = 0


class Reason(StrEnum):
    """A reason given for a shape being a quadrilateral. Values are stable identifiers for the
    API and storage."""

    FOUR_SIDES = "four_sides"  # 4 sides and 4 vertices: the reason
    FOUR_SIDED_POLYGON = "four_sided_polygon"  # a polygon with exactly 4 sides: the reason too
    POLYGON = "polygon"  # true, but not why
    CONGRUENT = "congruent"  # all its sides congruent: true of some, but not why
    THREE_SIDES = "three_sides"
    FIVE_SIDED_POLYGON = "five_sided_polygon"
    FIVE_VERTICES = "five_vertices"


@dataclass(frozen=True)
class WhyQuestionData(QuestionData[Reason]):
    """Asks why ``name``, one of the five, is a quadrilateral: ``answer``, its 4 sides and 4
    vertices, or its being a polygon with exactly 4 sides."""

    name: FigureName
    answer: Reason = Reason.FOUR_SIDES
    wording: int = 0


class StatementKind(StrEnum):
    """A statement about one of the five names. Values are stable identifiers for the API and
    storage."""

    IS_QUADRILATERAL = "is_quadrilateral"  # every one is a quadrilateral: true
    EVERY_QUADRILATERAL = "every_quadrilateral"  # every quadrilateral is one: false
    NOT_EVERY_QUADRILATERAL = "not_every_quadrilateral"  # true
    FOUR_VERTICES = "four_vertices"  # every one has 4 vertices: true
    FIVE_SIDES = "five_sides"  # one can have 5 sides: false
    CONGRUENT = "congruent"  # every one has all sides congruent: true of a square or a rhombus
    NOT_QUADRILATERAL = "not_quadrilateral"  # one is not a quadrilateral: false


@dataclass(frozen=True)
class Statement:
    """A statement of ``kind`` about ``name``, one of the five."""

    kind: StatementKind
    name: FigureName

    @property
    def true(self) -> bool:
        """Whether the statement is true."""
        match self.kind:
            case StatementKind.CONGRUENT:
                return self.name in (FigureName.SQUARE, FigureName.RHOMBUS)
            case (
                StatementKind.IS_QUADRILATERAL
                | StatementKind.NOT_EVERY_QUADRILATERAL
                | StatementKind.FOUR_VERTICES
            ):
                return True
            case _:
                return False


@dataclass(frozen=True)
class StatementsQuestionData(QuestionData[tuple[int, ...]]):
    """Shows ``statements`` and asks which are true, ``answer``, their positions in order: as
    multiple choice, the one true statement; written, each circled true or false."""

    statements: tuple[Statement, ...]
    answer: tuple[int, ...]
    wording: int = 0


type QuadrilateralsQuestionData = (
    FindQuestionData
    | BestNameQuestionData
    | GroupNameQuestionData
    | NotNamedQuestionData
    | AllNamedQuestionData
    | CutQuestionData
    | GroupsQuestionData
    | DrawQuestionData
    | DrawnChoiceQuestionData
    | RiddleQuestionData
    | WhyQuestionData
    | StatementsQuestionData
)
# A choice is a figure's or a set's position, a count, a name, the positions of figures,
# sections, names of pieces, a statement about groups, a reason, or a statement
type Option = (
    int | FigureName | tuple[int, ...] | Sections | PieceNames | GroupClaim | Reason | Statement
)
type QuadrilateralsQuestion = Question[
    QuadrilateralsQuestionData, FreeResponse | MultipleChoice[Option]
]
