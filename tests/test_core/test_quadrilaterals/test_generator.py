"""
Tests for the quadrilaterals question generator.

The scripted tests replace these functions, unless a case says otherwise:

- ``random.choice`` returns the last item: the form or best name used least that comes last,
  the last figure of a pool not yet taken, a curved shape for a figure that isn't a
  quadrilateral, and a turn of 345 degrees, mirrored.
- ``random.shuffle`` reverses the list, so types are dealt from the last ticked, figures placed
  with the ones asked about last, and a multiple-choice question's correct option is last.
- ``random.sample`` takes the first items, in order.
- ``random.random`` always returns 0.99, so no "one time in n" happens: no quadrilateral has a
  dent, and a not named question's near miss adds the trapezoid.
- ``random.randrange`` and ``random.randint`` return the case's numbers.

Tests of cut figure questions replace ``random_cut`` and ``random_puzzle`` with stand-ins that
return the case's figures, or ``cut_question`` and ``groups_question`` with stand-ins that
record what they're asked for.

``test_questions_meet_the_rules`` runs the generator for real and checks every question against
the rules it promises.
"""

from collections import Counter
from collections.abc import Sequence
from typing import Any

import pytest

from core.cut_figures.data import CutForm, piece_names
from core.figure_groups.generator import fitted, rule_sets, subject_fits
from core.figures.attributes import FigureName, attributes, figure_name
from core.figures.cuts import (
    CUT_OUTLINES,
    PUZZLE_OUTLINES,
    SQUARE_PUZZLE,
    TRIANGLE_IN_SEVEN,
    TRIANGLE_IN_SIX,
    quadrilateral_sections,
)
from core.figures.flat import (
    Curve,
    CurvedShape,
    CutFigure,
    DotGrid,
    Figure,
    LatticePolygon,
    Pose,
    RegularPolygon,
    ShownFigure,
)
from core.figures.shapes import CURVED_SHAPES, figures_named, polygons_with_sides, resting_pose
from core.figures.traits import Fit, Trait, named_fit
from core.quadrilaterals.data import (
    BEST_NAMES,
    FIVE_NAMES,
    AllNamedQuestionData,
    BestNameQuestionData,
    CountClue,
    CutQuestionData,
    DrawnChoiceQuestionData,
    DrawQuestionData,
    FindForm,
    FindQuestionData,
    GroupClaim,
    GroupNameQuestionData,
    GroupsQuestionData,
    NotNamedQuestionData,
    PieceNames,
    QuadrilateralsQuestion,
    QuadrilateralsQuestionData,
    QuestionType,
    Reason,
    RiddleQuestionData,
    Sections,
    Statement,
    StatementKind,
    StatementsQuestionData,
    WhyQuestionData,
)
from core.quadrilaterals.generator import (
    CURVED,
    GROUP_NAMES,
    GROUP_RULES,
    TILE_TYPES,
    _by_rows,
    _not_quadrilateral,
    _response,
    _Settings,
    all_named_question,
    count_possible_answers,
    find_question,
    generate_quadrilaterals_questions,
    group_name_question,
    groups_question,
    not_named_question,
    riddle_question,
    statements_question,
)
from core.question import FreeResponse, MultipleChoice, Question
from tests.helpers import (
    LAST,
    choice_returns,
    choose_last,
    randint_returns,
    random_always_returns,
    randrange_returns,
    reverse_shuffle,
    sample_first,
)

FIND, BEST_NAME, GROUP_NAME, NOT_NAMED, ALL_NAMED, CUT, GROUPS, DRAW, CLUES = QuestionType
SQUARE, RECTANGLE, RHOMBUS, PARALLELOGRAM, TRAPEZOID, QUADRILATERAL = BEST_NAMES
SQUARES = figures_named(SQUARE)
RECTANGLES = figures_named(RECTANGLE)
RHOMBUSES = figures_named(RHOMBUS)
PARALLELOGRAMS = figures_named(PARALLELOGRAM)
TRAPEZOIDS = figures_named(TRAPEZOID)
# quadrilaterals none of the five names fit, without dents and with
OTHERS = tuple(
    each
    for each in figures_named(QUADRILATERAL)
    if not (isinstance(each, LatticePolygon) and each.dents)
)
DARTS = tuple(each for each in figures_named(QUADRILATERAL) if each not in OTHERS)
TRIANGLES = polygons_with_sides(3)
# triangles with all sides congruent
EQUILATERAL = tuple(
    each for each in figures_named(FigureName.TRIANGLE) if attributes(each).congruent_sides
)


def _unequal(name: FigureName) -> tuple[Figure, ...]:
    """Return the figures called ``name`` whose sides aren't all congruent, in pool order."""
    return tuple(each for each in figures_named(name) if not attributes(each).congruent_sides)


UNEQUAL_TRIANGLES = _unequal(FigureName.TRIANGLE)
UNEQUAL_PENTAGONS = _unequal(FigureName.PENTAGON)
UNEQUAL_HEXAGONS = _unequal(FigureName.HEXAGON)
UNEQUAL_OCTAGONS = _unequal(FigureName.OCTAGON)
TURNED = _Settings(turned=True, most_sides=8, choices=False)
STANDING = _Settings(turned=False, most_sides=8, choices=False)
CHOICES = _Settings(turned=True, most_sides=8, choices=True)
# the answer key's example drawing: a kite with unequal sides and two right angles
KITE = LatticePolygon(((2, 0), (4, 1), (2, 5), (0, 1)))
ALL_CONGRUENT = Trait.EQUAL_SIDES
MORE_THAN_3 = Trait.MORE_SIDES
MORE_THAN_4 = Trait.MORE_THAN_4_SIDES
IS_POLYGON = Trait.POLYGON
IS_QUADRILATERAL = Trait.QUADRILATERAL
SIX = LatticePolygon(((0, 0), (6, 0), (6, 6), (0, 6)))
# puzzles of the 6 by 6 square: a 2 by 6 rectangle, a 4 by 4 square and two triangles
RECTANGLE_SQUARE_CUT = CutFigure(
    SIX,
    (
        ((0, 0), (2, 0), (2, 6), (0, 6)),
        ((2, 0), (6, 0), (6, 4), (2, 4)),
        ((2, 4), (6, 4), (6, 6)),
        ((2, 4), (6, 6), (2, 6)),
    ),
)
# two rectangles and two triangles
TWO_RECTANGLES_CUT = CutFigure(
    SIX,
    (
        ((0, 0), (2, 0), (2, 6), (0, 6)),
        ((2, 0), (6, 0), (6, 2), (2, 2)),
        ((2, 2), (6, 2), (6, 6)),
        ((2, 2), (6, 6), (2, 6)),
    ),
)
# a square, a parallelogram and three triangles
SQUARE_PARALLELOGRAM_CUT = CutFigure(
    SIX,
    (
        ((0, 0), (3, 0), (3, 3), (0, 3)),
        ((0, 3), (3, 3), (6, 6), (3, 6)),
        ((0, 3), (3, 6), (0, 6)),
        ((3, 0), (6, 0), (3, 3)),
        ((6, 0), (6, 6), (3, 3)),
    ),
)
TWO_TRIANGLES_CUT = CutFigure(SIX, (((0, 0), (6, 0), (6, 6)), ((0, 0), (6, 6), (0, 6))))


