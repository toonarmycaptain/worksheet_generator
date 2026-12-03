"""
Tests for the quadrilaterals worksheet PDFs, rendered from hand-built questions.

The question generator is not used: each question is built with its response, so every type and
form appears.

Each case's output is stored as text decoded from the PDF, in one file with a section per case:
``goldens/quadrilaterals_worksheet_pdf_expecteds.txt``. The text includes every question in its
wording, the word list under the header on each page of a sheet with a name to write, the
figures in a row or two rows at one scale, turned or standing, the labels under them, the
lettered figures and sets, the sets in their boxes, a cut figure's numbered sections, a table of
groups and their attributes with any figures shown under it, the dot grid to draw on, two best
name problems side by side and wide ones alone, the written choices in rows, the words and the
True and False to circle, the explain lines, the answer lines, the answer bank, the pattern, the
answer key with its example drawing and the page breaks. To regenerate sections after an
intended change, uncomment the ``write_section`` lines in ``test_pdf_draws_the_expected_text``
and run it (``-k`` selects cases).
"""

from collections.abc import Sequence

import pytest

from core.cut_figures.data import CutForm, CutQuestionData, PieceNames, Sections
from core.figures.attributes import FigureName
from core.figures.cuts import SQUARE_PUZZLE, TRIANGLE_IN_SEVEN, TRIANGLE_IN_SIX
from core.figures.flat import (
    Curve,
    CurvedShape,
    DotGrid,
    Figure,
    LatticePolygon,
    Pose,
    RegularPolygon,
    ShownFigure,
)
from core.figures.shapes import figures_named, polygons_with_sides, resting_pose
from core.figures.traits import Trait
from core.quadrilaterals.data import (
    BEST_NAMES,
    AllNamedQuestionData,
    BestNameQuestionData,
    CountClue,
    DrawnChoiceQuestionData,
    DrawQuestionData,
    FindForm,
    FindQuestionData,
    GroupClaim,
    GroupNameQuestionData,
    GroupsQuestionData,
    NotNamedQuestionData,
    QuadrilateralsQuestion,
    Reason,
    RiddleQuestionData,
    Statement,
    StatementKind,
    StatementsQuestionData,
    WhyQuestionData,
)
from core.question import FreeResponse, MultipleChoice, Question
from tests.helpers import GOLDENS, pdf_text, read_sections, render_quadrilaterals

EXPECTED = GOLDENS / "quadrilaterals_worksheet_pdf_expecteds.txt"
SQUARE, RECTANGLE, RHOMBUS, PARALLELOGRAM, TRAPEZOID, QUADRILATERAL = BEST_NAMES


def _turned(figure: Figure, turn: int = 30, mirrored: bool = False) -> ShownFigure:
    """Return ``figure`` turned."""
    return ShownFigure(figure, Pose(turn, mirrored))


def _standing(figure: Figure) -> ShownFigure:
    """Return ``figure`` standing on a side."""
    return ShownFigure(figure, resting_pose(figure))


SQ = _turned(figures_named(SQUARE)[0], 45)
RE = _turned(figures_named(RECTANGLE)[2])
RH = _turned(figures_named(RHOMBUS)[1], 90)
PA = _turned(figures_named(PARALLELOGRAM)[3], 15, True)
TR = _turned(figures_named(TRAPEZOID)[5], 180)
QU = _turned(figures_named(QUADRILATERAL)[4], 60)
DART = _turned(figures_named(QUADRILATERAL)[-1], 300)
TRIANGLE = _turned(polygons_with_sides(3)[10], 120)
PENTAGON = ShownFigure(RegularPolygon(5, 3))
OCTAGON = _turned(polygons_with_sides(8)[0], 45)
OVAL = ShownFigure(CurvedShape(Curve.OVAL, 4))
CRESCENT = _turned(CurvedShape(Curve.CRESCENT, 2), 90)
ROW = (TRIANGLE, SQ, OVAL, TR, PENTAGON)
EIGHT = (TRIANGLE, SQ, OVAL, TR, PENTAGON, RH, OCTAGON, CRESCENT)

