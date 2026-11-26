"""
Tests for building equivalent fractions questions, where random sheets reach a branch only now
and then, or never: lists about wholes, wrong fractions filled in past the sheet's denominators,
a point whose top number fits no other denominator, each way of drawing
wholes to scale, and the checks and statements explain questions are built from.

Where it's scripted, ``random.choice`` returns the last item, ``random.shuffle`` reverses the
list, so a multiple-choice question's correct option is last, its wrong options in reverse,
``random.sample`` takes the first items, ``random.randint`` returns its lowest number, and
``random.random`` returns the case's number: 0.0 makes every "one time in n" happen, 0.99 none.
"""

from collections.abc import Sequence

import pytest

from core.equivalent_fractions.data import (
    Claim,
    ExplainKind,
    ExplainQuestionData,
    FindForm,
    FindQuestionData,
    PointChoice,
    Reason,
    SizeChoice,
    SizeReason,
    Statement,
)
from core.equivalent_fractions.pairs import Pair
from core.equivalent_fractions.questions import (
    claims_for,
    every_question,
    list_question,
    not_equivalent,
    point_question,
    same_size_question,
    statements,
    two_parts,
)
from core.fraction_models.area_models import (
    AreaModel,
    FractionWall,
    Grid,
    RadialPartition,
    RegularPolygon,
    equal_sizes,
)
from core.fraction_models.number_lines import FractionLine, LinePoint
from core.fraction_models.pictures import Representation
from core.question import FreeResponse, MultipleChoice, Question
from core.written_numbers import FractionStyle, UnreducedFraction
from tests.helpers import (
    choose_last,
    randint_returns_low,
    random_always_returns,
    reverse_shuffle,
    sample_first,
)

STRIP, GRID, CIRCLE, OTHER, GROUP, LINE, WALL, NONE = Representation
DEFAULT = (2, 3, 4, 6, 8)
STACKED, SLASH, SLANTED = FractionStyle


def _f(numerator: int, denominator: int, style: FractionStyle = STACKED) -> UnreducedFraction:
    """Return a fraction as written."""
    return UnreducedFraction(numerator, denominator, style)


