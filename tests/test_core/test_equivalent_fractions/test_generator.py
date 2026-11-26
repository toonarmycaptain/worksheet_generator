"""
Tests for the equivalent fractions question generator.

``test_questions`` scripts ``random``, so each case lists the questions that must be produced.
The names come from ``tests.data``, standing in for the bank, and these functions are replaced:

- ``random.shuffle`` reverses the list, so the question types are dealt from the last ticked, and
  a multiple-choice question's correct option is last, its wrong options in reverse.
- ``random.choice`` returns the last item: the last representation that shows a pair, often a
  number line or No picture; the largest value not yet used and its last pair; the second
  fraction first; the last form, story, unit, letter and style.
- ``random.sample`` takes the first items, so the names are handed out in order.
- ``random.randint`` returns its lowest number, so one fraction of five to circle is right.
- ``random.random`` always returns the case's number: 0.0 makes every "one time in n" happen (a
  pair of wholes, a pictured given fraction, wholes drawn to scale, a story with a claim, two
  fractions that aren't equivalent, "All of these" right, the all/none pair on tiles), and 0.99
  none of them.

``test_questions_meet_the_rules`` runs the generator for real and checks every question against
the rules it promises.
"""

from collections.abc import Sequence
from fractions import Fraction

import pytest

from core.drawn_objects import DrawnObject
from core.equivalent_fractions.data import (
    ALL_OF_THESE,
    NONE_OF_THESE,
    Claim,
    EquivalentFractionsQuestion,
    ExplainKind,
    ExplainQuestionData,
    FindForm,
    FindQuestionData,
    ModelsQuestionData,
    PointChoice,
    QuestionType,
    Reason,
    ShowForm,
    ShowQuestionData,
    SizeChoice,
    SizeReason,
    Statement,
    TwoForm,
    TwoQuestionData,
)
from core.equivalent_fractions.generator import (
    count_possible_answers,
    generate_equivalent_fractions_questions,
    unaskable_types,
)
from core.equivalent_fractions.stories import DISTANCE_STORIES, WHOLE_STORIES
from core.fraction_models.area_models import (
    AreaModel,
    Circle,
    Grid,
    RadialPartition,
    Strip,
    equal_sizes,
    shaded_fraction,
)
from core.fraction_models.number_lines import FractionLine, LengthUnit, LinePoint, Mark, TickLabels
from core.fraction_models.object_groups import ObjectGroup
from core.fraction_models.pictures import Picture, Representation
from core.question import FreeResponse, MultipleChoice, Question
from core.written_numbers import FractionStyle, UnreducedFraction
from tests.data import NAMES
from tests.helpers import (
    choose_last,
    randint_returns_low,
    random_always_returns,
    reverse_shuffle,
    sample_first,
)

SHOW, MODELS, FIND, TWO, EXPLAIN = QuestionType
ALL_TYPES = tuple(QuestionType)
TILE_TYPES = (SHOW, FIND, TWO)
STRIP, GRID, CIRCLE, OTHER, GROUP, LINE, WALL, NONE = Representation
ALL_REPS = tuple(Representation)
DEFAULT = (2, 3, 4, 6, 8)
STACKED, SLASH, SLANTED = FractionStyle
ALL_STYLES = tuple(FractionStyle)


def _f(numerator: int, denominator: int, style: FractionStyle = STACKED) -> UnreducedFraction:
    """Return a fraction as written."""
    return UnreducedFraction(numerator, denominator, style)


