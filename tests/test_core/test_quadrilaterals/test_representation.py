"""
Tests for what a quadrilaterals question shows: its wording, labels, table, statements, names
to circle, dot grid, choices and answers.
"""

import pytest

from core.cut_figures.data import CutForm, CutQuestionData, PieceNames, Sections
from core.figure_groups.representation import groups_table
from core.figures.attributes import FigureName
from core.figures.cuts import SQUARE_PUZZLE, TRIANGLE_IN_SEVEN, TRIANGLE_IN_SIX
from core.figures.flat import DotGrid, LatticePolygon, ShownFigure
from core.figures.shapes import CURVED_SHAPES, figures_named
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
    QuadrilateralsQuestionData,
    Reason,
    RiddleQuestionData,
    Statement,
    StatementKind,
    StatementsQuestionData,
    WhyQuestionData,
)
from core.quadrilaterals.representation import (
    answer_line,
    choice_text,
    choices_are_drawn,
    dot_grid,
    explained,
    figures,
    figures_are_choices,
    labels,
    quadrilaterals_tile_question,
    question,
    set_labels,
    solution,
    statements,
    tile_answer,
    uses_word_list,
    words_to_circle,
)
from core.self_check_tiles import TileQuestion

SQUARE, RECTANGLE, RHOMBUS, PARALLELOGRAM, TRAPEZOID, QUADRILATERAL = BEST_NAMES
NAMES = "a rhombus, parallelogram, trapezoid, rectangle, or square"


def _one(name: FigureName) -> ShownFigure:
    """Return the first figure whose best name is ``name``, unturned."""
    return ShownFigure(figures_named(name)[0])


