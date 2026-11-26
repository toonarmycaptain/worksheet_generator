"""
Tests for the unit fractions question generator.

``test_questions`` scripts ``random``, so each case lists the questions that must be produced.
The names come from ``tests.data``, standing in for the bank, and these functions are replaced:

- ``random.shuffle`` reverses the list, so the question types are dealt from the last ticked,
  and a multiple-choice question's correct option is last.
- ``random.choice`` returns the last item: the last form, figure, representation and style, and
  the largest denominator least used.
- ``random.sample`` takes the first items, so the names are handed out in order.
- ``random.random`` always returns 0.99, so no "one time in n" happens.
- ``random.randrange`` returns the case's story numbers.

``test_questions_meet_the_rules`` runs the generator for real and checks every question against
the rules it promises.
"""

from collections.abc import Sequence
from fractions import Fraction

import pytest

from core.fraction_models.area_models import AreaModel, Circle, RadialPartition, Strip
from core.fraction_models.object_groups import ObjectGroup
from core.question import FreeResponse, MultipleChoice, Question
from core.unit_fractions.data import (
    ALL_CAN,
    ALL_OF_THESE,
    NONE_CAN,
    NONE_OF_THESE,
    OnePartForm,
    OnePartQuestionData,
    QuestionType,
    Representation,
    SharesForm,
    SharesQuestionData,
    StatementForm,
    StatementQuestionData,
    SumForm,
    SumQuestionData,
    UnitFractionsQuestion,
)
from core.unit_fractions.figures import FIGURE_NAMES, FigureKind, figure_kinds, uncut, ways
from core.unit_fractions.generator import (
    TILE_TYPES,
    count_possible_answers,
    generate_unit_fractions_questions,
    unaskable_types,
)
from core.written_numbers import FractionStyle, UnreducedFraction
from tests.data import NAMES
from tests.helpers import (
    choose_last,
    random_always_returns,
    randrange_returns,
    reverse_shuffle,
    sample_first,
)

ONE_PART, CLAIM, STATEMENT, SUM, EQUAL_SHARES = QuestionType
STRIP, GRID, CIRCLE, OTHER, GROUP, NONE = Representation
ALL_TYPES = tuple(QuestionType)
ALL_REPS = tuple(Representation)
DEFAULT = (2, 3, 4, 5, 6, 7, 8)
STACKED = FractionStyle.STACKED
LASTS = (ALL_OF_THESE, NONE_OF_THESE, ALL_CAN, NONE_CAN)


def _f(numerator: int, denominator: int) -> UnreducedFraction:
    """Return a fraction as written."""
    return UnreducedFraction(numerator, denominator, STACKED)


def _equal(parts: int) -> tuple[Fraction, ...]:
    """Return ``parts`` equal sizes."""
    return (Fraction(1, parts),) * parts


def _cut(kind: FigureKind, parts: int, description: str) -> AreaModel:
    """Return a figure cut the way ``description`` describes, its first part shaded."""
    split = next(way.split for way in ways(kind, parts) if way.description == description)
    return AreaModel(split, frozenset({0}))