@pytest.mark.parametrize(
    ("given", "rep", "expected"),
    [
        (
            # a whole: no list keeps its top number, so the right list with its last fraction one
            # part short, one part short of a whole, and one part more, above 1
            _f(4, 4),
            NONE,
            Question(
                FindQuestionData(
                    _f(4, 4), FindForm.LIST, True, (), (), None, (_f(2, 2), _f(3, 3), _f(6, 6))
                ),
                MultipleChoice(
                    (
                        (_f(3, 2), _f(4, 3), _f(7, 6)),
                        (_f(1, 2), _f(2, 3), _f(3, 4)),
                        (_f(2, 2), _f(3, 3), _f(5, 6)),
                        (_f(2, 2), _f(3, 3), _f(6, 6)),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # a whole whose top number fits three other denominators: that list, then the right
            # list one part short, before one part short of a whole
            _f(2, 2),
            NONE,
            Question(
                FindQuestionData(
                    _f(2, 2), FindForm.LIST, True, (), (), None, (_f(3, 3), _f(4, 4), _f(6, 6))
                ),
                MultipleChoice(
                    (
                        (_f(1, 2), _f(2, 3), _f(3, 4)),
                        (_f(3, 3), _f(4, 4), _f(5, 6)),
                        (_f(2, 3), _f(2, 4), _f(2, 6)),
                        (_f(3, 3), _f(4, 4), _f(6, 6)),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # short of a whole, beside a wall: the top number kept, steps adding 2 to top and
            # bottom, and one part short of a whole, leaving out 1/2 itself
            _f(1, 2),
            WALL,
            Question(
                FindQuestionData(
                    _f(1, 2),
                    FindForm.LIST,
                    True,
                    (),
                    (),
                    FractionWall((1, 2, 3, 4, 6, 8), False),
                    (_f(2, 4), _f(3, 6), _f(4, 8)),
                ),
                MultipleChoice(
                    (
                        (_f(2, 3), _f(3, 4), _f(5, 6)),
                        (_f(2, 4), _f(4, 6), _f(6, 8)),
                        (_f(1, 3), _f(1, 4), _f(1, 6)),
                        (_f(2, 4), _f(3, 6), _f(4, 8)),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # 4 fits only fourths and sixths besides eighths, too few for a list, so one part
            # more in each of the right list's fills in
            _f(4, 8),
            NONE,
            Question(
                FindQuestionData(
                    _f(4, 8), FindForm.LIST, True, (), (), None, (_f(1, 2), _f(2, 4), _f(3, 6))
                ),
                MultipleChoice(
                    (
                        (_f(2, 2), _f(3, 4), _f(4, 6)),
                        (_f(2, 3), _f(3, 4), _f(5, 6)),
                        (_f(1, 2), _f(2, 3), _f(3, 4)),
                        (_f(1, 2), _f(2, 4), _f(3, 6)),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
    ],
)
def test_list_question(
    given: UnreducedFraction,
    rep: Representation,
    expected: Question[FindQuestionData, MultipleChoice[tuple[UnreducedFraction, ...]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)

    assert list_question(given, rep, DEFAULT) == expected


@pytest.mark.parametrize(
    ("choices", "expected"),
    [
        (
            # halves and fourths make three wrong fractions, 1/4, 2/2 and 3/4, so others fill in
            # past the sheet's denominators: 1/3 is the fifth to circle
            False,
            Question(
                FindQuestionData(
                    _f(1, 2),
                    FindForm.EVERY,
                    True,
                    (_f(1, 3), _f(3, 4), _f(2, 2), _f(1, 4), _f(2, 4)),
                    (),
                    None,
                    (_f(2, 4),),
                ),
                FreeResponse(),
            ),
        ),
        (
            # 1/2 has one equivalent, so "None of these", which doesn't answer it
            True,
            Question(
                FindQuestionData(
                    _f(1, 2),
                    FindForm.EVERY,
                    True,
                    (_f(2, 2), _f(1, 4), _f(2, 4)),
                    (),
                    None,
                    (_f(2, 4),),
                ),
                MultipleChoice((_f(2, 2), _f(1, 4), _f(2, 4), "None of these"), frozenset({2})),
            ),
        ),
    ],
)
def test_every_question(
    choices: bool,
    expected: Question[FindQuestionData, object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)
    randint_returns_low(monkeypatch)
    random_always_returns(monkeypatch, 0.99)

    assert every_question(_f(1, 2), (2, 4), choices) == expected


@pytest.mark.parametrize(
    ("pair", "same_top_only", "drawn", "expected"),
    [
        # 1/4 (the bottom number changed) or 3/4 (one part off, or 1 added to top and bottom)
        ((_f(1, 2), _f(2, 4)), False, 0.99, (_f(3, 4), _f(1, 2))),
        ((_f(1, 2), _f(2, 4)), False, 0.0, (_f(1, 2), _f(3, 4))),
        ((_f(1, 2), _f(2, 4)), True, 0.99, (_f(1, 4), _f(1, 2))),
        # wholes: 2/4, or 3/4, as one part more is above 1 and adding to both keeps a whole
        ((_f(2, 2), _f(4, 4)), False, 0.99, (_f(3, 4), _f(2, 2))),
    ],
)
def test_not_equivalent(
    pair: Pair,
    same_top_only: bool,
    drawn: float,
    expected: Pair,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    random_always_returns(monkeypatch, drawn)

    assert not_equivalent(pair, same_top_only) == expected


@pytest.mark.parametrize(
    ("fractions", "letter", "denominators", "choices", "expected"),
    [
        (
            # 6 fits no other denominator, so 6/9 keeps the top number
            (_f(6, 8), _f(3, 4)),
            "P",
            (4, 8),
            True,
            Question(
                ExplainQuestionData(
                    ExplainKind.POINT,
                    (_f(6, 8), _f(3, 4)),
                    (FractionLine(8, points=(LinePoint(6, "P"),)),),
                    None,
                    None,
                    None,
                    None,
                    (Reason.SAME_SHADED, Reason.SAME_PARTS, Reason.SAME_AMOUNT),
                    PointChoice((_f(6, 8), _f(3, 4)), Reason.SAME_AMOUNT),
                ),
                MultipleChoice(
                    (
                        PointChoice((_f(7, 8), _f(3, 4)), Reason.SAME_AMOUNT),
                        PointChoice((_f(7, 8), _f(6, 8)), Reason.SAME_PARTS),
                        PointChoice((_f(6, 8), _f(6, 9)), Reason.SAME_SHADED),
                        PointChoice((_f(6, 8), _f(3, 4)), Reason.SAME_AMOUNT),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # a whole has only one part fewer, listed after it
            (_f(4, 4), _f(8, 8)),
            "R",
            DEFAULT,
            True,
            Question(
                ExplainQuestionData(
                    ExplainKind.POINT,
                    (_f(4, 4), _f(8, 8)),
                    (FractionLine(4, points=(LinePoint(4, "R"),)),),
                    None,
                    None,
                    None,
                    None,
                    (Reason.SAME_SHADED, Reason.SAME_PARTS, Reason.SAME_AMOUNT),
                    PointChoice((_f(4, 4), _f(8, 8)), Reason.SAME_AMOUNT),
                ),
                MultipleChoice(
                    (
                        PointChoice((_f(3, 4), _f(8, 8)), Reason.SAME_AMOUNT),
                        PointChoice((_f(4, 4), _f(3, 4)), Reason.SAME_PARTS),
                        PointChoice((_f(4, 4), _f(4, 6)), Reason.SAME_SHADED),
                        PointChoice((_f(4, 4), _f(8, 8)), Reason.SAME_AMOUNT),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            (_f(3, 4), _f(6, 8)),
            "K",
            DEFAULT,
            False,
            Question(
                ExplainQuestionData(
                    ExplainKind.POINT,
                    (_f(3, 4), _f(6, 8)),
                    (FractionLine(4, points=(LinePoint(3, "K"),)),),
                    None,
                    None,
                    None,
                    None,
                    (Reason.SAME_SHADED, Reason.SAME_PARTS, Reason.SAME_AMOUNT),
                    PointChoice((_f(3, 4), _f(6, 8)), Reason.SAME_AMOUNT),
                ),
                FreeResponse(),
            ),
        ),
    ],
)
def test_point_question(
    fractions: Pair,
    letter: str,
    denominators: Sequence[int],
    choices: bool,
    expected: Question[ExplainQuestionData, object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reverse_shuffle(monkeypatch)

    assert point_question(fractions, letter, denominators, choices) == expected


@pytest.mark.parametrize(
    ("same", "reps", "denominators", "style", "choices", "drawn", "expected"),
    [
        (
            # the same fraction of wholes the same size, 12 squares in other rows, listed swapped
            True,
            (STRIP,),
            DEFAULT,
            STACKED,
            True,
            0.0,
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
        ),
        (
            # as many squares of wholes of different sizes, 1 of 8 and 1 of 16, written
            True,
            (GRID,),
            DEFAULT,
            SLASH,
            False,
            0.99,
            Question(
                ExplainQuestionData(
                    ExplainKind.SAME_SIZE,
                    (_f(1, 8, SLASH), _f(1, 16, SLASH)),
                    (
                        AreaModel(Grid(2, 4), frozenset(range(1))),
                        AreaModel(Grid(4, 4), frozenset(range(1))),
                    ),
                    None,
                    None,
                    None,
                    None,
                    (),
                    SizeChoice(True, SizeReason.SAME_AMOUNT),
                ),
                FreeResponse(),
            ),
        ),
        (
            # equivalent fractions of a hexagon and a piece of 4 triangles, with Other shapes
            # ticked beside Strips
            False,
            (STRIP, OTHER),
            DEFAULT,
            STACKED,
            True,
            0.99,
            Question(
                ExplainQuestionData(
                    ExplainKind.SAME_SIZE,
                    (_f(3, 6), _f(2, 4)),
                    (
                        AreaModel(
                            RadialPartition(RegularPolygon(6, True), equal_sizes(6)),
                            frozenset(range(3)),
                        ),
                        AreaModel(
                            RadialPartition(RegularPolygon(6, True), equal_sizes(6)),
                            frozenset(range(2)),
                            frozenset({4, 5}),
                        ),
                    ),
                    None,
                    None,
                    None,
                    None,
                    (),
                    SizeChoice(False, SizeReason.DIFFERENT_SIZES),
                ),
                MultipleChoice(
                    (
                        SizeChoice(False, SizeReason.MORE_PARTS),
                        SizeChoice(True, SizeReason.SAME_SIZE),
                        SizeChoice(True, SizeReason.SAME_FRACTION),
                        SizeChoice(False, SizeReason.DIFFERENT_SIZES),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # as many triangles of a hexagon and a piece, 3/4 and 3/6, listed swapped; with no
            # squares ticked, never the same whole
            True,
            (OTHER,),
            DEFAULT,
            STACKED,
            True,
            0.0,
            Question(
                ExplainQuestionData(
                    ExplainKind.SAME_SIZE,
                    (_f(3, 4), _f(3, 6)),
                    (
                        AreaModel(
                            RadialPartition(RegularPolygon(6, True), equal_sizes(6)),
                            frozenset(range(3)),
                            frozenset({4, 5}),
                        ),
                        AreaModel(
                            RadialPartition(RegularPolygon(6, True), equal_sizes(6)),
                            frozenset(range(3)),
                        ),
                    ),
                    None,
                    None,
                    None,
                    None,
                    (),
                    SizeChoice(True, SizeReason.SAME_AMOUNT),
                ),
                MultipleChoice(
                    (
                        SizeChoice(False, SizeReason.MORE_PARTS),
                        SizeChoice(False, SizeReason.NOT_EQUIVALENT),
                        SizeChoice(True, SizeReason.SAME_FRACTION),
                        SizeChoice(True, SizeReason.SAME_AMOUNT),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # none of 2, 3 and 4 among the denominators, so fourths: 3/4 of 8 squares and of 16
            False,
            (STRIP,),
            (6, 8),
            STACKED,
            True,
            0.99,
            Question(
                ExplainQuestionData(
                    ExplainKind.SAME_SIZE,
                    (_f(6, 8), _f(12, 16)),
                    (
                        AreaModel(Grid(2, 4), frozenset(range(6))),
                        AreaModel(Grid(4, 4), frozenset(range(12))),
                    ),
                    None,
                    None,
                    None,
                    None,
                    (),
                    SizeChoice(False, SizeReason.DIFFERENT_SIZES),
                ),
                MultipleChoice(
                    (
                        SizeChoice(False, SizeReason.MORE_PARTS),
                        SizeChoice(True, SizeReason.SAME_SIZE),
                        SizeChoice(True, SizeReason.SAME_FRACTION),
                        SizeChoice(False, SizeReason.DIFFERENT_SIZES),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
    ],
)
def test_same_size_question(
    same: bool,
    reps: Sequence[Representation],
    denominators: Sequence[int],
    style: FractionStyle,
    choices: bool,
    drawn: float,
    expected: Question[ExplainQuestionData, object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    randint_returns_low(monkeypatch)
    random_always_returns(monkeypatch, drawn)

    assert same_size_question(same, reps, denominators, style, choices) == expected


@pytest.mark.parametrize(
    ("rep", "shown", "other", "expected"),
    [
        (LINE, _f(6, 8), _f(3, 4), True),
        (LINE, _f(3, 4), _f(6, 8), True),  # a line in either one's parts
        (LINE, _f(4, 8), _f(3, 6), True),
        (LINE, _f(12, 24), _f(1, 2), False),  # too many ticks
        (STRIP, _f(6, 8), _f(3, 4), True),
        (STRIP, _f(3, 4), _f(6, 8), False),  # its shaded parts aren't whole eighths
        (STRIP, _f(4, 8), _f(3, 6), False),  # eighths don't make sixths
        (STRIP, _f(12, 24), _f(1, 2), True),
        (CIRCLE, _f(6, 8), _f(3, 4), True),
        (CIRCLE, _f(12, 24), _f(1, 2), False),  # too many parts for a circle
        (OTHER, _f(8, 12), _f(2, 3), True),
        (GRID, _f(6, 8), _f(3, 4), True),  # whole columns or rows of 4
        (GRID, _f(12, 24), _f(1, 2), False),
        (GROUP, _f(2, 6), _f(1, 3), True),
        (GROUP, _f(12, 24), _f(1, 2), False),
        (WALL, _f(6, 8), _f(3, 4), False),
        (NONE, _f(6, 8), _f(3, 4), False),
    ],
)
def test_two_parts(
    rep: Representation, shown: UnreducedFraction, other: UnreducedFraction, expected: bool
) -> None:
    assert two_parts(rep, shown, other) is expected


@pytest.mark.parametrize(
    ("fractions", "equivalent", "expected"),
    [
        (
            # both more than half
            (_f(3, 4), _f(6, 8)),
            True,
            (
                Statement(True, Reason.SAME_AMOUNT),
                (
                    Statement(True, Reason.SAME_SIDE),
                    Statement(False, Reason.SHADED_COUNTS),
                    Statement(False, Reason.PART_COUNTS),
                ),
            ),
        ),
        (
            # half: neither more nor less
            (_f(1, 2), _f(2, 4)),
            True,
            (
                Statement(True, Reason.SAME_AMOUNT),
                (
                    Statement(True, Reason.MORE_SHADED),
                    Statement(False, Reason.SHADED_COUNTS),
                    Statement(False, Reason.PART_COUNTS),
                ),
            ),
        ),
        (
            # the same top number
            (_f(3, 4), _f(3, 8)),
            False,
            (
                Statement(False, Reason.DIFFERENT_AMOUNT),
                (
                    Statement(False, Reason.PART_COUNTS),
                    Statement(True, Reason.SAME_AMOUNT),
                    Statement(True, Reason.SAME_SHADED),
                ),
            ),
        ),
        (
            # both more than half
            (_f(3, 4), _f(5, 8)),
            False,
            (
                Statement(False, Reason.DIFFERENT_AMOUNT),
                (
                    Statement(False, Reason.PART_COUNTS),
                    Statement(True, Reason.SAME_AMOUNT),
                    Statement(True, Reason.SAME_SIDE),
                ),
            ),
        ),
        (
            # the same top number and both less than half: two of the three seeming reasons
            (_f(1, 3), _f(1, 4)),
            False,
            (
                Statement(False, Reason.DIFFERENT_AMOUNT),
                (
                    Statement(False, Reason.PART_COUNTS),
                    Statement(True, Reason.SAME_AMOUNT),
                    Statement(True, Reason.SAME_SHADED),
                ),
            ),
        ),
        (
            # neither, so "more is shaded" fills in
            (_f(1, 2), _f(3, 4)),
            False,
            (
                Statement(False, Reason.DIFFERENT_AMOUNT),
                (
                    Statement(False, Reason.PART_COUNTS),
                    Statement(True, Reason.SAME_AMOUNT),
                    Statement(True, Reason.MORE_SHADED),
                ),
            ),
        ),
    ],
)
def test_statements(
    fractions: Pair,
    equivalent: bool,
    expected: tuple[Statement, tuple[Statement, ...]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sample_first(monkeypatch)

    assert statements(fractions, equivalent) == expected


@pytest.mark.parametrize(
    ("equivalent", "expected"),
    [
        (True, [Claim.SAME, Claim.MORE_TOP]),
        (False, [Claim.DIFFERENT, Claim.SAME_TOP]),
    ],
)
def test_claims_for(equivalent: bool, expected: list[Claim]) -> None:
    assert claims_for(equivalent) == expected