SQ, RE, RH, PA, TR, QU = (_one(name) for name in BEST_NAMES)
CIRCLE = ShownFigure(CURVED_SHAPES[0])
FIVE = (CIRCLE, SQ, CIRCLE, TR, CIRCLE)
TWO = FindQuestionData(FIVE, FindForm.TWO, (1, 3))
EVERY = FindQuestionData(FIVE, FindForm.EVERY, (1, 3))
EVERY_ONE = FindQuestionData(FIVE, FindForm.EVERY, (3,), wording=1)
HOW_MANY = FindQuestionData((CIRCLE, SQ, TR, CIRCLE) * 2, FindForm.HOW_MANY, (1, 2, 5, 6), 2)
BEST = BestNameQuestionData(RH, RHOMBUS)
BEST_OTHER = BestNameQuestionData(QU, QUADRILATERAL, wording=4)
GROUP = GroupNameQuestionData((PA, PA, PA), PARALLELOGRAM)
MIXED = GroupNameQuestionData((SQ, TR, QU), QUADRILATERAL, wording=5)
# a cut figure in a mixed group, though the sheet makes none, is described as unnamed
CUT = GroupNameQuestionData((RE, ShownFigure(TRIANGLE_IN_SEVEN)), QUADRILATERAL)
NOT_NAMED = NotNamedQuestionData((RH, TR, QU, RE, QU), (2, 4), 1)
ALL_NAMED = AllNamedQuestionData(((SQ, RE, TR, QU), (SQ, RE, RH, PA), (QU, RE, RH, PA)), 1)
TRIANGLE, PENTAGON, HEXAGON, OCTAGON = (
    FigureName.TRIANGLE,
    FigureName.PENTAGON,
    FigureName.HEXAGON,
    FigureName.OCTAGON,
)
CUT_WHICH = CutQuestionData(ShownFigure(TRIANGLE_IN_SEVEN), CutForm.WHICH, (4, 5))
CUT_WHICH_1 = CutQuestionData(ShownFigure(TRIANGLE_IN_SEVEN), CutForm.WHICH, (4, 5), 1)
CUT_HOW_MANY = CutQuestionData(ShownFigure(TRIANGLE_IN_SIX), CutForm.HOW_MANY, (2, 3, 4), 1)
CUT_NAMES = CutQuestionData(ShownFigure(SQUARE_PUZZLE), CutForm.NAMES, (4, 6))
CUT_NAMES_1 = CutQuestionData(ShownFigure(SQUARE_PUZZLE), CutForm.NAMES, (4, 6), 1)
RULES = (Trait.QUADRILATERAL, Trait.EQUAL_SIDES, Trait.MORE_THAN_4_SIDES)
GROUPS_NAMED = GroupsQuestionData("Maria", RULES, SQUARE, (0, 1))
GROUPS_OCTAGON = GroupsQuestionData(
    "Jamal",
    (Trait.SIDES_3, Trait.POLYGON, Trait.VERTICES_6),
    OCTAGON,
    (1,),
    wording=1,
)
GROUPS_SHOWN = GroupsQuestionData("Maria", RULES, 0, (0, 1), (SQ,))
GROUPS_DRAWN = GroupsQuestionData("Maria", RULES, 2, (0, 1, 2), (SQ, RE, RH, PA), 1)
KITE = LatticePolygon(((2, 0), (4, 1), (2, 5), (0, 1)))
DRAW = DrawQuestionData(DotGrid(6, 6), KITE, 2)
DRAWN = DrawnChoiceQuestionData("Ana", (TR, QU, RE, PA), 1, 1)
RIDDLE = RiddleQuestionData(CountClue.BOTH, True, (TRIANGLE, RHOMBUS, PENTAGON, HEXAGON), RHOMBUS)
RIDDLE_UNEQUAL = RiddleQuestionData(
    CountClue.VERTICES, False, (SQUARE, RHOMBUS, TRAPEZOID, OCTAGON), TRAPEZOID, 1
)
RIDDLE_UNTOLD = RiddleQuestionData(
    CountClue.POLYGON, None, (OCTAGON, QUADRILATERAL, TRIANGLE, HEXAGON), QUADRILATERAL
)
RIDDLE_SIDES = RiddleQuestionData(
    CountClue.SIDES, False, (RECTANGLE, SQUARE, RHOMBUS, PENTAGON), RECTANGLE
)
WHY = WhyQuestionData(TRAPEZOID)
WHY_1 = WhyQuestionData(RECTANGLE, Reason.FOUR_SIDED_POLYGON, 1)
STATEMENTS = StatementsQuestionData(
    (
        Statement(StatementKind.IS_QUADRILATERAL, SQUARE),
        Statement(StatementKind.EVERY_QUADRILATERAL, RECTANGLE),
        Statement(StatementKind.CONGRUENT, RHOMBUS),
        Statement(StatementKind.FIVE_SIDES, TRAPEZOID),
    ),
    (0, 2),
)
STATEMENT_CHOICE = StatementsQuestionData(
    (
        Statement(StatementKind.NOT_QUADRILATERAL, SQUARE),
        Statement(StatementKind.FOUR_VERTICES, PARALLELOGRAM),
        Statement(StatementKind.FIVE_SIDES, RHOMBUS),
        Statement(StatementKind.EVERY_QUADRILATERAL, TRAPEZOID),
    ),
    (1,),
    1,
)
STORY = (
    "Maria put figures into groups based on certain attributes. Sometimes Maria put figures into "
    "more than one group."
)