TWO = FindQuestionData(ROW, FindForm.TWO, (1, 3))
EVERY = FindQuestionData((QU, OVAL, RE, DART, OCTAGON), FindForm.EVERY, (0, 2, 3), 1)
HOW_MANY = FindQuestionData(EIGHT, FindForm.HOW_MANY, (1, 3, 5), 2)
BEST = BestNameQuestionData(RH, RHOMBUS)
BEST_STANDING = BestNameQuestionData(_standing(figures_named(TRAPEZOID)[5]), TRAPEZOID, 1)
BEST_OTHER = BestNameQuestionData(QU, QUADRILATERAL, 2)
GROUP = GroupNameQuestionData(
    (_turned(figures_named(RECTANGLE)[0]), RE, _turned(figures_named(RECTANGLE)[5], 90)),
    RECTANGLE,
)
MIXED = GroupNameQuestionData((SQ, TR, QU), QUADRILATERAL, 1)
NOT_NAMED = NotNamedQuestionData((RH, TR, QU, RE, DART), (2, 4))
ALL_NAMED = AllNamedQuestionData(
    ((SQ, RE, TR, QU), (SQ, RE, RH, PA), (DART, RE, RH, PA), (RH, PA, QU, TR)), 1
)

CUT_WHICH = CutQuestionData(ShownFigure(TRIANGLE_IN_SEVEN), CutForm.WHICH, (4, 5))
CUT_HOW_MANY = CutQuestionData(
    ShownFigure(TRIANGLE_IN_SIX, Pose(90, True)), CutForm.HOW_MANY, (2, 3, 4), 1
)
# a square and a parallelogram
CUT_NAMES = CutQuestionData(ShownFigure(SQUARE_PUZZLE), CutForm.NAMES, (4, 6))
GROUPS_NAMED = GroupsQuestionData(
    "Maria",
    (Trait.QUADRILATERAL, Trait.EQUAL_SIDES, Trait.MORE_THAN_4_SIDES),
    FigureName.SQUARE,
    (0, 1),
)
GROUPS_SHOWN = GroupsQuestionData(  # written: the one figure shown
    "Kai",
    (Trait.SIDES_3, Trait.POLYGON, Trait.VERTICES_6),
    0,
    (1,),
    (PENTAGON,),
    1,
)
GROUPS_DRAWN = GroupsQuestionData(  # multiple choice: Figures W to Z
    "Ana",
    (Trait.QUADRILATERAL, Trait.EQUAL_SIDES, Trait.MORE_THAN_4_SIDES),
    0,
    (0, 1),
    (SQ, TRIANGLE, PENTAGON, OCTAGON),
)
DRAW = DrawQuestionData(DotGrid(6, 6), LatticePolygon(((2, 0), (4, 1), (2, 5), (0, 1))), 1)
DRAWN_CHOICE = DrawnChoiceQuestionData("Ana", (TR, QU, RE, PA), 1)
RIDDLE = RiddleQuestionData(
    CountClue.BOTH,
    True,
    (FigureName.TRIANGLE, FigureName.RHOMBUS, FigureName.PENTAGON, FigureName.HEXAGON),
    FigureName.RHOMBUS,
)
RIDDLE_UNTOLD = RiddleQuestionData(
    CountClue.POLYGON,
    None,
    (FigureName.OCTAGON, FigureName.TRAPEZOID, FigureName.TRIANGLE, FigureName.HEXAGON),
    FigureName.TRAPEZOID,
    1,
)
WHY = WhyQuestionData(FigureName.TRAPEZOID, Reason.FOUR_SIDES)
STATEMENTS = StatementsQuestionData(
    (
        Statement(StatementKind.IS_QUADRILATERAL, FigureName.SQUARE),
        Statement(StatementKind.EVERY_QUADRILATERAL, FigureName.RECTANGLE),
        Statement(StatementKind.CONGRUENT, FigureName.RHOMBUS),
        Statement(StatementKind.FIVE_SIDES, FigureName.TRAPEZOID),
    ),
    (0, 2),
)
STATEMENT_CHOICE = StatementsQuestionData(
    (
        Statement(StatementKind.NOT_QUADRILATERAL, FigureName.SQUARE),
        Statement(StatementKind.FOUR_VERTICES, FigureName.PARALLELOGRAM),
        Statement(StatementKind.FIVE_SIDES, FigureName.RHOMBUS),
        Statement(StatementKind.EVERY_QUADRILATERAL, FigureName.TRAPEZOID),
    ),
    (1,),
    1,
)