@pytest.mark.parametrize(
    (
        "count",
        "question_types",
        "representations",
        "denominators",
        "options",
        "stories",
        "expected",
    ),
    [
        (
            # written one part on strips: the last form, divide, on a rectangle, the last figure
            # Strips draw
            2,
            (ONE_PART,),
            (STRIP,),
            (5,),
            {},
            [],
            [
                Question(
                    OnePartQuestionData(
                        AreaModel(uncut(FigureKind.RECTANGLE)),
                        OnePartForm.DIVIDE,
                        _f(1, 5),
                        ("5 columns",),
                    ),
                    FreeResponse(),
                )
            ]
            * 2,
        ),
        (
            # multiple choice has no divide: the last form left, told; the larger denominator
            # first, then the one not yet used
            2,
            (ONE_PART,),
            (CIRCLE,),
            (5, 6),
            {"multiple_choice": True},
            [],
            [
                Question(
                    OnePartQuestionData(
                        AreaModel(RadialPartition(Circle(), _equal(6))), OnePartForm.TOLD, _f(1, 6)
                    ),
                    MultipleChoice((_f(5, 6), _f(1, 3), _f(6, 1), _f(1, 6)), frozenset({3})),
                ),
                Question(
                    OnePartQuestionData(
                        AreaModel(RadialPartition(Circle(), _equal(5))), OnePartForm.TOLD, _f(1, 5)
                    ),
                    MultipleChoice((_f(4, 5), _f(1, 6), _f(5, 1), _f(1, 5)), frozenset({3})),
                ),
            ],
        ),
        (
            # tiles: one part and each part of two rectangles share the unit fractions; the sums
            # come as a pair sharing a denominator, each a story
            4,
            (ONE_PART, SUM, EQUAL_SHARES),
            (STRIP, NONE),
            (2, 3),
            {"distinct_answers": True},
            [9, 9],
            [
                Question(
                    OnePartQuestionData(AreaModel(Strip(_equal(2))), OnePartForm.TOLD, _f(1, 2)),
                    FreeResponse(),
                ),
                Question(
                    SharesQuestionData(
                        SharesForm.PARTS,
                        "rectangle",
                        "Ana",
                        3,
                        (
                            _cut(FigureKind.RECTANGLE, 3, "3 rows"),
                            _cut(FigureKind.RECTANGLE, 3, "3 columns"),
                        ),
                        (),
                        (),
                        (),
                        (),
                        STACKED,
                        _f(1, 3),
                    ),
                    FreeResponse(),
                ),
                Question(
                    SumQuestionData(SumForm.STORY, _f(3, 3), None, 9, "Ben", _f(3, 3)),
                    FreeResponse(),
                ),
                Question(
                    SumQuestionData(SumForm.STORY, _f(2, 3), None, 9, "Cy", _f(2, 3)),
                    FreeResponse(),
                ),
            ],
        ),
    ],
)
def test_questions(
    count: int,
    question_types: Sequence[QuestionType],
    representations: Sequence[Representation],
    denominators: Sequence[int],
    options: dict[str, bool],
    stories: list[int],
    expected: list[UnitFractionsQuestion],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A scripted sheet's questions, each made from the form, denominator and picture chosen."""
    monkeypatch.setattr("core.unit_fractions.generator.NAMES", NAMES)
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
    random_always_returns(monkeypatch, 0.99)
    randrange_returns(monkeypatch, stories)

    assert (
        generate_unit_fractions_questions(
            count, question_types, representations, denominators, **options
        )
        == expected
    )


def _broken_question_rules(
    question: UnitFractionsQuestion,
    representations: Sequence[Representation],
    denominators: Sequence[int],
) -> list[str]:
    """Return the rules a question breaks: its unit fraction is over a denominator asked for, a
    one part picture is in a ticked representation, and a figure is one a ticked one draws."""
    data = question.data
    broken = []
    figures = {FIGURE_NAMES[kind][0] for kind in figure_kinds(representations)}
    match data:
        case OnePartQuestionData():
            if data.answer.denominator not in denominators:
                broken.append(f"{data.answer} isn't over a denominator asked for")
            split = data.picture.split if isinstance(data.picture, AreaModel) else None
            circle = isinstance(split, RadialPartition) and isinstance(split.outline, Circle)
            if data.form is OnePartForm.DIVIDE:
                if isinstance(question.response, MultipleChoice) or not data.ways:
                    broken.append("divide is written, with ways to cut")
                if circle and data.answer.denominator not in (2, 4, 8):
                    broken.append(f"a circle divided into {data.answer.denominator}")
            elif isinstance(data.picture, ObjectGroup) and GROUP not in representations:
                broken.append("a group without Groups ticked")
        case SharesQuestionData():
            if data.form is not SharesForm.PAIR and data.figure not in figures:
                broken.append(f"a {data.figure} that no ticked representation draws")
        case StatementQuestionData() if data.form is StatementForm.MODELS:
            if len(data.pictures) not in (2, 3) or len(data.labels) != len(data.pictures):
                broken.append("models statements show two or three models, each labelled")
            equal = [each.split.equal_parts for each in data.pictures]
            if True not in equal or False not in equal:
                broken.append("models of the same whole are equal and unequal")
    return broken


def _broken_choice_rules(question: UnitFractionsQuestion) -> list[str]:
    """Return the rules a question's choices break: four, one right; a last choice from the
    four words, the right one only when nothing before it is the answer."""
    response = question.response
    if not isinstance(response, MultipleChoice):
        return []
    broken = []
    if len(response.options) != 4 or len(response.correct_indexes) != 1:
        broken.append(f"{len(response.options)} choices, {len(response.correct_indexes)} right")
    last = response.options[-1]
    data = question.data
    words = type(last) is str  # not a choice that's a string enum, such as a comparison
    compare = isinstance(data, SharesQuestionData) and data.form is SharesForm.COMPARE
    if words and last not in LASTS and not compare:
        broken.append(f"a last choice {last!r}")
    if words and last == NONE_OF_THESE and isinstance(data.answer, UnreducedFraction):
        shown = data.answer in response.options[:3]
        if (3 in response.correct_indexes) == shown:
            broken.append("None of these is right exactly when the answer isn't shown")
    return broken


@pytest.mark.parametrize(
    (
        "question_types",
        "representations",
        "denominators",
        "multiple_choice",
        "distinct_answers",
        "count",
    ),
    [
        (ALL_TYPES, ALL_REPS, DEFAULT, False, False, 10),
        (ALL_TYPES, ALL_REPS, DEFAULT, True, False, 10),
        (TILE_TYPES, ALL_REPS, DEFAULT, False, True, 12),
        ((ONE_PART,), (CIRCLE, GROUP), DEFAULT, False, False, 10),
        ((STATEMENT, EQUAL_SHARES), (GRID, OTHER), (3, 4, 6), True, False, 10),
        # tiles whose sums run out: units fill their places
        ((SUM, ONE_PART), (STRIP, NONE), (2, 13), False, True, 3),
        # three sums, but no denominator with three: drawn from the rest
        ((SUM,), (NONE,), (2, 3), False, True, 3),
    ],
)
def test_questions_meet_the_rules(
    question_types: Sequence[QuestionType],
    representations: Sequence[Representation],
    denominators: Sequence[int],
    multiple_choice: bool,
    distinct_answers: bool,
    count: int,
) -> None:
    """
    Over 30 sheets, every question is over the denominators asked for and drawn in a ticked
    representation, a figure to divide is cut exactly, models are two or three, equal and not;
    choices are four, one right, a last choice "None of these" right just when the answer isn't
    shown. With distinct answers, only one part, sums and equal shares are asked, and no two
    answers are the same.
    """
    broken = []
    for _ in range(30):
        questions = generate_unit_fractions_questions(
            count,
            question_types,
            representations,
            denominators,
            styles=tuple(FractionStyle),
            multiple_choice=multiple_choice,
            distinct_answers=distinct_answers,
        )
        for question in questions:
            broken += _broken_question_rules(question, representations, denominators)
            broken += _broken_choice_rules(question)
            if multiple_choice != isinstance(question.response, MultipleChoice):
                broken.append("its response doesn't match the sheet")
        if distinct_answers:
            answers = [question.data.answer for question in questions]
            if len(set(answers)) != len(answers):
                broken.append(f"repeated answers: {answers}")
        if len(questions) != count:
            broken.append(f"{len(questions)} questions, not {count}")
    assert broken == []


@pytest.mark.parametrize(
    ("question_types", "representations", "denominators", "expected"),
    [
        ((ONE_PART,), (STRIP,), DEFAULT, 7),  # 1/2 to 1/8
        ((SUM,), (NONE,), DEFAULT, 28),  # 2 or more of each unit, up to the whole
        ((SUM,), (STRIP,), DEFAULT, 0),  # sums on tiles need No picture
        ((EQUAL_SHARES,), (STRIP,), DEFAULT, 7),
        ((EQUAL_SHARES,), (OTHER,), DEFAULT, 3),  # triangles and hexagons cut two ways: 2, 3, 6
        ((ONE_PART, EQUAL_SHARES), (STRIP,), DEFAULT, 7),  # sharing the unit fractions
        ((ONE_PART, SUM, EQUAL_SHARES), ALL_REPS, DEFAULT, 35),
        ((CLAIM, STATEMENT), ALL_REPS, DEFAULT, 0),  # left out of tiles
        ((ONE_PART,), (GRID,), (5, 7), 0),  # no grid of fifths or sevenths
    ],
)
def test_count_possible_answers(
    question_types: Sequence[QuestionType],
    representations: Sequence[Representation],
    denominators: Sequence[int],
    expected: int,
) -> None:
    """The different answers a tiles sheet can have."""
    assert count_possible_answers(question_types, representations, denominators) == expected


@pytest.mark.parametrize(
    ("question_types", "representations", "denominators", "options", "expected"),
    [
        ((EQUAL_SHARES,), (GROUP, NONE), DEFAULT, {}, [EQUAL_SHARES]),  # no figure drawn
        ((STATEMENT,), (STRIP,), (2,), {}, []),
        ((STATEMENT,), (GROUP,), DEFAULT, {}, [STATEMENT]),  # no group is cut unequally
        ((SUM,), (GROUP,), DEFAULT, {"distinct_answers": True}, [SUM]),  # needs No picture
        ((EQUAL_SHARES,), (CIRCLE,), DEFAULT, {"multiple_choice": True}, []),  # compare
        ((ONE_PART,), (NONE,), DEFAULT, {}, [ONE_PART]),
        ((CLAIM,), (GROUP,), (2,), {}, []),  # right, at least
        ((CLAIM, STATEMENT), (GROUP,), DEFAULT, {"distinct_answers": True}, []),  # left out
    ],
)
def test_unaskable_types(
    question_types: Sequence[QuestionType],
    representations: Sequence[Representation],
    denominators: Sequence[int],
    options: dict[str, bool],
    expected: list[QuestionType],
) -> None:
    """The types no question can be made of with these settings."""
    assert unaskable_types(question_types, representations, denominators, **options) == expected


@pytest.mark.parametrize(
    ("count", "question_types", "representations", "styles", "options", "message"),
    [
        (
            5,
            (),
            ALL_REPS,
            (STACKED,),
            {},
            "A question type, a representation, a denominator and a style are needed.",
        ),
        (
            5,
            (ONE_PART,),
            ALL_REPS,
            (),
            {},
            "A question type, a representation, a denominator and a style are needed.",
        ),
        (
            5,
            (ONE_PART,),
            ALL_REPS,
            (STACKED,),
            {"multiple_choice": True, "distinct_answers": True},
            "Multiple-choice questions have no answers to keep distinct.",
        ),
        (
            5,
            (CLAIM,),
            ALL_REPS,
            (STACKED,),
            {"distinct_answers": True},
            "A self-check tiles sheet asks none of these types: none has one answer.",
        ),
        (
            5,
            (EQUAL_SHARES,),
            (GROUP,),
            (STACKED,),
            {},
            "No question of type equal_shares fits these settings.",
        ),
        (
            20,
            (ONE_PART,),
            (STRIP,),
            (STACKED,),
            {"distinct_answers": True},
            "At most 7 different answers, not 20.",
        ),
    ],
)
def test_generate_unit_fractions_questions_errors(
    count: int,
    question_types: Sequence[QuestionType],
    representations: Sequence[Representation],
    styles: Sequence[FractionStyle],
    options: dict[str, bool],
    message: str,
) -> None:
    with pytest.raises(ValueError) as error:
        generate_unit_fractions_questions(
            count, question_types, representations, DEFAULT, styles=styles, **options
        )
    assert str(error.value) == message