@pytest.mark.parametrize(
    ("data", "choices", "tiles", "expected"),
    [
        (TWO, True, False, "Which figures are quadrilaterals? Circle the TWO correct answers."),
        (TWO, False, False, "Circle the TWO figures that are quadrilaterals."),
        (EVERY, True, False, "A group of figures is shown. Which figures are quadrilaterals?"),
        (EVERY, False, False, "Circle every figure that is a quadrilateral."),
        (EVERY_ONE, False, False, "Circle all the quadrilaterals in this group of figures."),
        # how many reads the same every way; wording 2 of 3
        (
            HOW_MANY,
            False,
            True,
            "A group of figures is shown. How many of the figures are quadrilaterals?",
        ),
        (BEST, True, False, "Which name best describes this shape?"),
        (BEST, False, True, "Which name best describes this shape?"),
        (BEST, False, False, "Write the name that best describes this shape."),
        # wording 4 is the second of three
        (BEST_OTHER, False, False, "What is the best name for this shape?"),
        (
            GROUP,
            False,
            False,
            "A group of figures is shown. Write the word that best describes all the figures in "
            "the group.",
        ),
        (
            GROUP,
            False,
            True,
            "A group of figures is shown. Which word best describes all the figures in the group?",
        ),
        (MIXED, True, False, "Which word best describes all of these figures?"),
        (NOT_NAMED, True, False, f"Which figures do not appear to be {NAMES}?"),
        (NOT_NAMED, False, False, f"Circle each figure that does not appear to be {NAMES}."),
        (ALL_NAMED, True, False, f"In which set do all the figures appear to be either {NAMES}?"),
        (
            ALL_NAMED,
            False,
            False,
            f"Circle the set in which all the figures appear to be either {NAMES}.",
        ),
        (
            CUT_WHICH,
            True,
            False,
            "A figure is divided into 7 sections, as shown. Which 2 sections are quadrilaterals?",
        ),
        (
            CUT_WHICH,
            False,
            False,
            "A figure is divided into 7 sections, as shown. Write the numbers of the 2 sections "
            "that are quadrilaterals.",
        ),
        (
            CUT_WHICH_1,
            False,
            False,
            "Which 2 sections of this figure are quadrilaterals? Write their numbers.",
        ),
        # how many reads the same every way
        (CUT_HOW_MANY, False, True, "How many sections of this figure are quadrilaterals?"),
        (
            CUT_NAMES,
            True,
            False,
            "A puzzle has 7 pieces, as shown. Which answer choice best describes the 2 "
            "quadrilaterals that are pieces of the puzzle?",
        ),
        (
            CUT_NAMES_1,
            False,
            False,
            "The 7 pieces of a puzzle are shown. Write the best name for each of the 2 pieces "
            "that are quadrilaterals.",
        ),
        (
            GROUPS_NAMED,
            False,
            False,
            f"{STORY} Write the number of every group a square could be put into.",
        ),
        # "an" before a vowel
        (
            GROUPS_OCTAGON,
            False,
            False,
            "Jamal sorted figures into groups by their attributes. Some figures went into more "
            "than one group. Which groups could an octagon be put into? Write the number of each "
            "one.",
        ),
        (GROUPS_NAMED, True, False, f"{STORY} Which statement is true?"),
        (
            GROUPS_SHOWN,
            False,
            False,
            f"{STORY} Write the number of every group this figure could be put into.",
        ),
        (
            GROUPS_DRAWN,
            True,
            False,
            "Maria sorted figures into groups by their attributes. Some figures went into more "
            "than one group. Which statement about the figures shown is true?",
        ),
        (
            DRAWN,
            True,
            False,
            f"Ana drew a figure with 4 sides that does not appear to be {NAMES}. Which could be "
            "the figure Ana drew?",
        ),
        (
            DRAW,
            False,
            False,
            f"On the dot grid, draw a figure with 4 sides that does not appear to be {NAMES}.",
        ),
        (
            RIDDLE,
            True,
            False,
            "I have 4 sides and 4 vertices. All my sides are congruent. Which shape could I be?",
        ),
        (
            RIDDLE_UNEQUAL,
            False,
            False,
            "I have 4 vertices. Not all my sides have equal lengths. Circle the name of a shape I "
            "could be.",
        ),
        (
            RIDDLE_UNTOLD,
            False,
            False,
            "I am a polygon with 4 vertices. Circle the shape I could be.",
        ),
        (
            RIDDLE_SIDES,
            True,
            False,
            "I have 4 sides. My sides are not all congruent. Which shape could I be?",
        ),
        (WHY, True, False, "Why is a trapezoid a quadrilateral?"),
        (WHY_1, False, False, "Why is a rectangle a quadrilateral? Explain."),
        (STATEMENTS, False, False, "Circle True or False for each statement."),
        (STATEMENT_CHOICE, True, False, "Which statement about quadrilaterals is true?"),
    ],
)
def test_question(
    data: QuadrilateralsQuestionData, choices: bool, tiles: bool, expected: str
) -> None:
    """A question is worded for choices, tiles or a written answer, in its drawn wording."""
    assert question(data, choices, tiles) == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        # the figures are the choices, lettered as choices are
        (TWO, True, ((), True, True)),
        (TWO, False, (("Figure V", "Figure W", "Figure X", "Figure Y", "Figure Z"), False, False)),
        (EVERY, True, (("Figure V", "Figure W", "Figure X", "Figure Y", "Figure Z"), False, False)),
        # counted, never named
        (HOW_MANY, False, ((), False, False)),
        (BEST, True, ((), False, False)),
        (
            NOT_NAMED,
            True,
            (("Figure V", "Figure W", "Figure X", "Figure Y", "Figure Z"), False, False),
        ),
        (ALL_NAMED, True, ((), False, True)),
        (ALL_NAMED, False, ((), False, False)),
        # the figures statements are about
        (GROUPS_DRAWN, True, (("Figure W", "Figure X", "Figure Y", "Figure Z"), False, False)),
        # the only figure
        (GROUPS_SHOWN, False, ((), False, False)),
        (DRAWN, True, ((), True, True)),
        (CUT_WHICH, True, ((), False, False)),
        (DRAW, False, ((), False, False)),
    ],
)
def test_labels(
    data: QuadrilateralsQuestionData,
    choices: bool,
    expected: tuple[tuple[str, ...], bool, bool],
) -> None:
    """The labels under a question's figures, whether the figures are its choices, and whether
    its choices are drawn."""
    assert (
        labels(data, choices),
        figures_are_choices(data, choices),
        choices_are_drawn(data, choices),
    ) == expected