WRITTEN: list[QuadrilateralsQuestion] = [
    Question(data, FreeResponse())
    for data in (
        TWO,
        EVERY,
        HOW_MANY,
        BEST,  # two best names side by side
        BEST_STANDING,
        GROUP,
        BEST_OTHER,  # alone, between wide problems
        MIXED,
        NOT_NAMED,
        ALL_NAMED,  # past the bottom margin: a new page, with the word list
        BEST,
    )
]

CHOICES: list[QuadrilateralsQuestion] = [
    Question(TWO, MultipleChoice((0, 1, 2, 3, 4), frozenset({1, 3}))),
    Question(
        EVERY,
        MultipleChoice(((1, 4), (0, 2, 3, 4), (0, 2, 3), (1,)), frozenset({2})),
    ),
    Question(HOW_MANY, MultipleChoice((2, 3, 4, 5), frozenset({1}))),
    Question(BEST, MultipleChoice((SQUARE, RHOMBUS, PARALLELOGRAM, TRAPEZOID), frozenset({1}))),
    Question(
        BEST_OTHER,
        MultipleChoice((TRAPEZOID, PARALLELOGRAM, QUADRILATERAL, RECTANGLE), frozenset({2})),
    ),
    Question(MIXED, MultipleChoice((SQUARE, TRAPEZOID, QUADRILATERAL, RHOMBUS), frozenset({2}))),
    Question(
        NOT_NAMED,
        MultipleChoice(((0, 1, 3), (1, 2, 4), (2, 4), (0, 3)), frozenset({2})),
    ),
    Question(ALL_NAMED, MultipleChoice((0, 1, 2, 3), frozenset({1}))),
]

TILES: list[QuadrilateralsQuestion] = [
    Question(HOW_MANY, FreeResponse()),
    Question(BEST, FreeResponse()),
    Question(BEST_OTHER, FreeResponse()),
    Question(GROUP, FreeResponse()),
]

WRITTEN_3B: list[QuadrilateralsQuestion] = [
    Question(data, FreeResponse())
    for data in (
        CUT_WHICH,
        CUT_HOW_MANY,
        CUT_NAMES,  # the names are written, from the word list
        GROUPS_NAMED,
        GROUPS_SHOWN,
        DRAW,  # its answer key entry draws the example
        RIDDLE,
        RIDDLE_UNTOLD,
        WHY,  # explain lines
        STATEMENTS,  # True and False to circle beside each
    )
]