def _shown(*figures: Figure | CurvedShape) -> tuple[ShownFigure, ...]:
    """Return ``figures`` turned 345 degrees and mirrored, the last pose."""
    return tuple(ShownFigure(each, Pose(345, True)) for each in figures)


def _standing(figure: Figure) -> ShownFigure:
    """Return ``figure`` standing on a side."""
    return ShownFigure(figure, resting_pose(figure))


def _script(monkeypatch: pytest.MonkeyPatch, drawn: list[int]) -> None:
    """Script ``random`` as the module docstring describes, ``randrange`` returning ``drawn``."""
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
    random_always_returns(monkeypatch, 0.99)
    randrange_returns(monkeypatch, drawn)


@pytest.mark.parametrize(
    ("count", "question_types", "options", "drawn", "expected"),
    [
        (
            # written, standing: the best name used least that comes last, "quadrilateral",
            # then trapezoid
            2,
            (BEST_NAME,),
            {"turned": False},
            [0, 1],
            [
                Question(
                    BestNameQuestionData(_standing(OTHERS[-1]), QUADRILATERAL, 0), FreeResponse()
                ),
                Question(
                    BestNameQuestionData(_standing(TRAPEZOIDS[-1]), TRAPEZOID, 1), FreeResponse()
                ),
            ],
        ),
        (
            # multiple choice, dealt from the last ticked: a best name whose wrong names are the
            # first three others; how many, the form that comes last, with 8, the most, found
            # among 8: the only row of four counts that holds it, 5 to 8
            2,
            (FIND, BEST_NAME),
            {"multiple_choice": True},
            [2, 4, 0],
            [
                Question(
                    BestNameQuestionData(_shown(OTHERS[-1])[0], QUADRILATERAL, 2),
                    MultipleChoice((RHOMBUS, RECTANGLE, SQUARE, QUADRILATERAL), frozenset({3})),
                ),
                Question(
                    FindQuestionData(
                        # the six names dealt in turn, a square and a rectangle twice,
                        # shuffled in reverse
                        _shown(
                            RECTANGLES[-2],
                            SQUARES[-2],
                            OTHERS[-1],
                            TRAPEZOIDS[-1],
                            PARALLELOGRAMS[-1],
                            RHOMBUSES[-1],
                            RECTANGLES[-1],
                            SQUARES[-1],
                        ),
                        FindForm.HOW_MANY,
                        (0, 1, 2, 3, 4, 5, 6, 7),
                        4,
                    ),
                    MultipleChoice((7, 6, 5, 8), frozenset({3})),
                ),
            ],
        ),
        (
            # clues, each form in turn from the last: statements, 3 of them true, the first of
            # each kind sorted, about the last name with it; why a square, the last of the five,
            # is one, by the last reason; a riddle with sides not all congruent, the last clue,
            # its answer "quadrilateral", the last such name, with a square and a rhombus
            3,
            (CLUES,),
            {},
            [0, 1, 2],
            [
                Question(
                    StatementsQuestionData(
                        (
                            Statement(StatementKind.CONGRUENT, RECTANGLE),
                            Statement(StatementKind.IS_QUADRILATERAL, SQUARE),
                            Statement(StatementKind.FOUR_VERTICES, SQUARE),
                            Statement(StatementKind.CONGRUENT, SQUARE),
                        ),
                        (1, 2, 3),
                        0,
                    ),
                    FreeResponse(),
                ),
                Question(WhyQuestionData(SQUARE, Reason.FOUR_SIDED_POLYGON, 1), FreeResponse()),
                Question(
                    RiddleQuestionData(
                        CountClue.POLYGON,
                        False,
                        (QUADRILATERAL, SQUARE, RHOMBUS, FigureName.OCTAGON),
                        QUADRILATERAL,
                        2,
                    ),
                    FreeResponse(),
                ),
            ],
        ),
        (
            # statements as multiple choice: one true, three false of the first kinds sorted
            1,
            (CLUES,),
            {"multiple_choice": True},
            [1],
            [
                Question(
                    StatementsQuestionData(
                        (
                            Statement(StatementKind.FIVE_SIDES, SQUARE),
                            Statement(StatementKind.EVERY_QUADRILATERAL, SQUARE),
                            Statement(StatementKind.CONGRUENT, RECTANGLE),
                            Statement(StatementKind.CONGRUENT, SQUARE),
                        ),
                        (3,),
                        1,
                    ),
                    MultipleChoice(
                        (
                            Statement(StatementKind.FIVE_SIDES, SQUARE),
                            Statement(StatementKind.EVERY_QUADRILATERAL, SQUARE),
                            Statement(StatementKind.CONGRUENT, RECTANGLE),
                            Statement(StatementKind.CONGRUENT, SQUARE),
                        ),
                        frozenset({3}),
                    ),
                ),
            ],
        ),
        (
            # written drawings, on the 6 by 6 dot grid, the key's example the kite
            2,
            (DRAW,),
            {},
            [3, 5],
            [
                Question(DrawQuestionData(DotGrid(6, 6), KITE, 3), FreeResponse()),
                Question(DrawQuestionData(DotGrid(6, 6), KITE, 5), FreeResponse()),
            ],
        ),
        (
            # a drawing to choose: the last quadrilateral none of the names fit, among the last
            # trapezoid and the last of the first two of the others, a rhombus and a
            # parallelogram, placed last; drawn by the last name
            1,
            (DRAW,),
            {"multiple_choice": True},
            [4],
            [
                Question(
                    DrawnChoiceQuestionData(
                        "Carla",
                        _shown(PARALLELOGRAMS[-1], RHOMBUSES[-1], TRAPEZOIDS[-1], OTHERS[-1]),
                        3,
                        4,
                    ),
                    MultipleChoice((0, 1, 2, 3), frozenset({3})),
                ),
            ],
        ),
    ],
)
def test_questions(
    count: int,
    question_types: Sequence[QuestionType],
    options: dict[str, bool],
    drawn: list[int],
    expected: list[QuadrilateralsQuestion],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A scripted sheet's questions, each taking the form or answer its type used least."""
    _script(monkeypatch, drawn)
    assert generate_quadrilaterals_questions(count, question_types, **options) == expected


def test_tiles_sheet_gives_a_type_s_place_to_the_next_when_its_answers_run_out(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    With one count left, a tiles sheet asks how many once, then a best name in its place; not
    named, with no single answer, is left out. Names are dealt from the end of the shuffled
    list, square first, and the questions shuffled.
    """
    _script(monkeypatch, [3, 1, 5])
    monkeypatch.setattr("core.quadrilaterals.generator.HOW_MANY_COUNTS", range(1, 2))
    assert generate_quadrilaterals_questions(
        3, (FIND, BEST_NAME, NOT_NAMED), distinct_answers=True
    ) == [
        Question(BestNameQuestionData(_shown(RECTANGLES[-1])[0], RECTANGLE, 5), FreeResponse()),
        Question(BestNameQuestionData(_shown(SQUARES[-1])[0], SQUARE, 1), FreeResponse()),
        Question(
            FindQuestionData(_shown(*CURVED_SHAPES[-7:], SQUARES[-1]), FindForm.HOW_MANY, (7,), 3),
            FreeResponse(),
        ),
    ]


@pytest.mark.parametrize(
    ("form", "drawn_int", "expected"),
    [
        (
            # two of five
            FindForm.TWO,
            [],
            FindQuestionData(
                _shown(*CURVED_SHAPES[-3:], RECTANGLES[-1], SQUARES[-1]), FindForm.TWO, (3, 4), 5
            ),
        ),
        (
            # every one: here 4, the most, so one figure isn't a quadrilateral
            FindForm.EVERY,
            [4],
            FindQuestionData(
                _shown(
                    CURVED_SHAPES[-1],
                    PARALLELOGRAMS[-1],
                    RHOMBUSES[-1],
                    RECTANGLES[-1],
                    SQUARES[-1],
                ),
                FindForm.EVERY,
                (1, 2, 3, 4),
                5,
            ),
        ),
    ],
)
def test_find_question(
    form: FindForm,
    drawn_int: list[int],
    expected: FindQuestionData,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A find question's quadrilaterals take the six names in turn; the other figures are curved
    shapes here, each different."""
    _script(monkeypatch, [5])
    bounds = randint_returns(monkeypatch, drawn_int)
    assert (find_question(form, TURNED), bounds) == (
        expected,
        [(1, 4)] if drawn_int else [],
    )


@pytest.mark.parametrize(
    ("most_sides", "taken", "picks", "expected", "kinds"),
    [
        # a triangle, from every kind: triangles twice, 5 to 8 sides and curved
        (8, set(), [3, LAST], TRIANGLES[-1], [3, 3, 5, 6, 7, 8, CURVED]),
        # 8 sides, regular: random() isn't under the irregular share
        (8, set(), [8, LAST], polygons_with_sides(8)[-1], [3, 3, 5, 6, 7, 8, CURVED]),
        # every pentagon taken: no pentagons offered
        (5, set(polygons_with_sides(5)), [CURVED, LAST], CURVED_SHAPES[-1], [3, 3, CURVED]),
        # the last curved shape taken: the one before it
        (3, {CURVED_SHAPES[-1]}, [CURVED, LAST], CURVED_SHAPES[-2], [3, 3, CURVED]),
    ],
)
def test_not_quadrilateral(
    most_sides: int,
    taken: set[Figure],
    picks: list[object],
    expected: Figure,
    kinds: list[int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A figure that isn't a quadrilateral is of a kind with a figure left, never one taken, and
    joins those taken."""
    random_always_returns(monkeypatch, 0.99)
    offered = choice_returns(monkeypatch, picks)
    settings = _Settings(turned=True, most_sides=most_sides, choices=False)
    figure = _not_quadrilateral(settings, taken)
    assert (figure, offered[0], figure in taken) == (expected, kinds, True)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        # three of a name, each different
        (
            SQUARE,
            GroupNameQuestionData(_shown(SQUARES[-1], SQUARES[-2], SQUARES[-3]), SQUARE, 3),
        ),
        # mixed: one none of the five fits, the last of trapezoid or that, then the first two
        # other names
        (
            QUADRILATERAL,
            GroupNameQuestionData(
                _shown(OTHERS[-1], SQUARES[-1], RECTANGLES[-1]), QUADRILATERAL, 3
            ),
        ),
    ],
)
def test_group_name_question(
    name: FigureName, expected: GroupNameQuestionData, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A group's figures share their best name, or have no narrower name in common."""
    _script(monkeypatch, [3])
    assert group_name_question(name, TURNED) == expected


def test_not_named_question(monkeypatch: pytest.MonkeyPatch) -> None:
    """Three of five none of the names fit, the most; the rest a trapezoid and the first other
    name."""
    _script(monkeypatch, [1])
    assert not_named_question(TURNED) == NotNamedQuestionData(
        _shown(RHOMBUSES[-1], TRAPEZOIDS[-1], OTHERS[-3], OTHERS[-2], OTHERS[-1]), (2, 3, 4), 1
    )


def test_all_named_question(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    The right set has the first four names; each wrong set the first three, with one none of the
    names fit put at the drawn place: in the first wrong set, a dart. Every figure is different,
    and the sets are shuffled in reverse, the right one last.
    """
    _script(monkeypatch, [0, 3, 1, 2])
    assert all_named_question(TURNED) == AllNamedQuestionData(
        (
            _shown(RHOMBUSES[-4], OTHERS[-2], PARALLELOGRAMS[-4], TRAPEZOIDS[-4]),
            _shown(RHOMBUSES[-3], PARALLELOGRAMS[-3], TRAPEZOIDS[-3], OTHERS[-1]),
            _shown(DARTS[-1], RHOMBUSES[-2], PARALLELOGRAMS[-2], TRAPEZOIDS[-2]),
            _shown(RHOMBUSES[-1], PARALLELOGRAMS[-1], TRAPEZOIDS[-1], RECTANGLES[-1]),
        ),
        3,
        2,
    )


FIVE = _shown(*CURVED_SHAPES[:5])  # stand-ins, for a question whose figures' names don't matter
EIGHT = _shown(*CURVED_SHAPES[:8])


@pytest.mark.parametrize(
    ("data", "drawn", "chance", "expected"),
    [
        # two to choose: the figures themselves
        (
            FindQuestionData(FIVE, FindForm.TWO, (1, 3)),
            [],
            0.99,
            MultipleChoice((0, 1, 2, 3, 4), frozenset({1, 3})),
        ),
        # every one: the answer, a near miss adding the last figure left out, and the figures
        # each leaves out
        (
            FindQuestionData(FIVE, FindForm.EVERY, (1, 3)),
            [],
            0.99,
            MultipleChoice(((0, 2), (1, 3, 4), (0, 2, 4), (1, 3)), frozenset({3})),
        ),
        # four of five: no figure is added, so the near miss leaves the last one out
        (
            FindQuestionData(FIVE, FindForm.EVERY, (0, 1, 2, 3)),
            [],
            0.99,
            MultipleChoice(((3, 4), (0, 1, 2), (4,), (0, 1, 2, 3)), frozenset({3})),
        ),
        # one of five: none is left out, so the near miss adds one
        (
            FindQuestionData(FIVE, FindForm.EVERY, (2,)),
            [],
            0.99,
            MultipleChoice(((0, 1, 3), (2, 4), (0, 1, 3, 4), (2,)), frozenset({3})),
        ),
        # how many: four counts in a row, the second of the four rows that hold it, 1 to 4
        # first, so the right one third
        (
            FindQuestionData(EIGHT, FindForm.HOW_MANY, (0, 2, 4, 6)),
            [1],
            0.99,
            MultipleChoice((5, 3, 2, 4), frozenset({3})),
        ),
        # near 0: only two rows hold it, 0 to 3 first
        (
            FindQuestionData(EIGHT, FindForm.HOW_MANY, (5,)),
            [0],
            0.99,
            MultipleChoice((3, 2, 0, 1), frozenset({3})),
        ),
        # the first three other names
        (
            BestNameQuestionData(_shown(SQUARES[0])[0], SQUARE),
            [],
            0.99,
            MultipleChoice((PARALLELOGRAM, RHOMBUS, RECTANGLE, SQUARE), frozenset({3})),
        ),
        # a mixed group: the figures' own names first, then another; a cut figure has none
        (
            GroupNameQuestionData(
                _shown(SQUARES[0], TRAPEZOIDS[0], OTHERS[0], TRIANGLE_IN_SEVEN), QUADRILATERAL
            ),
            [],
            0.99,
            MultipleChoice((PARALLELOGRAM, SQUARE, TRAPEZOID, QUADRILATERAL), frozenset({3})),
        ),
        # a group sharing a name: other names
        (
            GroupNameQuestionData(_shown(*RECTANGLES[:3]), RECTANGLE),
            [],
            0.99,
            MultipleChoice((PARALLELOGRAM, TRAPEZOID, QUADRILATERAL, RECTANGLE), frozenset({3})),
        ),
        # not named: the near miss adds the trapezoid
        (
            NotNamedQuestionData(
                _shown(RHOMBUSES[0], TRAPEZOIDS[0], OTHERS[0], OTHERS[1], OTHERS[2]), (2, 3, 4)
            ),
            [],
            0.99,
            MultipleChoice(((0,), (1, 2, 3, 4), (0, 1), (2, 3, 4)), frozenset({3})),
        ),
        # or, half the time with two or more to find, leaves the last one out
        (
            NotNamedQuestionData(
                _shown(OTHERS[0], TRAPEZOIDS[0], RHOMBUSES[0], SQUARES[0], OTHERS[1]), (0, 4)
            ),
            [],
            0.0,
            MultipleChoice(((1, 2, 3, 4), (0,), (1, 2, 3), (0, 4)), frozenset({3})),
        ),
        # the sets themselves
        (
            AllNamedQuestionData((FIVE[:4],) * 4, 2),
            [],
            0.99,
            MultipleChoice((0, 1, 2, 3), frozenset({2})),
        ),
        # which sections: a quadrilateral swapped for the hexagon, the most sides; the hexagon
        # and the pentagon, the most sides and no quadrilateral; two triangles
        (
            CutQuestionData(ShownFigure(TRIANGLE_IN_SEVEN), CutForm.WHICH, (4, 5)),
            [],
            0.99,
            MultipleChoice(
                (Sections((2, 6)), Sections((1, 3)), Sections((1, 5)), Sections((4, 5))),
                frozenset({3}),
            ),
        ),
        # how many sections: four counts in a row, the third of the rows that hold it, 0 to 3
        # first, so the right one second
        (
            CutQuestionData(ShownFigure(TRIANGLE_IN_SIX), CutForm.HOW_MANY, (2, 3, 4)),
            [2],
            0.99,
            MultipleChoice((5, 4, 2, 3), frozenset({3})),
        ),
        # a puzzle's names: the parallelogram called a triangle, as the other pieces are; the
        # square called a rhombus; the parallelogram called a trapezoid and the square a triangle
        (
            CutQuestionData(ShownFigure(SQUARE_PUZZLE), CutForm.NAMES, (4, 6)),
            [],
            0.99,
            MultipleChoice(
                (
                    PieceNames((TRAPEZOID, FigureName.TRIANGLE)),
                    PieceNames((RHOMBUS, PARALLELOGRAM)),
                    PieceNames((SQUARE, FigureName.TRIANGLE)),
                    PieceNames((SQUARE, PARALLELOGRAM)),
                ),
                frozenset({3}),
            ),
        ),
        # a name two pieces share is changed for both, so it's in two choices, not three
        (
            CutQuestionData(ShownFigure(TWO_RECTANGLES_CUT), CutForm.NAMES, (0, 1)),
            [],
            0.99,
            MultipleChoice(
                (
                    PieceNames((SQUARE, FigureName.TRIANGLE)),
                    PieceNames((SQUARE, SQUARE)),
                    PieceNames((RECTANGLE, FigureName.TRIANGLE)),
                    PieceNames((RECTANGLE, RECTANGLE)),
                ),
                frozenset({3}),
            ),
        ),
        # groups, every false statement dealt all three groups: only a rhombus, beyond argument
        # on its two groups, can claim them, so the next names left, a circle and an octagon,
        # are each wrong about the last group they can be
        (
            GroupsQuestionData(
                "Maria", (IS_QUADRILATERAL, ALL_CONGRUENT, MORE_THAN_4), SQUARE, (0, 1)
            ),
            [],
            0.99,
            MultipleChoice(
                (
                    GroupClaim(FigureName.OCTAGON, (0, 2)),
                    GroupClaim(FigureName.CIRCLE, (2,)),
                    GroupClaim(RHOMBUS, (0, 1, 2)),
                    GroupClaim(SQUARE, (0, 1)),
                ),
                frozenset({3}),
            ),
        ),
        # a group a name fits only sometimes is claimed every time, and never the one flipped
        (
            GroupsQuestionData(
                "Maria", (IS_QUADRILATERAL, ALL_CONGRUENT, MORE_THAN_4), SQUARE, (0, 1)
            ),
            [],
            0.0,
            MultipleChoice(
                (
                    GroupClaim(FigureName.OCTAGON, (0, 1, 2)),
                    GroupClaim(FigureName.CIRCLE, (1, 2)),
                    GroupClaim(RHOMBUS, (0, 1, 2)),
                    GroupClaim(SQUARE, (0, 1)),
                ),
                frozenset({3}),
            ),
        ),
        # about the figures shown, each claiming a group more than it has, or all three fewer
        # one: a drawn rectangle's sides aren't all congruent, a regular hexagon's are (two
        # groups, so all three claimed), and a circle's never are
        (
            GroupsQuestionData(
                "Maria",
                (IS_QUADRILATERAL, ALL_CONGRUENT, MORE_THAN_4),
                0,
                (0, 1),
                _shown(
                    SQUARES[-1],
                    RECTANGLES[-1],
                    RegularPolygon(6, 3),
                    CurvedShape(Curve.CIRCLE, 3),
                ),
            ),
            [],
            0.99,
            MultipleChoice(
                (
                    GroupClaim(3, (2,)),
                    GroupClaim(2, (0, 1, 2)),
                    GroupClaim(1, (0, 2)),
                    GroupClaim(0, (0, 1)),
                ),
                frozenset({3}),
            ),
        ),
        # the drawings themselves
        (
            DrawnChoiceQuestionData("Ana", FIVE[:4], 2),
            [],
            0.99,
            MultipleChoice((0, 1, 2, 3), frozenset({2})),
        ),
        # the riddle's names, in their order
        (
            RiddleQuestionData(
                CountClue.SIDES,
                True,
                (FigureName.TRIANGLE, RHOMBUS, FigureName.PENTAGON, FigureName.HEXAGON),
                RHOMBUS,
            ),
            [],
            0.99,
            MultipleChoice(
                (FigureName.TRIANGLE, RHOMBUS, FigureName.PENTAGON, FigureName.HEXAGON),
                frozenset({1}),
            ),
        ),
        # why: true but not why (a square's congruent sides), the reason's twin, the last other
        (
            WhyQuestionData(SQUARE, Reason.FOUR_SIDES),
            [],
            0.99,
            MultipleChoice(
                (Reason.FIVE_VERTICES, Reason.THREE_SIDES, Reason.CONGRUENT, Reason.FOUR_SIDES),
                frozenset({3}),
            ),
        ),
        (
            WhyQuestionData(TRAPEZOID, Reason.FOUR_SIDED_POLYGON),
            [],
            0.99,
            MultipleChoice(
                (
                    Reason.FIVE_VERTICES,
                    Reason.FIVE_SIDED_POLYGON,
                    Reason.POLYGON,
                    Reason.FOUR_SIDED_POLYGON,
                ),
                frozenset({3}),
            ),
        ),
        # the statements themselves
        (
            StatementsQuestionData(
                (
                    Statement(StatementKind.NOT_QUADRILATERAL, SQUARE),
                    Statement(StatementKind.FOUR_VERTICES, RHOMBUS),
                    Statement(StatementKind.FIVE_SIDES, TRAPEZOID),
                    Statement(StatementKind.EVERY_QUADRILATERAL, RECTANGLE),
                ),
                (1,),
            ),
            [],
            0.99,
            MultipleChoice(
                (
                    Statement(StatementKind.NOT_QUADRILATERAL, SQUARE),
                    Statement(StatementKind.FOUR_VERTICES, RHOMBUS),
                    Statement(StatementKind.FIVE_SIDES, TRAPEZOID),
                    Statement(StatementKind.EVERY_QUADRILATERAL, RECTANGLE),
                ),
                frozenset({1}),
            ),
        ),
    ],
)
def test_response(
    data: QuadrilateralsQuestionData,
    drawn: list[int],
    chance: float,
    expected: MultipleChoice[object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A question's lettered choices: the right one and the usual mistakes, every figure in two
    lists of figures."""
    _script(monkeypatch, drawn)
    random_always_returns(monkeypatch, chance)
    assert _response(data) == expected


def _figure(shown: ShownFigure) -> Figure:
    """Return the figure shown: never a cut figure, but for a cut figure question's own."""
    assert not isinstance(shown.figure, CutFigure)
    return shown.figure


def _could_be(name: FigureName, congruent: bool | None) -> bool:
    """Whether a riddle about a shape with 4 sides, its sides all congruent, not all, or not
    told, could be about a shape called ``name``."""
    four_sides = named_fit(name, Trait.SIDES_4) is Fit.ALWAYS
    if not four_sides or congruent is None:
        return four_sides
    always = named_fit(name, ALL_CONGRUENT) is Fit.ALWAYS
    return always if congruent else not always


def _broken_cut_rules(data: CutQuestionData, turned: bool) -> list[str]:
    """Return the rules a cut figure question breaks: 5 to 7 sections, the quadrilaterals its
    answer holds, 2 or 3 of them but for how many, which may have any count, a puzzle's outline
    for a names question, and a quarter turn only when turned."""
    cut = data.figure.figure
    assert isinstance(cut, CutFigure)
    broken = []
    found = quadrilateral_sections(cut)
    counts = range(len(cut.sections) + 1) if data.form is CutForm.HOW_MANY else (2, 3)
    if found != data.answer or len(found) not in counts or len(cut.sections) not in (5, 6, 7):
        broken.append(f"{data.answer} of {len(cut.sections)} sections, quadrilaterals {found}")
    outlines = (
        (*PUZZLE_OUTLINES, SQUARE_PUZZLE.outline) if data.form is CutForm.NAMES else CUT_OUTLINES
    )
    if cut.outline not in outlines:
        broken.append(f"a {data.form} question cuts {cut.outline}")
    pose = data.figure.pose
    if (pose.turn not in (0, 90, 180, 270)) if turned else pose != Pose():
        broken.append(f"a cut figure posed {pose}")
    return broken


def _broken_rules(data: QuadrilateralsQuestionData, turned: bool) -> list[str]:
    """Return the rules a question breaks: no figure twice, each standing on a side unless
    turned, and its answer true of its figures, its rules, statements or names."""
    if isinstance(data, CutQuestionData):
        return _broken_cut_rules(data, turned)
    broken = []
    match data:
        case AllNamedQuestionData():
            shown = [each for figures in data.sets for each in figures]
        case BestNameQuestionData():
            shown = [data.figure]
        case (
            DrawQuestionData() | RiddleQuestionData() | WhyQuestionData() | StatementsQuestionData()
        ):
            shown = []
        case _:
            shown = list(data.figures)
    figures = [_figure(each) for each in shown]
    if len(set(figures)) != len(figures):
        broken.append("a figure shown twice")
    if not turned and any(each.pose != resting_pose(_figure(each)) for each in shown):
        broken.append("a figure not standing on a side")
    names = [figure_name(each) for each in figures]
    match data:
        case FindQuestionData():
            found = tuple(index for index, name in enumerate(names) if name in BEST_NAMES)
            if found != data.answer:
                broken.append(f"found {data.answer}, quadrilaterals at {found}")
        case BestNameQuestionData() if names[0] is not data.answer:
            broken.append(f"best name {data.answer} for a {names[0]}")
        case GroupNameQuestionData() if data.answer is QUADRILATERAL:
            if len(set(names)) != 3 or not {TRAPEZOID, QUADRILATERAL} & set(names):
                broken.append(f"a mixed group of {names}")
        case GroupNameQuestionData() if set(names) != {data.answer}:
            broken.append(f"a group of {names} called {data.answer}")
        case NotNamedQuestionData():
            unnamed = tuple(index for index, name in enumerate(names) if name is QUADRILATERAL)
            if unnamed != data.answer or TRAPEZOID not in names:
                broken.append(f"not named {data.answer} of {names}")
        case AllNamedQuestionData():
            counts = [
                sum(figure_name(_figure(each)) is QUADRILATERAL for each in figures)
                for figures in data.sets
            ]
            if counts != [int(index != data.answer) for index in range(len(data.sets))]:
                broken.append(f"set {data.answer} right, unnamed {counts}")
        case GroupsQuestionData():
            if fitted(subject_fits(data, data.subject)) != data.answer:
                broken.append(f"groups {data.answer} for {data.subject} in {data.rules}")
            if set(data.rules) not in [set(each) for each in rule_sets(GROUP_RULES, GROUP_NAMES)]:
                broken.append(f"twin rules {data.rules}")
        case DrawnChoiceQuestionData():
            others = [name for index, name in enumerate(names) if index != data.answer]
            if (
                names[data.answer] is not QUADRILATERAL
                or TRAPEZOID not in others
                or not set(others) <= set(FIVE_NAMES)
            ):
                broken.append(f"drawing {data.answer} of {names}")
        case RiddleQuestionData():
            fitting = [name for name in data.names if _could_be(name, data.congruent)]
            if fitting != [data.answer]:
                broken.append(f"riddle {data.answer}, {fitting} fit")
        case WhyQuestionData():
            if data.answer not in (Reason.FOUR_SIDES, Reason.FOUR_SIDED_POLYGON):
                broken.append(f"why: {data.answer}")
        case StatementsQuestionData():
            true = tuple(index for index, each in enumerate(data.statements) if each.true)
            kinds = [(each.true, each.kind) for each in data.statements]
            if true != data.answer or len(kinds) != 4 or len(set(kinds)) != 4:
                broken.append(f"statements {data.statements}, answer {data.answer}")
    return broken


def _wrong_claim_is_false(data: GroupsQuestionData, claim: object) -> bool:
    """Whether ``claim`` is false whichever figure of its subject's name is pictured: wrong
    about a group whose rule it always or never fits."""
    assert isinstance(claim, GroupClaim)
    fits = subject_fits(data, claim.subject)
    return any(
        (each is Fit.ALWAYS) != (index in claim.groups)
        for index, each in enumerate(fits)
        if each is not Fit.SOMETIMES
    )


def _broken_choice_rules(question: QuadrilateralsQuestion) -> list[str]:
    """Return the rules a question's choices break: two right of five figures, or one right of
    four, all different; lists of figures each holding every figure twice; counts in a row;
    the right one the answer, and each wrong statement about groups false."""
    response = question.response
    if not isinstance(response, MultipleChoice):
        return []
    data = question.data
    right = 2 if isinstance(data, FindQuestionData) and data.form is FindForm.TWO else 1
    options = response.options
    if len(response.correct_indexes) != right or len(options) != (5 if right == 2 else 4):
        return [f"{len(options)} choices, {len(response.correct_indexes)} right"]
    if len(set(options)) != len(options):
        return [f"repeated choices {options}"]
    lists = [each for each in options if isinstance(each, tuple)]
    if lists and set(Counter(index for each in lists for index in each).values()) != {2}:
        return [f"lists {lists}"]
    counts = sorted(each for each in options if isinstance(each, int))
    if len(counts) == 4 and counts != list(range(counts[0], counts[0] + 4)):
        return [f"counts {counts}"]
    (correct,) = [options[index] for index in response.correct_indexes] if right == 1 else [None]
    wrong = [each for index, each in enumerate(options) if index not in response.correct_indexes]
    match data:
        case CutQuestionData() if data.form is CutForm.WHICH:
            if correct != Sections(data.answer) or any(
                not isinstance(each, Sections) or len(each.positions) != len(data.answer)
                for each in wrong
            ):
                return [f"sections {options} for {data.answer}"]
        case CutQuestionData() if data.form is CutForm.NAMES:
            if correct != piece_names(data):
                return [f"names {correct} for {piece_names(data)}"]
        case GroupsQuestionData():
            if correct != GroupClaim(data.subject, data.answer) or not all(
                _wrong_claim_is_false(data, each) for each in wrong
            ):
                return [f"claims {options} for {data.subject} in {data.answer}"]
        case RiddleQuestionData() if correct is not data.answer:
            return [f"riddle {correct} for {data.answer}"]
        case StatementsQuestionData():
            if not all(isinstance(each, Statement) and not each.true for each in wrong):
                return [f"statements {options}"]
    return []


def _distinct(data: QuadrilateralsQuestionData) -> object:
    """Return a tiles question's answer as its tile shows it: a count of figures or sections,
    a name or groups."""
    if isinstance(data, FindQuestionData | CutQuestionData):
        return len(data.answer)
    return data.answer


@pytest.mark.parametrize(
    ("question_types", "options", "count"),
    [
        (tuple(QuestionType), {}, 10),
        (tuple(QuestionType), {"multiple_choice": True}, 10),
        (tuple(QuestionType), {"turned": False}, 10),
        ((FIND, NOT_NAMED, ALL_NAMED), {"multiple_choice": True, "most_sides": 12}, 10),
        ((CUT, GROUPS, DRAW, CLUES), {}, 8),
        ((CUT, GROUPS, DRAW, CLUES), {"multiple_choice": True, "turned": False}, 8),
        (TILE_TYPES, {"distinct_answers": True}, 12),
        ((BEST_NAME, GROUP_NAME), {"distinct_answers": True, "turned": False}, 6),
        ((CUT, GROUPS), {"distinct_answers": True}, 9),
    ],
)
def test_questions_meet_the_rules(
    question_types: Sequence[QuestionType], options: dict[str, Any], count: int
) -> None:
    """
    Over 30 sheets, no question shows a figure twice, figures stand on a side unless turned,
    cut figures take a quarter turn or none, every answer is true of the figures, rules,
    statements or names; choices are two right of five figures or one of four, all different,
    lists of figures hold each figure twice, counts come in a row, and every wrong statement
    about groups is false. With distinct answers, no two answers are the same.
    """
    turned = options.get("turned", True)
    broken = []
    for _ in range(30):
        questions = generate_quadrilaterals_questions(count, question_types, **options)
        for question in questions:
            broken += _broken_rules(question.data, turned)
            broken += _broken_choice_rules(question)
        if options.get("distinct_answers"):
            answers = [_distinct(each.data) for each in questions]
            if len(set(answers)) != len(answers):
                broken.append(f"repeated answers: {answers}")
        if len(questions) != count:
            broken.append(f"{len(questions)} questions, not {count}")
    assert broken == []


@pytest.mark.parametrize(
    ("question_types", "expected"),
    [
        ((FIND,), 9),  # 0 to 8 quadrilaterals
        ((BEST_NAME,), 6),  # the six best names
        ((BEST_NAME, GROUP_NAME), 6),  # sharing them
        ((FIND, GROUP_NAME), 15),
        ((NOT_NAMED, ALL_NAMED), 0),  # no single answer
        ((CUT,), 2),  # 2 or 3 quadrilaterals in a cut figure
        ((FIND, CUT), 9),  # among find's counts
        ((GROUPS,), 7),  # one, two or all three of the groups
        ((BEST_NAME, CUT, GROUPS), 15),
        ((DRAW, CLUES), 0),
    ],
)
def test_count_possible_answers(question_types: Sequence[QuestionType], expected: int) -> None:
    """The different answers a tiles sheet can have."""
    assert count_possible_answers(question_types) == expected


@pytest.mark.parametrize(
    ("count", "question_types", "options", "message"),
    [
        (5, (), {}, "A question type is needed."),
        (5, (FIND,), {"most_sides": 2}, "A figure has 3 to 12 sides at most, not 2."),
        (5, (FIND,), {"most_sides": 13}, "A figure has 3 to 12 sides at most, not 13."),
        (
            5,
            (FIND,),
            {"multiple_choice": True, "distinct_answers": True},
            "Multiple-choice questions have no answers to keep distinct.",
        ),
        (
            5,
            (NOT_NAMED, ALL_NAMED),
            {"distinct_answers": True},
            "A self-check tiles sheet asks none of these types: none has one answer.",
        ),
        (
            7,
            (BEST_NAME, NOT_NAMED),
            {"distinct_answers": True},
            "These types have 6 different answers, not 7.",
        ),
        (
            5,
            (DRAW, CLUES),
            {"distinct_answers": True},
            "A self-check tiles sheet asks none of these types: none has one answer.",
        ),
        (
            3,
            (CUT, DRAW),
            {"distinct_answers": True},
            "These types have 2 different answers, not 3.",
        ),
    ],
)
def test_generate_quadrilaterals_questions_errors(
    count: int, question_types: Sequence[QuestionType], options: dict[str, Any], message: str
) -> None:
    with pytest.raises(ValueError) as error:
        generate_quadrilaterals_questions(count, question_types, **options)
    assert str(error.value) == message


def test_draw_example_is_a_quadrilateral_none_of_the_five_names_fit() -> None:
    """The answer key's example drawing is a quadrilateral that is no square, rectangle, rhombus,
    parallelogram or trapezoid."""
    assert figure_name(KITE) is QUADRILATERAL


@pytest.mark.parametrize(
    ("chance", "expected"),
    [
        (
            # the names asked first, aimed at the last pair, then the next last
            0.99,
            [
                (CutForm.NAMES, (), {"names": (PARALLELOGRAM, TRAPEZOID)}),
                (CutForm.HOW_MANY, (), {}),
                (CutForm.WHICH, (), {}),
                (CutForm.NAMES, (), {"names": (RECTANGLE, TRAPEZOID)}),
                (CutForm.HOW_MANY, (), {}),
            ],
        ),
        (
            # every time, a square and a parallelogram among triangles: no pair dealt
            0.1,
            [
                (
                    CutForm.NAMES,
                    (),
                    {"counts": (2,), "names": (SQUARE, PARALLELOGRAM), "only_triangles": True},
                ),
                (CutForm.HOW_MANY, (), {}),
                (CutForm.WHICH, (), {}),
                (
                    CutForm.NAMES,
                    (),
                    {"counts": (2,), "names": (SQUARE, PARALLELOGRAM), "only_triangles": True},
                ),
                (CutForm.HOW_MANY, (), {}),
            ],
        ),
    ],
)
def test_cut_questions_take_each_form_and_names_in_turn(
    chance: float,
    expected: list[tuple[CutForm, tuple[object, ...], dict[str, object]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Five cut figure questions take each form in turn; a names question shows a square and a
    parallelogram among triangles when ``random.random`` falls under 0.2, else aims at the pair
    of names used least.

    - ``random.choice`` returns the last item: the form or pair used least that comes last.
    - ``random.random`` always returns the case's chance.
    - ``cut_question`` records the form and what else it's given besides whether to turn.
    """
    calls = []

    def recorded(form: CutForm, turned: bool, *args: object, **kwargs: object) -> object:
        calls.append((form, args, kwargs))
        return CutQuestionData(ShownFigure(SQUARE_PUZZLE), form, (4, 6))

    _script(monkeypatch, [])
    random_always_returns(monkeypatch, chance)
    monkeypatch.setattr("core.quadrilaterals.generator.cut_question", recorded)
    generate_quadrilaterals_questions(5, (CUT,))
    assert calls == expected


@pytest.mark.parametrize(
    ("shown", "expected"),
    [
        (8, (0, 1, 1, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 6, 6, 6, 7, 7, 8)),
        (5, (0, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 5)),
        # one row of four: each count once
        (3, (0, 1, 2, 3)),
    ],
)
def test_by_rows_takes_each_count_as_often_as_the_rows_of_four_that_hold_it(
    shown: int, expected: tuple[int, ...]
) -> None:
    """Each count from 0 to ``shown`` comes as often as the rows of four counts in that range
    holding it."""
    assert _by_rows(shown) == expected


@pytest.mark.parametrize(
    ("groups", "drawn", "settings", "expected"),
    [
        (
            # of the last rule set, more than 4 sides, a polygon, a quadrilateral, a triangle
            # fits only one; the rule it fits placed second
            (1,),
            False,
            TURNED,
            GroupsQuestionData(
                "Carla",
                (MORE_THAN_4, IS_POLYGON, IS_QUADRILATERAL),
                FigureName.TRIANGLE,
                (1,),
                wording=4,
            ),
        ),
        (
            (0,),
            False,
            TURNED,
            GroupsQuestionData(
                "Carla",
                (IS_POLYGON, MORE_THAN_4, IS_QUADRILATERAL),
                FigureName.TRIANGLE,
                (0,),
                wording=4,
            ),
        ),
        (
            # a trapezoid, the last of the names in the last set it fits all of
            (0, 1, 2),
            False,
            TURNED,
            GroupsQuestionData(
                "Carla",
                (MORE_THAN_3, IS_POLYGON, IS_QUADRILATERAL),
                TRAPEZOID,
                (0, 1, 2),
                wording=4,
            ),
        ),
        (
            # written, the last triangle with sides not all congruent (a kind that sorts after
            # the congruent one), shown alone
            (1,),
            True,
            TURNED,
            GroupsQuestionData(
                "Carla",
                (MORE_THAN_4, IS_POLYGON, IS_QUADRILATERAL),
                0,
                (1,),
                _shown(UNEQUAL_TRIANGLES[-1]),
                4,
            ),
        ),
        (
            # as multiple choice, every false statement dealt all three groups, so each other
            # figure fits two of the rules: the last octagon, hexagon and pentagon with sides not
            # all congruent, the last names that do, placed first
            (1,),
            True,
            CHOICES,
            GroupsQuestionData(
                "Carla",
                (MORE_THAN_4, IS_POLYGON, IS_QUADRILATERAL),
                3,
                (1,),
                _shown(
                    UNEQUAL_PENTAGONS[-1],
                    UNEQUAL_HEXAGONS[-1],
                    UNEQUAL_OCTAGONS[-1],
                    UNEQUAL_TRIANGLES[-1],
                ),
                4,
            ),
        ),
    ],
)
def test_groups_question(
    groups: tuple[int, ...],
    drawn: bool,
    settings: _Settings,
    expected: GroupsQuestionData,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A groups question is about the last figure that fits exactly ``groups``' rules of a set
    with no twins, known by its name or drawn, its rules placed so its answer is ``groups``; as
    multiple choice, each other figure has as many of the rules as the count of groups dealt to
    its false statement needs.

    - ``random.choice`` returns the last item, so ``claim_sizes`` deals all three groups each
      time.
    """
    _script(monkeypatch, [4])
    assert groups_question(groups, drawn, settings) == expected


@pytest.mark.parametrize(
    ("congruent", "expected"),
    [
        (
            # any best name, the last, among shapes without 4 sides
            None,
            RiddleQuestionData(
                CountClue.POLYGON,
                None,
                (QUADRILATERAL, FigureName.TRIANGLE, FigureName.PENTAGON, FigureName.HEXAGON),
                QUADRILATERAL,
                5,
            ),
        ),
        (
            # a rhombus, the last with all sides congruent
            True,
            RiddleQuestionData(
                CountClue.POLYGON,
                True,
                (RHOMBUS, FigureName.TRIANGLE, FigureName.PENTAGON, FigureName.HEXAGON),
                RHOMBUS,
                5,
            ),
        ),
        (
            # with a square and a rhombus, whose sides always are
            False,
            RiddleQuestionData(
                CountClue.POLYGON,
                False,
                (QUADRILATERAL, SQUARE, RHOMBUS, FigureName.OCTAGON),
                QUADRILATERAL,
                5,
            ),
        ),
    ],
)
def test_riddle_question(
    congruent: bool | None, expected: RiddleQuestionData, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A riddle's names: the one shape that fits, the last, and shapes that don't."""
    _script(monkeypatch, [5])
    assert riddle_question(congruent) == expected


def test_statements_question_has_one_to_three_true_written(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Written, the true statements number 1, 2 or 3, two as often as either.

    - ``random.choice`` records the counts offered and returns the last of each call.
    """
    offered = choice_returns(monkeypatch, [LAST] * 5)
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
    randrange_returns(monkeypatch, [0])
    statements_question(False)
    assert offered[0] == (1, 2, 2, 3)


def test_response_errors() -> None:
    with pytest.raises(ValueError) as error:
        _response(DrawQuestionData(DotGrid(6, 6), KITE))
    assert str(error.value) == "A drawing question has no choices: choosing a drawing is its own."


@pytest.mark.parametrize(
    ("count", "question_types", "expected"),
    [
        (
            # a cut figure's 2, then 3; groups dealt from the first, each about a name
            5,
            (CUT, GROUPS),
            [
                ("cut", CutForm.HOW_MANY, (2,)),
                ("groups", (0,), False),
                ("cut", CutForm.HOW_MANY, (3,)),
                ("groups", (1,), False),
                # no count left for a cut figure: groups in its place
                ("groups", (2,), False),
            ],
        ),
        (
            # counts shared with find: the cut figure takes 2, then 3, and with neither left,
            # find takes its place
            6,
            (FIND, CUT),
            [
                ("find", FindForm.HOW_MANY, 0),
                ("cut", CutForm.HOW_MANY, (2,)),
                ("find", FindForm.HOW_MANY, 1),
                ("cut", CutForm.HOW_MANY, (3,)),
                ("find", FindForm.HOW_MANY, 4),
                ("find", FindForm.HOW_MANY, 5),
            ],
        ),
    ],
)
def test_tiles_sheet_shares_counts_and_groups(
    count: int,
    question_types: Sequence[QuestionType],
    expected: list[tuple[object, ...]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    A tiles sheet's cut figure questions ask how many, each count once, shared with find
    questions; groups questions take each set of groups once.

    - ``random.shuffle`` reverses the lists, so counts and groups are dealt from the first.
    - ``random.random`` always returns 0.99: groups about a name.
    - ``find_question``, ``cut_question`` and ``groups_question`` record what they're asked for.
    """
    calls: list[tuple[object, ...]] = []
    stand_in = WhyQuestionData(SQUARE)

    def find(form: FindForm, settings: _Settings, quadrilaterals: int) -> WhyQuestionData:
        calls.append(("find", form, quadrilaterals))
        return stand_in

    def cut(form: CutForm, turned: bool, counts: object) -> WhyQuestionData:
        calls.append(("cut", form, counts))
        return stand_in

    def groups(answer: tuple[int, ...], drawn: bool, settings: _Settings) -> WhyQuestionData:
        calls.append(("groups", answer, drawn))
        return stand_in

    _script(monkeypatch, [])
    monkeypatch.setattr("core.quadrilaterals.generator.find_question", find)
    monkeypatch.setattr("core.quadrilaterals.generator.cut_question", cut)
    monkeypatch.setattr("core.quadrilaterals.generator.groups_question", groups)
    generate_quadrilaterals_questions(count, question_types, distinct_answers=True)
    assert calls == expected