@pytest.mark.parametrize(
    ("choices", "expected"),
    [(True, ()), (False, ("Set W", "Set X", "Set Y", "Set Z"))],
)
def test_set_labels(choices: bool, expected: tuple[str, ...]) -> None:
    """Written sets are labelled; as choices, they're lettered instead."""
    assert set_labels(ALL_NAMED, choices) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (TWO, FIVE),
        (BEST, (RH,)),
        (GROUP, (PA, PA, PA)),
        (ALL_NAMED, ()),  # sets, not a row
        (CUT_WHICH, (ShownFigure(TRIANGLE_IN_SEVEN),)),
        (GROUPS_NAMED, ()),
        (GROUPS_DRAWN, (SQ, RE, RH, PA)),
        (DRAWN, (TR, QU, RE, PA)),
        (DRAW, ()),
        (RIDDLE, ()),
        (WHY, ()),
        (STATEMENTS, ()),
    ],
)
def test_figures(data: QuadrilateralsQuestionData, expected: tuple[ShownFigure, ...]) -> None:
    """The figures a question shows in a row."""
    assert figures(data) == expected


@pytest.mark.parametrize(
    ("data", "choices", "tiles", "expected"),
    [
        # (answer line, word list)
        (HOW_MANY, False, False, (True, False)),
        (EVERY, False, False, (False, False)),  # circled
        (BEST, False, False, (True, True)),
        (GROUP, False, False, (True, True)),
        (BEST, True, False, (False, False)),
        (BEST, False, True, (False, False)),
        (NOT_NAMED, False, False, (False, False)),
        (ALL_NAMED, False, False, (False, False)),
        (CUT_WHICH, False, False, (True, False)),
        (CUT_NAMES, False, False, (True, True)),
        (CUT_NAMES, True, False, (False, False)),
        (CUT_HOW_MANY, False, True, (False, False)),
        (GROUPS_NAMED, False, False, (True, False)),
        (DRAW, False, False, (False, False)),  # drawn
        (RIDDLE, False, False, (False, False)),  # circled
        (WHY, False, False, (False, False)),  # explained
        (STATEMENTS, False, False, (False, False)),  # circled
    ],
)
def test_answer_line_and_word_list(
    data: QuadrilateralsQuestionData, choices: bool, tiles: bool, expected: tuple[bool, bool]
) -> None:
    """A count or a name to write goes on a line; a name to write uses the word list."""
    assert (answer_line(data, choices, tiles), uses_word_list(data, choices, tiles)) == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        (HOW_MANY, False, "4 (the figures with 4 sides)"),
        (
            FindQuestionData((CIRCLE, TR) * 4, FindForm.HOW_MANY, ()),
            False,
            "0 (no figure has 4 sides)",
        ),
        (TWO, True, "Each has 4 sides."),
        (TWO, False, "Figures W and Y have 4 sides."),
        (EVERY_ONE, False, "Figure Y only has 4 sides."),
        (
            FindQuestionData(FIVE, FindForm.EVERY, (0, 1, 3)),
            False,
            "Figures V, W, and Y have 4 sides.",
        ),
        (BEST, False, "rhombus"),
        (BEST_OTHER, True, f"quadrilateral (it does not appear to be {NAMES})"),
        (GROUP, False, "parallelogram"),
        (MIXED, False, "quadrilateral: they are a square, a trapezoid, and another quadrilateral"),
        (CUT, False, "quadrilateral: they are a rectangle and another quadrilateral"),
        (NOT_NAMED, False, "Figures X and Z (V rhombus, W trapezoid, Y rectangle)"),
        (ALL_NAMED, False, "Set X (square, rectangle, rhombus, parallelogram)"),
        (ALL_NAMED, True, "(square, rectangle, rhombus, parallelogram)"),
        (CUT_WHICH, False, "Sections 5 and 6 (each has 4 sides)"),
        (CUT_HOW_MANY, False, "3 (sections 3, 4, and 5)"),
        (
            CutQuestionData(ShownFigure(TRIANGLE_IN_SIX), CutForm.HOW_MANY, (3,)),
            False,
            "1 (section 4)",
        ),
        (
            CutQuestionData(ShownFigure(TRIANGLE_IN_SIX), CutForm.HOW_MANY, ()),
            False,
            "0 (no section has 4 sides)",
        ),
        (CUT_NAMES, True, "square and parallelogram (pieces 5 and 7)"),
        (
            CutQuestionData(ShownFigure(TRIANGLE_IN_SIX), CutForm.NAMES, (2, 3, 4)),
            False,
            "square, trapezoid, and quadrilateral (pieces 3, 4, and 5)",
        ),
        (GROUPS_NAMED, False, "Groups 1 and 2"),
        (GROUPS_OCTAGON, False, "Group 2"),
        (GROUPS_NAMED, True, "A square could be put into Groups 1 and 2 only."),
        (GROUPS_DRAWN, True, "Figure Y could be put into all the groups."),
        (DRAW, False, "Answers vary. For example:"),
        (DRAWN, True, "The others are a trapezoid, a rectangle, and a parallelogram."),
        (RIDDLE, False, "rhombus"),
        (WHY, False, "It has 4 sides and 4 vertices."),
        (WHY_1, True, "It is a polygon with exactly 4 sides."),
        (STATEMENT_CHOICE, True, "Every parallelogram has 4 vertices."),
        (STATEMENTS, False, "1 True, 2 False, 3 True, 4 False"),
    ],
)
def test_solution(data: QuadrilateralsQuestionData, choices: bool, expected: str) -> None:
    """The answer key's entry: the answer and why, after the letters with choices."""
    assert solution(data, choices) == expected