CHOICES_3B: list[QuadrilateralsQuestion] = [
    Question(
        CUT_WHICH,
        MultipleChoice(
            (Sections((4, 5)), Sections((1, 5)), Sections((1, 3)), Sections((0, 2))),
            frozenset({0}),
        ),
    ),
    Question(CUT_HOW_MANY, MultipleChoice((1, 2, 3, 4), frozenset({2}))),
    Question(
        CUT_NAMES,
        MultipleChoice(
            (
                PieceNames((FigureName.SQUARE, FigureName.PARALLELOGRAM)),
                PieceNames((FigureName.PARALLELOGRAM, FigureName.TRIANGLE)),
                PieceNames((FigureName.RHOMBUS, FigureName.PARALLELOGRAM)),
                PieceNames((FigureName.SQUARE, FigureName.TRAPEZOID)),
            ),
            frozenset({0}),
        ),
    ),
    Question(
        GROUPS_NAMED,
        MultipleChoice(
            (
                GroupClaim(FigureName.SQUARE, (0, 1)),
                GroupClaim(FigureName.RECTANGLE, (0, 1)),
                GroupClaim(FigureName.TRIANGLE, (1,)),
                GroupClaim(FigureName.OCTAGON, (0, 1, 2)),
            ),
            frozenset({0}),
        ),
    ),
    Question(
        GROUPS_DRAWN,
        MultipleChoice(
            (
                GroupClaim(1, (0,)),
                GroupClaim(2, (0, 2)),
                GroupClaim(3, (1,)),
                GroupClaim(0, (0, 1)),
            ),
            frozenset({3}),
        ),
    ),
    Question(DRAWN_CHOICE, MultipleChoice((0, 1, 2, 3), frozenset({1}))),
    Question(RIDDLE, MultipleChoice(RIDDLE.names, frozenset({1}))),
    Question(
        WHY,
        MultipleChoice(
            (Reason.THREE_SIDES, Reason.FOUR_SIDES, Reason.POLYGON, Reason.CONGRUENT),
            frozenset({1}),
        ),
    ),
    Question(STATEMENT_CHOICE, MultipleChoice(STATEMENT_CHOICE.statements, frozenset({1}))),
]

TILES_3B: list[QuadrilateralsQuestion] = [
    Question(CUT_HOW_MANY, FreeResponse()),
    Question(GROUPS_NAMED, FreeResponse()),
    Question(GROUPS_SHOWN, FreeResponse()),
]


@pytest.mark.parametrize(
    ("case_name", "questions", "slot_of", "answer_key", "word_list", "title", "label"),
    [
        ("written", WRITTEN, None, True, True, "Quadrilaterals", "Sheet A"),
        ("choices", CHOICES, None, True, True, "Quadrilaterals", "Sheet A"),
        ("no_word_list", WRITTEN[3:5], None, False, False, "Quadrilaterals", "Sheet A"),
        ("tiles", TILES, (0, 1, 6, 7), True, True, "Quadrilaterals", "Sheet A"),
        ("other_title_and_label", WRITTEN[:1], None, False, True, "Shapes", "Day 2"),
        ("written_3b", WRITTEN_3B, None, True, True, "Quadrilaterals", "Sheet A"),
        ("choices_3b", CHOICES_3B, None, True, True, "Quadrilaterals", "Sheet A"),
        ("tiles_3b", TILES_3B, (0, 1, 6), True, True, "Quadrilaterals", "Sheet A"),
        # eight example drawings: the key goes on to a second page
        (
            "key_page_break",
            [Question(DRAW, FreeResponse())] * 8,
            None,
            True,
            True,
            "Quadrilaterals",
            "Sheet A",
        ),
    ],
)
def test_pdf_draws_the_expected_text(
    case_name: str,
    questions: Sequence[QuadrilateralsQuestion],
    slot_of: tuple[int, ...] | None,
    answer_key: bool,
    word_list: bool,
    title: str,
    label: str,
) -> None:
    """
    The decoded PDF matches this case's section of
    ``quadrilaterals_worksheet_pdf_expecteds.txt``.

    One comparison covers each problem's question, its figures, labels, sets and lettered
    choices, its answer line, the word list, the rows of problems and their page breaks, the
    answer bank and pattern, the answer key, and the title and label.
    """
    actual = pdf_text(
        render_quadrilaterals(questions, slot_of, answer_key, title, label, word_list=word_list)
    )

    # to regenerate, uncomment:
    # from tests.helpers import write_section
    # write_section(EXPECTED, case_name, actual)

    assert actual == read_sections(EXPECTED).get(case_name)