@pytest.mark.parametrize(
    (
        "case_name",
        "drawn",
        "count",
        "question_types",
        "representations",
        "styles",
        "multiple_choice",
        "distinct_answers",
        "expected",
    ),
    [
        (
            # each type once, dealt from the last: two points on lines to explain, equivalent; two
            # fractions read from a line; a box to fill, no picture; four models written alone; and
            # a line to divide any way, in the last style
            "written",
            0.99,
            5,
            ALL_TYPES,
            ALL_REPS,
            ALL_STYLES,
            False,
            False,
            [
                Question(
                    ExplainQuestionData(
                        ExplainKind.PAIR,
                        (_f(6, 8, SLANTED), _f(3, 4, SLANTED)),
                        (
                            FractionLine(8, points=(LinePoint(6, "A"),)),
                            FractionLine(4, points=(LinePoint(3, "B"),)),
                        ),
                        None,
                        None,
                        None,
                        None,
                        (Reason.PART_COUNTS, Reason.DIFFERENT_AMOUNT, Reason.SAME_AMOUNT),
                        Statement(True, Reason.SAME_AMOUNT),
                    ),
                    FreeResponse(),
                ),
                Question(
                    TwoQuestionData(
                        FractionLine(6, points=(LinePoint(4, "R"),)),
                        "R",
                        TwoForm.READ,
                        (_f(4, 6, SLANTED), _f(2, 3, SLANTED)),
                    ),
                    FreeResponse(),
                ),
                Question(
                    FindQuestionData(
                        _f(4, 8, SLANTED), FindForm.BOX, True, (), (), None, (_f(3, 6, SLANTED),)
                    ),
                    FreeResponse(),
                ),
                Question(
                    ModelsQuestionData(
                        (
                            _f(4, 6, SLANTED),
                            _f(4, 4, SLANTED),
                            _f(2, 4, SLANTED),
                            _f(4, 8, SLANTED),
                        ),
                        (),
                        (2, 3),
                    ),
                    FreeResponse(),
                ),
                Question(
                    ShowQuestionData(
                        _f(3, 6, SLANTED),
                        None,
                        ShowForm.OPEN,
                        FractionLine(1),
                        None,
                        (
                            _f(1, 2, SLANTED),
                            _f(4, 8, SLANTED),
                            _f(5, 10, SLANTED),
                            _f(6, 12, SLANTED),
                        ),
                        _f(2, 4, SLANTED),
                    ),
                    FreeResponse(),
                ),
            ],
        ),
        (
            # the same, with choices: statements, pairs of fractions, fractions, pairs of letters
            # and lines, the right one last
            "choices",
            0.99,
            5,
            ALL_TYPES,
            ALL_REPS,
            (STACKED,),
            True,
            False,
            [
                Question(
                    ExplainQuestionData(
                        ExplainKind.PAIR,
                        (_f(6, 8), _f(3, 4)),
                        (
                            FractionLine(8, points=(LinePoint(6, "A"),)),
                            FractionLine(4, points=(LinePoint(3, "B"),)),
                        ),
                        None,
                        None,
                        None,
                        None,
                        (Reason.PART_COUNTS, Reason.DIFFERENT_AMOUNT, Reason.SAME_AMOUNT),
                        Statement(True, Reason.SAME_AMOUNT),
                    ),
                    MultipleChoice(
                        (
                            Statement(False, Reason.PART_COUNTS),
                            Statement(False, Reason.SHADED_COUNTS),
                            Statement(True, Reason.SAME_SIDE),
                            Statement(True, Reason.SAME_AMOUNT),
                        ),
                        frozenset({3}),
                    ),
                ),
                Question(
                    TwoQuestionData(
                        FractionLine(6, points=(LinePoint(4, "R"),)),
                        "R",
                        TwoForm.PAIRS,
                        (_f(4, 6), _f(2, 3)),
                    ),
                    MultipleChoice(
                        (
                            (_f(2, 3), _f(1, 3)),
                            (_f(2, 3), _f(2, 6)),
                            (_f(1, 3), _f(2, 6)),
                            (_f(2, 3), _f(4, 6)),
                        ),
                        frozenset({3}),
                    ),
                ),
                Question(
                    FindQuestionData(_f(4, 8), FindForm.WHICH, True, (), (), None, (_f(3, 6),)),
                    MultipleChoice((_f(3, 8), _f(5, 8), _f(2, 6), _f(3, 6)), frozenset({3})),
                ),
                Question(
                    ModelsQuestionData((_f(4, 6), _f(4, 4), _f(2, 4), _f(4, 8)), (), (2, 3)),
                    MultipleChoice(((1, 3), (1, 2), (0, 1), (2, 3)), frozenset({3})),
                ),
                Question(
                    ShowQuestionData(
                        _f(3, 6),
                        None,
                        ShowForm.CHOOSE,
                        None,
                        FractionLine(4, points=(LinePoint(2),)),
                        (),
                        _f(2, 4),
                    ),
                    MultipleChoice(
                        (
                            FractionLine(6, points=(LinePoint(2),)),
                            FractionLine(6, points=(LinePoint(4),)),
                            FractionLine(4, points=(LinePoint(1),)),
                            FractionLine(4, points=(LinePoint(2),)),
                        ),
                        frozenset({3}),
                    ),
                ),
            ],
        ),
        (
            # every "one time in n": wholes, same-size squares, every equivalent fraction to
            # circle, and the given fraction on a starred line
            "written, every one time in n",
            0.0,
            5,
            ALL_TYPES,
            ALL_REPS,
            (STACKED,),
            False,
            False,
            [
                Question(
                    ExplainQuestionData(
                        ExplainKind.SAME_SIZE,
                        (_f(9, 12), _f(9, 12)),
                        (
                            AreaModel(Grid(3, 4), frozenset(range(9))),
                            AreaModel(Grid(2, 6), frozenset(range(9))),
                        ),
                        None,
                        None,
                        None,
                        None,
                        (),
                        SizeChoice(True, SizeReason.SAME_SIZE),
                    ),
                    FreeResponse(),
                ),
                Question(
                    TwoQuestionData(
                        FractionLine(8, points=(LinePoint(8, "R"),)),
                        "R",
                        TwoForm.READ,
                        (_f(8, 8), _f(6, 6)),
                    ),
                    FreeResponse(),
                ),
                Question(
                    FindQuestionData(
                        _f(8, 8),
                        FindForm.EVERY,
                        True,
                        (_f(3, 4), _f(2, 3), _f(1, 2), _f(7, 8), _f(2, 2)),
                        (),
                        None,
                        (_f(2, 2),),
                    ),
                    FreeResponse(),
                ),
                Question(
                    ModelsQuestionData((_f(4, 6), _f(6, 8), _f(4, 4), _f(6, 6)), (), (2, 3)),
                    FreeResponse(),
                ),
                Question(
                    ShowQuestionData(
                        _f(8, 8),
                        FractionLine(
                            8, labels=TickLabels.EVERY_TICK, points=(LinePoint(8, mark=Mark.STAR),)
                        ),
                        ShowForm.NAMED,
                        FractionLine(1),
                        None,
                        (),
                        _f(3, 3),
                    ),
                    FreeResponse(),
                ),
            ],
        ),
        (
            # with choices: "All of these" right, and pictures for the fraction to find, the
            # models and the given fraction
            "choices, every one time in n",
            0.0,
            5,
            ALL_TYPES,
            (STRIP, GRID, CIRCLE, OTHER, GROUP, LINE),
            (STACKED,),
            True,
            False,
            [
                Question(
                    ExplainQuestionData(
                        ExplainKind.SAME_SIZE,
                        (_f(9, 12), _f(9, 12)),
                        (
                            AreaModel(Grid(3, 4), frozenset(range(9))),
                            AreaModel(Grid(2, 6), frozenset(range(9))),
                        ),
                        None,
                        None,
                        None,
                        None,
                        (),
                        SizeChoice(True, SizeReason.SAME_SIZE),
                    ),
                    MultipleChoice(
                        (
                            SizeChoice(False, SizeReason.DIFFERENT_SIZES),
                            SizeChoice(False, SizeReason.LOOK_DIFFERENT),
                            SizeChoice(True, SizeReason.SAME_FRACTION),
                            SizeChoice(True, SizeReason.SAME_SIZE),
                        ),
                        frozenset({3}),
                    ),
                ),
                Question(
                    TwoQuestionData(
                        FractionLine(8, points=(LinePoint(8, "R"),)),
                        "R",
                        TwoForm.EVERY,
                        (_f(8, 8), _f(6, 6)),
                    ),
                    MultipleChoice((_f(2, 2), _f(3, 3), _f(4, 4), "All of these"), frozenset({3})),
                ),
                Question(
                    FindQuestionData(
                        _f(8, 8),
                        FindForm.WHICH,
                        True,
                        (),
                        (FractionLine(8, points=(LinePoint(8),)), FractionLine(4)),
                        None,
                        (_f(4, 4),),
                    ),
                    MultipleChoice((_f(5, 8), _f(3, 8), _f(3, 4), _f(4, 4)), frozenset({3})),
                ),
                Question(
                    ModelsQuestionData(
                        (_f(4, 6), _f(6, 8), _f(4, 4), _f(6, 6)),
                        (
                            FractionLine(6, points=(LinePoint(4),)),
                            FractionLine(8, points=(LinePoint(6),)),
                            FractionLine(4, points=(LinePoint(4),)),
                            FractionLine(6, points=(LinePoint(6),)),
                        ),
                        (2, 3),
                    ),
                    MultipleChoice(((1, 3), (1, 2), (0, 3), (2, 3)), frozenset({3})),
                ),
                Question(
                    ShowQuestionData(
                        _f(8, 8),
                        FractionLine(
                            8, labels=TickLabels.EVERY_TICK, points=(LinePoint(8, mark=Mark.STAR),)
                        ),
                        ShowForm.CHOOSE,
                        None,
                        FractionLine(3, points=(LinePoint(3),)),
                        (),
                        _f(3, 3),
                    ),
                    MultipleChoice(
                        (
                            FractionLine(8, points=(LinePoint(3),)),
                            FractionLine(6, points=(LinePoint(3),)),
                            FractionLine(3, points=(LinePoint(2),)),
                            FractionLine(3, points=(LinePoint(3),)),
                        ),
                        frozenset({3}),
                    ),
                ),
            ],
        ),
        (
            # Ben's claim that the same top number makes the same amount, on the last story that
            # circles can tell, the pizza
            "a claim about pizzas",
            0.0,
            1,
            (EXPLAIN,),
            (CIRCLE,),
            (STACKED,),
            True,
            False,
            [
                Question(
                    ExplainQuestionData(
                        ExplainKind.CLAIM,
                        (_f(6, 6), _f(6, 8)),
                        (
                            AreaModel(
                                RadialPartition(Circle(), equal_sizes(6)),
                                frozenset(range(6)),
                                look=DrawnObject.PIZZA,
                            ),
                            AreaModel(
                                RadialPartition(Circle(), equal_sizes(8)),
                                frozenset(range(6)),
                                look=DrawnObject.PIZZA,
                            ),
                        ),
                        len(WHOLE_STORIES) - 2,
                        ("Ana", "Ben"),
                        None,
                        Claim.SAME_TOP,
                        (Reason.PART_COUNTS, Reason.DIFFERENT_AMOUNT, Reason.SAME_AMOUNT),
                        Statement(False, Reason.DIFFERENT_AMOUNT),
                    ),
                    MultipleChoice(
                        (
                            Statement(True, Reason.SAME_SHADED),
                            Statement(True, Reason.SAME_AMOUNT),
                            Statement(False, Reason.PART_COUNTS),
                            Statement(False, Reason.DIFFERENT_AMOUNT),
                        ),
                        frozenset({3}),
                    ),
                )
            ],
        ),
        (
            # the same claim about distances, on number lines in the last unit of the last story
            "a claim about distances",
            0.0,
            1,
            (EXPLAIN,),
            (LINE,),
            (STACKED,),
            False,
            False,
            [
                Question(
                    ExplainQuestionData(
                        ExplainKind.CLAIM,
                        (_f(6, 6), _f(6, 8)),
                        (
                            FractionLine(6, unit=LengthUnit.KILOMETER, points=(LinePoint(6),)),
                            FractionLine(8, unit=LengthUnit.KILOMETER, points=(LinePoint(6),)),
                        ),
                        len(DISTANCE_STORIES) - 1,
                        ("Ana", "Ben"),
                        LengthUnit.KILOMETER,
                        Claim.SAME_TOP,
                        (Reason.PART_COUNTS, Reason.DIFFERENT_AMOUNT, Reason.SAME_AMOUNT),
                        Statement(False, Reason.DIFFERENT_AMOUNT),
                    ),
                    FreeResponse(),
                )
            ],
        ),
        (
            # tiles: each type twice, pictures on lines, a box to fill and fractions read in
            # eighths, every answer different
            "tiles",
            0.99,
            6,
            (SHOW, FIND, TWO),
            ALL_REPS,
            (STACKED,),
            False,
            True,
            [
                Question(
                    ShowQuestionData(
                        _f(4, 6),
                        None,
                        ShowForm.CHOOSE,
                        None,
                        FractionLine(3, points=(LinePoint(2),)),
                        (),
                        _f(2, 3),
                    ),
                    FreeResponse(),
                ),
                Question(
                    FindQuestionData(_f(4, 8), FindForm.BOX, True, (), (), None, (_f(3, 6),)),
                    FreeResponse(),
                ),
                Question(
                    TwoQuestionData(
                        FractionLine(4, points=(LinePoint(3, "R"),)),
                        "R",
                        TwoForm.READ,
                        (_f(3, 4), _f(6, 8)),
                    ),
                    FreeResponse(),
                ),
                Question(
                    ShowQuestionData(
                        _f(8, 8),
                        None,
                        ShowForm.CHOOSE,
                        None,
                        FractionLine(6, points=(LinePoint(6),)),
                        (),
                        _f(6, 6),
                    ),
                    FreeResponse(),
                ),
                Question(
                    FindQuestionData(_f(3, 6), FindForm.BOX, True, (), (), None, (_f(4, 8),)),
                    FreeResponse(),
                ),
                Question(
                    TwoQuestionData(
                        FractionLine(4, points=(LinePoint(1, "R"),)),
                        "R",
                        TwoForm.READ,
                        (_f(1, 4), _f(2, 8)),
                    ),
                    FreeResponse(),
                ),
            ],
        ),
        (
            # the "none of them" and "all of them" pair, then each type once
            "tiles with the all and none pair",
            0.0,
            5,
            (SHOW, FIND, TWO),
            ALL_REPS,
            (STACKED,),
            False,
            True,
            [
                Question(
                    FindQuestionData(
                        _f(6, 8), FindForm.EVERY, True, (_f(6, 6), _f(7, 8), _f(5, 8)), (), None, ()
                    ),
                    FreeResponse(),
                ),
                Question(
                    FindQuestionData(
                        _f(4, 8),
                        FindForm.EVERY,
                        True,
                        (_f(1, 2), _f(2, 4), _f(3, 6)),
                        (),
                        None,
                        (_f(1, 2), _f(2, 4), _f(3, 6)),
                    ),
                    FreeResponse(),
                ),
                Question(
                    ShowQuestionData(
                        _f(3, 4),
                        None,
                        ShowForm.CHOOSE,
                        None,
                        FractionLine(8, points=(LinePoint(6),)),
                        (),
                        _f(6, 8),
                    ),
                    FreeResponse(),
                ),
                Question(
                    FindQuestionData(_f(1, 4), FindForm.BOX, True, (), (), None, (_f(2, 8),)),
                    FreeResponse(),
                ),
                Question(
                    TwoQuestionData(
                        FractionLine(6, points=(LinePoint(6, "R"),)),
                        "R",
                        TwoForm.READ,
                        (_f(6, 6), _f(8, 8)),
                    ),
                    FreeResponse(),
                ),
            ],
        ),
        (
            # tiles of two fractions in strips: 1/3 is the only answer in thirds but shares its
            # top number with 1/4, so its question shows the 1 (1/□); 2/4 shares only its
            # fourths, so its question names them
            "tiles showing a shared numerator",
            0.99,
            4,
            (TWO,),
            (STRIP,),
            (STACKED,),
            False,
            True,
            [
                Question(
                    TwoQuestionData(
                        AreaModel(Strip(equal_sizes(6)), frozenset(range(2))),
                        None,
                        TwoForm.BOTTOM,
                        (_f(2, 6), _f(1, 3)),
                    ),
                    FreeResponse(),
                ),
                Question(
                    TwoQuestionData(
                        AreaModel(Strip(equal_sizes(8)), frozenset(range(4))),
                        None,
                        TwoForm.READ,
                        (_f(4, 8), _f(2, 4)),
                    ),
                    FreeResponse(),
                ),
                Question(
                    TwoQuestionData(
                        AreaModel(Strip(equal_sizes(8)), frozenset(range(6))),
                        None,
                        TwoForm.READ,
                        (_f(6, 8), _f(3, 4)),
                    ),
                    FreeResponse(),
                ),
                Question(
                    TwoQuestionData(
                        AreaModel(Strip(equal_sizes(8)), frozenset(range(2))),
                        None,
                        TwoForm.READ,
                        (_f(2, 8), _f(1, 4)),
                    ),
                    FreeResponse(),
                ),
            ],
        ),
    ],
)
def test_questions(
    case_name: str,
    drawn: float,
    count: int,
    question_types: Sequence[QuestionType],
    representations: Sequence[Representation],
    styles: Sequence[FractionStyle],
    multiple_choice: bool,
    distinct_answers: bool,
    expected: list[EquivalentFractionsQuestion],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("core.equivalent_fractions.generator.NAMES", NAMES)
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
    randint_returns_low(monkeypatch)
    random_always_returns(monkeypatch, drawn)

    questions = generate_equivalent_fractions_questions(
        count,
        question_types,
        representations,
        DEFAULT,
        styles=styles,
        multiple_choice=multiple_choice,
        distinct_answers=distinct_answers,
    )

    assert questions == expected


def _shown(picture: Picture) -> UnreducedFraction:
    """Return the fraction a picture shows, as written: its shaded parts, or a line's point,
    jumps or bar, over its parts."""
    match picture:
        case AreaModel():
            return shaded_fraction(picture)
        case ObjectGroup():
            return UnreducedFraction(len(picture.shaded), picture.count)
        case _:
            marked = picture.points[0].tick if picture.points else picture.bar_to or picture.jumps
            return UnreducedFraction(int(marked), picture.parts)


def _rep_of(picture: Picture) -> Representation:
    """Return the representation a picture is drawn in."""
    match picture:
        case AreaModel(split=Strip()):
            return STRIP
        case AreaModel(split=Grid()):
            return GRID
        case AreaModel(split=RadialPartition(outline=Circle())):
            return CIRCLE
        case AreaModel():
            return OTHER
        case ObjectGroup():
            return GROUP
        case _:
            return LINE


def _same(first: UnreducedFraction, second: UnreducedFraction) -> bool:
    """Return whether two fractions have the same value."""
    return first.value == second.value


def _broken_picture_rules(
    pictures: Sequence[Picture],
    fractions: Sequence[UnreducedFraction],
    representations: Sequence[Representation],
) -> list[str]:
    """Return how ``pictures`` fail to show ``fractions``, as written, in one ticked
    representation."""
    broken = []
    if len({_rep_of(each) for each in pictures}) > 1:
        broken.append(f"{pictures} aren't one shape")
    for picture, fraction in zip(pictures, fractions, strict=True):
        if _shown(picture) != fraction:
            broken.append(f"{picture} doesn't show {fraction}")
        if _rep_of(picture) not in representations:
            broken.append(f"{picture} isn't a ticked representation")
    return broken


def _broken_show_rules(
    data: ShowQuestionData, representations: Sequence[Representation], choices: bool
) -> list[str]:
    """A show question's answer is equivalent to the given fraction, over another denominator;
    a pictured given shows it; written, the whole comes cut into the answer's parts or uncut,
    and the other ways divide it into 2 to 12 parts; with choices or on tiles, the picture shows
    the answer."""
    broken = []
    given, answer = data.given, data.answer
    if not _same(given, answer) or given.denominator == answer.denominator:
        broken.append(f"{answer} isn't another way to write {given}")
    if data.given_picture is not None and _shown(data.given_picture).value != given.value:
        broken.append(f"{data.given_picture} doesn't show {given}")
    if data.form is ShowForm.CHOOSE:
        assert data.picture is not None
        broken += _broken_picture_rules((data.picture,), (answer,), representations)
        return broken
    assert data.blank is not None
    parts = answer.denominator if data.form is ShowForm.CUT else 1
    if choices or _shown(data.blank) != UnreducedFraction(0, parts):
        broken.append(f"{data.blank} isn't a blank whole in {parts} parts")
    for other in data.others:
        if not _same(other, answer) or not 2 <= other.denominator <= 12:
            broken.append(f"{other} isn't another way to divide the whole")
    if data.others and data.form is not ShowForm.OPEN:
        broken.append("other ways are listed for a whole cut or named")
    return broken


def _broken_models_rules(
    data: ModelsQuestionData, representations: Sequence[Representation]
) -> list[str]:
    """Of a models question's four fractions, only the two at its answer are equivalent, and its
    pictures, if any, show them."""
    equal = [
        (a, b)
        for a in range(4)
        for b in range(a + 1, 4)
        if _same(data.fractions[a], data.fractions[b])
    ]
    broken = [] if equal == [data.answer] else [f"{data.fractions}'s equivalent pairs are {equal}"]
    if data.pictures:
        broken += _broken_picture_rules(data.pictures, data.fractions, representations)
    elif NONE not in representations:
        broken.append("models are written alone without No picture ticked")
    return broken


def _broken_find_rules(
    data: FindQuestionData, representations: Sequence[Representation], denominators: Sequence[int]
) -> list[str]:
    """A find question's answer is equivalent to the given fraction, over a denominator asked
    for; a list's fractions all are; "which of these" answers with those that are; its pictures
    show the given fraction and a whole divided into the answer's parts."""
    given = data.given
    broken = []
    if data.form is FindForm.EVERY:
        if data.answer != tuple(each for each in data.fractions if _same(each, given)):
            broken.append(f"{data.answer} aren't the fractions equivalent to {given}")
        return broken
    for answer in data.answer:
        if not _same(answer, given) or answer.denominator not in denominators:
            broken.append(f"{answer} isn't equivalent to {given} over a denominator asked for")
    if data.wall is not None and WALL not in representations:
        broken.append("a wall without Fraction strip charts ticked")
    if data.pictures:
        blank = UnreducedFraction(0, data.answer[0].denominator)
        shown = (given, blank) if data.missing_numerator else (given,)
        broken += _broken_picture_rules(data.pictures, shown, representations)
    return broken


def _broken_two_rules(
    data: TwoQuestionData, representations: Sequence[Representation]
) -> list[str]:
    """A two fractions question's picture shows the first fraction of its answer, which is
    equivalent to the second, and a point on a line is lettered."""
    shown, other = data.answer
    broken = _broken_picture_rules((data.picture,), (shown,), representations)
    if not _same(shown, other) or shown.denominator == other.denominator:
        broken.append(f"{other} isn't another way to write {shown}")
    if (data.letter is not None) != isinstance(data.picture, FractionLine):
        broken.append("a point isn't lettered, or a picture that isn't one is")
    return broken


def _broken_explain_rules(
    data: ExplainQuestionData, representations: Sequence[Representation]
) -> list[str]:
    """An explain question's right statement is true of its fractions, which its pictures show:
    two pictures or a story's, one point naming both, or wholes to scale with the same amount
    shaded or not; a story's claim is one a person could make about them."""
    first, second = data.fractions
    answer = data.answer
    broken = []
    match data.kind:
        case ExplainKind.SAME_SIZE:
            assert isinstance(answer, SizeChoice)
            models = [each for each in data.pictures if isinstance(each, AreaModel)]
            if tuple(shaded_fraction(each) for each in models) != data.fractions:
                broken.append(f"{data.pictures} don't show {data.fractions}")
            areas = [len(each.shaded) for each in models]
            if answer.same != (areas[0] == areas[1]):
                broken.append(f"{answer} is wrong for {areas} squares or triangles shaded")
            return broken
        case ExplainKind.POINT:
            assert isinstance(answer, PointChoice)
            if answer != PointChoice((first, second), Reason.SAME_AMOUNT) or not _same(
                first, second
            ):
                broken.append(f"{answer} isn't the point's two fractions")
            return broken + _broken_picture_rules(data.pictures, (first,), representations)
    assert isinstance(answer, Statement)
    equivalent = _same(first, second)
    reason = Reason.SAME_AMOUNT if equivalent else Reason.DIFFERENT_AMOUNT
    if answer != Statement(equivalent, reason):
        broken.append(f"{answer} is wrong for {first} and {second}")
    broken += _broken_picture_rules(data.pictures, data.fractions, representations)
    if (data.claim is not None) != (data.kind is ExplainKind.CLAIM):
        broken.append(f"a {data.kind} with claim {data.claim}")
    if data.claim is Claim.MORE_TOP and first.numerator > second.numerator:
        broken.append("the claimant's top number isn't the bigger")
    if data.claim in (Claim.SAME, Claim.MORE_TOP) and not equivalent:
        broken.append(f"{data.claim} is claimed of fractions that aren't equivalent")
    if data.claim in (Claim.SAME_TOP, Claim.DIFFERENT) and equivalent:
        broken.append(f"{data.claim} is claimed of equivalent fractions")
    if data.claim is Claim.SAME_TOP and first.numerator != second.numerator:
        broken.append("the same top number is claimed of different ones")
    return broken


def _broken_question_rules(
    question: EquivalentFractionsQuestion,
    representations: Sequence[Representation],
    denominators: Sequence[int],
) -> list[str]:
    """Return how ``question`` breaks the rules for its type."""
    data = question.data
    choices = isinstance(question.response, MultipleChoice)
    match data:
        case ShowQuestionData():
            pair = (data.given, data.answer)
            broken = _broken_show_rules(data, representations, choices)
        case ModelsQuestionData():
            pair = (data.fractions[data.answer[0]], data.fractions[data.answer[1]])
            broken = _broken_models_rules(data, representations)
        case FindQuestionData():
            pair = (data.given, data.given)
            broken = _broken_find_rules(data, representations, denominators)
        case TwoQuestionData():
            pair = data.answer
            broken = _broken_two_rules(data, representations)
        case ExplainQuestionData():
            pair = data.fractions
            broken = _broken_explain_rules(data, representations)
    if data_kind_has_pair(data) and any(each.denominator not in denominators for each in pair):
        broken.append(f"{pair} aren't over denominators asked for")
    return broken


def data_kind_has_pair(data: object) -> bool:
    """Return whether a question's two fractions come from a pair over the sheet's denominators:
    every kind but wholes drawn to scale, and two that aren't equivalent, made by a mistake."""
    if isinstance(data, ExplainQuestionData):
        return data.kind is not ExplainKind.SAME_SIZE and _same(*data.fractions)
    return True


def _value(option: object) -> Fraction | None:
    """Return the value of a choice that's a fraction or a picture, else ``None``."""
    if isinstance(option, UnreducedFraction):
        return option.value
    if isinstance(option, AreaModel | ObjectGroup | FractionLine):
        return _shown(option).value
    return None


def _all_equal(option: object, value: Fraction) -> bool:
    """Return whether a choice that's a list or a pair of fractions has only ``value``."""
    return isinstance(option, tuple) and all(_value(each) == value for each in option)


def _broken_every_rules(
    options: Sequence[object], right: Sequence[object], value: Fraction
) -> list[str]:
    """Three fractions then "All of these" or "None of these": the last is right only when all
    three, or none, have ``value``; else the one fraction that has it is."""
    equal = [each for each in options[:-1] if _value(each) == value]
    if options[-1] == ALL_OF_THESE and right == [ALL_OF_THESE]:
        expected = len(equal) == 3
    elif options[-1] == NONE_OF_THESE and right == [NONE_OF_THESE]:
        expected = not equal
    else:
        expected = options[-1] in (ALL_OF_THESE, NONE_OF_THESE) and right == equal
    return [] if expected else [f"{options} with {right} right"]


def _broken_choice_rules(question: EquivalentFractionsQuestion) -> list[str]:
    """
    With choices, a question has four, or five when two of them are chosen, all different; the
    right ones are its answer, and every other one is wrong: a picture or fraction not equivalent
    to the answer, a list or a pair with one that isn't, a statement that isn't the right one.
    "All of these" is right only when all three fractions are, "None of these" when none is.
    """
    response = question.response
    if not isinstance(response, MultipleChoice):
        return []
    data = question.data
    options: tuple[object, ...] = response.options
    right = [options[index] for index in sorted(response.correct_indexes)]
    wrong = [each for index, each in enumerate(options) if index not in response.correct_indexes]
    selecting = isinstance(data, TwoQuestionData) and data.form is TwoForm.SELECT
    broken = []
    if len(options) != (5 if selecting else 4) or len(set(options)) != len(options):
        broken.append(f"{len(options)} choices, {len(set(options))} different")
    match data:
        case ShowQuestionData():
            if right != [data.picture] or any(_value(each) == data.answer.value for each in wrong):
                broken.append("a show question's pictures")
        case ModelsQuestionData():
            if right != [data.answer]:
                broken.append("a models question's right pair")
        case FindQuestionData(form=FindForm.WHICH):
            if right != list(data.answer) or any(
                _value(each) == data.given.value for each in wrong
            ):
                broken.append("a find question's fractions")
        case FindQuestionData(form=FindForm.LIST):
            if right != [data.answer] or any(_all_equal(each, data.given.value) for each in wrong):
                broken.append("a find question's lists")
        case FindQuestionData():
            broken += _broken_every_rules(options, right, data.given.value)
        case TwoQuestionData(form=TwoForm.PAIRS):
            shown, other = data.answer
            ordered = (shown, other) if shown.denominator < other.denominator else (other, shown)
            if right != [ordered] or any(_all_equal(each, shown.value) for each in wrong):
                broken.append("a two fractions question's pairs")
        case TwoQuestionData(form=TwoForm.SELECT):
            value = data.answer[0].value
            if set(right) != set(data.answer) or any(_value(each) == value for each in wrong):
                broken.append("a two fractions question's five fractions")
        case TwoQuestionData():
            broken += _broken_every_rules(options, right, data.answer[0].value)
        case ExplainQuestionData():
            if right != [data.answer]:
                broken.append("an explain question's right statement")
    return broken


def _tile_answer(question: EquivalentFractionsQuestion) -> UnreducedFraction | bool:
    """Return a tiles question's answer: the fraction a show question's picture shows, the
    fraction found, the second of two, or whether "which of these" is answered "all of them"."""
    data = question.data
    match data:
        case ShowQuestionData():
            return data.answer
        case FindQuestionData(form=FindForm.EVERY):
            return bool(data.answer)
        case FindQuestionData():
            return data.answer[0]
        case TwoQuestionData():
            return data.answer[1]
    raise AssertionError(f"{data} isn't asked on tiles")


def _broken_tile_rules(questions: Sequence[EquivalentFractionsQuestion]) -> list[str]:
    """
    A tiles sheet asks show, find and two fractions only, in their tiles forms; no two answers
    are the same as written; no picture's value is another answer's; "all of them" and "none of
    them" come as a pair or not at all.
    """
    broken = []
    for question in questions:
        data = question.data
        forms = {
            ShowQuestionData: (ShowForm.CHOOSE,),
            FindQuestionData: (FindForm.BOX, FindForm.EVERY),
            TwoQuestionData: (TwoForm.TOP, TwoForm.BOTTOM, TwoForm.ASK, TwoForm.READ),
        }.get(type(data), ())
        if getattr(data, "form", None) not in forms:
            broken.append(f"{data} isn't a tiles question")
    answers = [_tile_answer(each) for each in questions]
    words = [each for each in answers if isinstance(each, bool)]
    fractions = [each for each in answers if not isinstance(each, bool)]
    pictured = [each.data.answer for each in questions if isinstance(each.data, ShowQuestionData)]
    if len(set(fractions)) != len(fractions):
        broken.append(f"repeated answers among {fractions}")
    for picture in pictured:
        others = [each for each in fractions if each is not picture]
        if any(each.value == picture.value for each in others):
            broken.append(f"a picture of {picture} has another answer's value")
    if sorted(words) not in ([], [False, True]):
        broken.append(f"{words} isn't the all and none pair")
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
        (ALL_TYPES, ALL_REPS, tuple(range(2, 13)), True, False, 10),
        (ALL_TYPES, ALL_REPS, tuple(range(2, 1001)), False, False, 10),
        (ALL_TYPES, (STRIP,), DEFAULT, True, False, 10),  # every one drawn as strips
        ((SHOW, TWO), (GROUP,), DEFAULT, True, False, 10),
        ((MODELS, FIND), (NONE,), DEFAULT, True, False, 10),  # written alone, lists, all or none
        ((FIND,), (WALL,), DEFAULT, True, False, 10),  # lists beside walls
        ((EXPLAIN,), (OTHER,), DEFAULT, True, False, 10),  # a hexagon and its piece
        ((EXPLAIN,), (LINE,), DEFAULT, False, False, 10),  # points and distances
        ((EXPLAIN,), (CIRCLE, GRID), (2, 4), True, False, 10),  # stories of halves and fourths
        ((SHOW,), ALL_REPS, DEFAULT, False, True, 6),  # a picture of each value
        ((TWO,), (GRID, GROUP), DEFAULT, False, True, 9),  # whole columns or rows
        ((FIND, TWO), (NONE, LINE), (2, 4, 8), False, True, 10),
        (TILE_TYPES, ALL_REPS, (3, 6, 9, 12), False, True, 12),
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
    Over 30 sheets, every question's pair of fractions is over denominators asked for, its
    pictures show its fractions in a ticked representation, and its answer is right; its choices
    are four, or five to choose two of, with only the right ones its answer. With distinct
    answers, only show, find and two fractions are asked, in their tiles forms, no two answers
    are the same, no picture's value is another answer's, and all and none come as a pair.
    """
    broken = []
    for _ in range(30):
        questions = generate_equivalent_fractions_questions(
            count,
            question_types,
            representations,
            denominators,
            styles=ALL_STYLES,
            multiple_choice=multiple_choice,
            distinct_answers=distinct_answers,
        )
        for question in questions:
            broken += _broken_question_rules(question, representations, denominators)
            broken += _broken_choice_rules(question)
            if multiple_choice != isinstance(question.response, MultipleChoice):
                broken.append("its response doesn't match the sheet")
        if distinct_answers:
            broken += _broken_tile_rules(questions)
        if len(questions) != count:
            broken.append(f"{len(questions)} questions, not {count}")
    assert broken == []


@pytest.mark.parametrize(
    ("question_types", "representations", "denominators", "expected"),
    [
        # 12 fractions in pairs and 5 wholes, and the all/none pair
        ((FIND,), (NONE,), DEFAULT, 12 + 5 + 2),
        ((FIND,), (STRIP,), DEFAULT, 12 + 5),  # the pair has no picture
        # a picture of each value: 1/2, 1/3, 2/3, 1/4, 3/4 and 1
        ((SHOW,), (STRIP,), DEFAULT, 6),
        ((SHOW, FIND), (STRIP,), DEFAULT, 17),  # the pictures' values are written answers too
        ((SHOW, FIND), (NONE, STRIP), DEFAULT, 17 + 2),
        ((TWO,), (LINE,), DEFAULT, 17),
        # whole columns or rows of 4 or 6 or 8: 1/2, 2/4, 1/3, 2/3, 1/4, 3/4, 2/2, 3/3 and 4/4
        ((TWO,), (GRID,), DEFAULT, 9),
        ((TWO,), (GROUP,), DEFAULT, 9),
        ((FIND, TWO), (NONE, LINE), DEFAULT, 17 + 2),
        ((FIND,), (NONE,), (2, 4), 4),  # 1/2, 2/4, 2/2, 4/4: no fraction has three equivalents
        ((FIND,), (NONE,), (2, 4, 8), 8 + 2),
        ((MODELS, EXPLAIN), ALL_REPS, DEFAULT, 0),  # left out of tiles
    ],
)
def test_count_possible_answers(
    question_types: Sequence[QuestionType],
    representations: Sequence[Representation],
    denominators: Sequence[int],
    expected: int,
) -> None:
    assert count_possible_answers(question_types, representations, denominators) == expected


@pytest.mark.parametrize(
    ("question_types", "representations", "denominators", "distinct_answers", "expected"),
    [
        (ALL_TYPES, ALL_REPS, DEFAULT, False, []),
        # nothing to shade, mark or read
        (ALL_TYPES, (NONE,), DEFAULT, False, [SHOW, TWO, EXPLAIN]),
        (ALL_TYPES, (WALL,), DEFAULT, False, [SHOW, MODELS, TWO, EXPLAIN]),
        (ALL_TYPES, (GROUP,), DEFAULT, False, [MODELS, FIND, EXPLAIN]),
        (ALL_TYPES, ALL_REPS, (2, 3), False, list(ALL_TYPES)),  # no two make a pair
        ((SHOW,), (STRIP,), (13, 26), False, [SHOW]),  # too many parts for a choice of strips
        ((TWO,), (STRIP,), (2, 4), False, []),
        # on tiles, the types with no single answer are left out, not unaskable
        ((MODELS, EXPLAIN), ALL_REPS, DEFAULT, True, []),
        # lines of ninths or twelfths are too many parts for the answer bank
        ((SHOW,), (LINE,), (9, 12), False, []),
        ((SHOW,), (LINE,), (9, 12), True, [SHOW]),
    ],
)
def test_unaskable_types(
    question_types: Sequence[QuestionType],
    representations: Sequence[Representation],
    denominators: Sequence[int],
    distinct_answers: bool,
    expected: list[QuestionType],
) -> None:
    assert (
        unaskable_types(
            question_types, representations, denominators, distinct_answers=distinct_answers
        )
        == expected
    )


@pytest.mark.parametrize(
    (
        "count",
        "question_types",
        "representations",
        "styles",
        "multiple_choice",
        "distinct_answers",
        "message",
    ),
    [
        (
            2,
            (),
            ALL_REPS,
            ALL_STYLES,
            False,
            False,
            "A question type, a representation, a denominator and a style are needed.",
        ),
        (
            2,
            ALL_TYPES,
            ALL_REPS,
            (),
            False,
            False,
            "A question type, a representation, a denominator and a style are needed.",
        ),
        (
            2,
            ALL_TYPES,
            ALL_REPS,
            ALL_STYLES,
            True,
            True,
            "Multiple-choice questions have no answers to keep distinct.",
        ),
        (
            2,
            (MODELS, EXPLAIN),
            ALL_REPS,
            ALL_STYLES,
            False,
            True,
            "A self-check tiles sheet asks none of these types: none has one answer.",
        ),
        (
            2,
            (TWO, EXPLAIN),
            (NONE,),
            ALL_STYLES,
            False,
            False,
            "No question of type two, explain fits these settings.",
        ),
        (
            20,
            (FIND,),
            (NONE,),
            ALL_STYLES,
            False,
            True,
            "At most 19 different answers, not 20.",
        ),
    ],
)
def test_generate_equivalent_fractions_questions_errors(
    count: int,
    question_types: Sequence[QuestionType],
    representations: Sequence[Representation],
    styles: Sequence[FractionStyle],
    multiple_choice: bool,
    distinct_answers: bool,
    message: str,
) -> None:
    with pytest.raises(ValueError) as error:
        generate_equivalent_fractions_questions(
            count,
            question_types,
            representations,
            DEFAULT,
            styles=styles,
            multiple_choice=multiple_choice,
            distinct_answers=distinct_answers,
        )
    assert str(error.value) == message