@pytest.mark.parametrize(
    ("option", "expected"),
    [
        (TRAPEZOID, "Trapezoid"),
        ((2,), "Figure X only"),
        ((0, 4), "Figures V and Z"),
        (5, "5"),
        (0, "0"),
        (True, None),  # not a count
        (SQ, None),  # a figure, drawn
        (Sections((4, 5)), "Sections 5 and 6"),
        (Sections((0, 2, 5)), "Sections 1, 3, and 6"),
        (PieceNames((SQUARE, PARALLELOGRAM)), "Square and parallelogram"),
        (PieceNames((SQUARE, TRAPEZOID, TRAPEZOID)), "Square and 2 trapezoids"),
        (PieceNames((RHOMBUS, RHOMBUS)), "2 rhombuses"),
        (PieceNames((PARALLELOGRAM, PARALLELOGRAM, TRIANGLE)), "2 parallelograms and triangle"),
        (GroupClaim(SQUARE, (0, 1)), "A square could be put into Groups 1 and 2 only."),
        (GroupClaim(OCTAGON, (0, 1, 2)), "An octagon could be put into all the groups."),
        (GroupClaim(2, (1,)), "Figure Y could be put into Group 2 only."),
        (Reason.FOUR_SIDES, "It has 4 sides and 4 vertices."),
        (Reason.FOUR_SIDED_POLYGON, "It is a polygon with exactly 4 sides."),
        (Reason.POLYGON, "It is a polygon."),
        (Reason.CONGRUENT, "All its sides are congruent."),
        (Reason.THREE_SIDES, "It has 3 sides and 3 vertices."),
        (Reason.FIVE_SIDED_POLYGON, "It is a polygon with exactly 5 sides."),
        (Reason.FIVE_VERTICES, "It has 5 vertices."),
        (Statement(StatementKind.IS_QUADRILATERAL, SQUARE), "Every square is a quadrilateral."),
        (
            Statement(StatementKind.EVERY_QUADRILATERAL, RECTANGLE),
            "Every quadrilateral is a rectangle.",
        ),
        (
            Statement(StatementKind.NOT_EVERY_QUADRILATERAL, RHOMBUS),
            "Not every quadrilateral is a rhombus.",
        ),
        (
            Statement(StatementKind.FOUR_VERTICES, PARALLELOGRAM),
            "Every parallelogram has 4 vertices.",
        ),
        (Statement(StatementKind.FIVE_SIDES, TRAPEZOID), "A trapezoid can have 5 sides."),
        (Statement(StatementKind.CONGRUENT, SQUARE), "Every square has all sides congruent."),
        (Statement(StatementKind.NOT_QUADRILATERAL, RHOMBUS), "A rhombus is not a quadrilateral."),
    ],
)
def test_choice_text(option: object, expected: str | None) -> None:
    """A written choice: a name, a list of figures or sections, names of pieces, a statement
    about groups, a reason, a statement or a count; a figure or set is drawn."""
    assert choice_text(option) == expected


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            HOW_MANY,
            TileQuestion(
                "A group of figures is shown. How many of the figures are quadrilaterals?",
                "4",
                "4 (the figures with 4 sides)",
            ),
        ),
        (
            BEST_OTHER,
            TileQuestion(
                "What is the best name for this shape?",
                "quadrilateral",
                f"quadrilateral (it does not appear to be {NAMES})",
            ),
        ),
        (
            GROUP,
            TileQuestion(
                "A group of figures is shown. Which word best describes all the figures in the "
                "group?",
                "parallelogram",
                "parallelogram",
            ),
        ),
        (
            CUT_HOW_MANY,
            TileQuestion(
                "How many sections of this figure are quadrilaterals?",
                "3",
                "3 (sections 3, 4, and 5)",
            ),
        ),
        # worded as written
        (
            GROUPS_NAMED,
            TileQuestion(
                f"{STORY} Write the number of every group a square could be put into.",
                "Groups 1 and 2",
                "Groups 1 and 2",
            ),
        ),
        (
            GROUPS_OCTAGON,
            TileQuestion(
                "Jamal sorted figures into groups by their attributes. Some figures went into "
                "more than one group. Which groups could an octagon be put into? Write the number "
                "of each one.",
                "Group 2",
                "Group 2",
            ),
        ),
    ],
)
def test_quadrilaterals_tile_question(
    data: QuadrilateralsQuestionData, expected: TileQuestion
) -> None:
    """A tile question is worded for tiles, its answer a count or a name."""
    assert quadrilaterals_tile_question(data) == expected


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (TWO, "FindQuestionData has no single answer for a tile."),
        (NOT_NAMED, "NotNamedQuestionData has no single answer for a tile."),
        (ALL_NAMED, "AllNamedQuestionData has no single answer for a tile."),
        (CUT_WHICH, "CutQuestionData has no single answer for a tile."),
        (CUT_NAMES, "CutQuestionData has no single answer for a tile."),
        (DRAW, "DrawQuestionData has no single answer for a tile."),
        (DRAWN, "DrawnChoiceQuestionData has no single answer for a tile."),
        (RIDDLE, "RiddleQuestionData has no single answer for a tile."),
        (WHY, "WhyQuestionData has no single answer for a tile."),
        (STATEMENTS, "StatementsQuestionData has no single answer for a tile."),
    ],
)
def test_tile_answer_errors(data: QuadrilateralsQuestionData, message: str) -> None:
    with pytest.raises(ValueError) as error:
        tile_answer(data)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            GROUPS_NAMED,
            (
                "Maria's Figures",
                (
                    ("1", "Is a quadrilateral"),
                    ("2", "Has all sides congruent"),
                    ("3", "Has more than 4 sides"),
                ),
            ),
        ),
        (
            GROUPS_OCTAGON,
            (
                "Jamal's Figures",
                (
                    ("1", "Has exactly 3 sides"),
                    ("2", "Is a polygon"),
                    ("3", "Has exactly 6 vertices"),
                ),
            ),
        ),
        # the congruent rule in its second wording
        (
            GroupsQuestionData("Priya", RULES, SQUARE, (0, 1), wording=1),
            (
                "Priya's Figures",
                (
                    ("1", "Is a quadrilateral"),
                    ("2", "Has all sides of equal length"),
                    ("3", "Has more than 4 sides"),
                ),
            ),
        ),
    ],
)
def test_groups_table(
    data: GroupsQuestionData, expected: tuple[str, tuple[tuple[str, str], ...]]
) -> None:
    """A groups table: its title, and each group's number and rule."""
    assert groups_table(data) == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        # (statements to circle True or False beside, names to circle, dot grid, explained)
        (
            STATEMENTS,
            False,
            (
                (
                    "Every square is a quadrilateral.",
                    "Every quadrilateral is a rectangle.",
                    "Every rhombus has all sides congruent.",
                    "A trapezoid can have 5 sides.",
                ),
                (),
                None,
                False,
            ),
        ),
        (STATEMENTS, True, ((), (), None, False)),  # the statements are the choices
        (RIDDLE, False, ((), ("triangle", "rhombus", "pentagon", "hexagon"), None, False)),
        (RIDDLE, True, ((), (), None, False)),
        (DRAW, False, ((), (), DotGrid(6, 6), False)),
        (WHY, False, ((), (), None, True)),
        (WHY, True, ((), (), None, False)),
        (BEST, False, ((), (), None, False)),
    ],
)
def test_what_a_written_question_has_the_student_circle_draw_on_or_explain(
    data: QuadrilateralsQuestionData,
    choices: bool,
    expected: tuple[tuple[str, ...], tuple[str, ...], DotGrid | None, bool],
) -> None:
    """A written question's statements to mark, names to circle, dot grid to draw on, and whether
    its answer is a sentence to write."""
    assert (
        statements(data, choices),
        words_to_circle(data, choices),
        dot_grid(data),
        explained(data, choices),
    ) == expected
