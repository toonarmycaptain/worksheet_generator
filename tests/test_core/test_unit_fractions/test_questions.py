"""
Tests for building unit fractions questions: "All of these" and "None of these" in each of
their cases, one part's wrong fractions, claims of each kind, statements about two models and
three, people's pieces, sums, and each form of equal shares.

Where it's scripted, ``random.choice`` returns the last item, ``random.shuffle`` reverses the
list, so a multiple-choice question's correct option is last, its wrong options in reverse,
``random.sample`` takes the first items, and ``random.random`` returns the case's number, or
its numbers in turn: 0.0 makes every "one time in n" happen, 0.99 none.
"""

from fractions import Fraction

import pytest

from core.drawn_objects import DrawnObject
from core.fraction_models.area_models import AreaModel, Circle, RadialPartition, Split, Strip
from core.fraction_models.object_groups import ObjectGroup
from core.question import FreeResponse, MultipleChoice, Question
from core.unit_fractions.data import (
    ALL_CAN,
    NONE_CAN,
    ClaimForm,
    ClaimKind,
    ClaimQuestionData,
    Comparison,
    Equation,
    Figures,
    ModelClaim,
    OnePartForm,
    OnePartQuestionData,
    PairFlaw,
    PartsClaim,
    PieceClaim,
    Reason,
    Representation,
    SharesForm,
    SharesQuestionData,
    Statement,
    StatementForm,
    StatementQuestionData,
    SumForm,
    SumQuestionData,
    UnitSum,
    Verdict,
)
from core.unit_fractions.figures import FigureKind, piece_of_hexagon, uncut, unequal, ways
from core.unit_fractions.pictures import two_rows, wide_grid
from core.unit_fractions.questions import (
    cannot_question,
    claim_question,
    compare_question,
    divide_part_question,
    divide_question,
    fraction_sum_question,
    models_statement,
    one_part_question,
    pair_question,
    parts_question,
    people_statement,
    picture_sum_question,
    shares_statement_question,
    story_question,
    total_question,
    two_ways,
    unit_sum,
    with_every,
    wrong_sums,
)
from core.written_numbers import FractionStyle, UnreducedFraction
from tests.helpers import (
    choose_last,
    random_always_returns,
    random_returns,
    reverse_shuffle,
    sample_first,
)

STRIP, GRID, CIRCLE, OTHER, GROUP, NONE = Representation
SQUARE, RECTANGLE, TRIANGLE, HEXAGON, CIRCLE_FIGURE = FigureKind
STACKED = FractionStyle.STACKED
# A strip of 4 and of 5 unequal parts, as ``uneven_sizes`` makes them, unshuffled
FOUR_UNEVEN = (Fraction(1, 6), Fraction(2, 9), Fraction(5, 18), Fraction(1, 3))
FIVE_UNEVEN = (Fraction(2, 15), Fraction(1, 6), Fraction(1, 5), Fraction(7, 30), Fraction(4, 15))
THREE_UNEVEN = (Fraction(2, 9), Fraction(1, 3), Fraction(4, 9))


def _f(numerator: int, denominator: int) -> UnreducedFraction:
    """Return a fraction as written."""
    return UnreducedFraction(numerator, denominator, STACKED)


def _strip(parts: int, *shaded: int) -> AreaModel:
    """Return a strip of ``parts`` equal parts, those numbered in ``shaded`` shaded."""
    return AreaModel(Strip((Fraction(1, parts),) * parts), frozenset(shaded))


def _cut(kind: FigureKind, parts: int, description: str) -> Split:
    """Return the way ``ways`` cuts a figure of ``kind`` into ``parts`` that ``description``
    describes."""
    return next(way.split for way in ways(kind, parts) if way.description == description)


def _shaded(split: Split, *shaded: int) -> AreaModel:
    """Return ``split`` with the parts numbered in ``shaded`` shaded."""
    return AreaModel(split, frozenset(shaded))


@pytest.fixture(autouse=True)
def _scripted(monkeypatch: pytest.MonkeyPatch) -> None:
    """Script ``random`` as the module docstring describes, but for ``random.random``."""
    choose_last(monkeypatch)
    reverse_shuffle(monkeypatch)
    sample_first(monkeypatch)


@pytest.mark.parametrize(
    ("drawn", "more_right", "last", "expected"),
    [
        # no last choice: the right one and every wrong one
        (0.99, [], None, MultipleChoice((3, 2, 1, 0), frozenset({3}))),
        # "None of these", right: three wrong ones before it
        (0.0, [], None, MultipleChoice((3, 2, 1, "None of these"), frozenset({3}))),
        # "All of these", right, with two more right choices
        (0.0, [4, 5], None, MultipleChoice((5, 4, 0, "All of these"), frozenset({3}))),
        # "None of these", wrong: the right one beside the first two wrong ones
        ([0.0, 0.99], [], None, MultipleChoice((2, 1, 0, "None of these"), frozenset({2}))),
        # "All of these", wrong
        ([0.0, 0.0, 0.99], [4, 5], None, MultipleChoice((2, 1, 0, "All of these"), frozenset({2}))),
        # a cannot question's own words: the second, right when no choice is
        (
            [0.0, 0.99, 0.0],
            [4, 5],
            (NONE_CAN, ALL_CAN),
            MultipleChoice((3, 2, 1, ALL_CAN), frozenset({3})),
        ),
    ],
)
def test_with_every(
    drawn: float | list[float],
    more_right: list[int],
    last: tuple[str, str] | None,
    expected: MultipleChoice[int | str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A last choice comes now and then, and answers the question half the time."""
    if isinstance(drawn, list):
        random_returns(monkeypatch, drawn)
    else:
        random_always_returns(monkeypatch, drawn)

    if last is None:
        assert with_every(0, [1, 2, 3], more_right) == expected
    else:
        assert with_every(0, [1, 2, 3], more_right, last) == expected


@pytest.mark.parametrize(
    ("rep", "parts", "form", "choices", "drawn", "expected"),
    [
        (
            # written: nothing shaded unless it asks what's shaded
            STRIP,
            7,
            OnePartForm.EACH,
            False,
            0.99,
            Question(OnePartQuestionData(_strip(7), OnePartForm.EACH, _f(1, 7)), FreeResponse()),
        ),
        (
            # the rest, one part more and flipped; a strip's 6 cut lines are one part fewer, so
            # not counted
            STRIP,
            7,
            OnePartForm.SHADED,
            True,
            0.99,
            Question(
                OnePartQuestionData(_strip(7, 0), OnePartForm.SHADED, _f(1, 7)),
                MultipleChoice((_f(6, 7), _f(1, 8), _f(7, 1), _f(1, 7)), frozenset({3})),
            ),
        ),
        (
            # a circle cut by 3 lines through its middle: 1/3 among the wrong ones
            CIRCLE,
            6,
            OnePartForm.TOLD,
            True,
            0.99,
            Question(
                OnePartQuestionData(
                    AreaModel(RadialPartition(Circle(), (Fraction(1, 6),) * 6)),
                    OnePartForm.TOLD,
                    _f(1, 6),
                ),
                MultipleChoice((_f(5, 6), _f(1, 3), _f(6, 1), _f(1, 6)), frozenset({3})),
            ),
        ),
        (
            # halves have no rest of the whole but the other half, so the whole fills in
            GROUP,
            2,
            OnePartForm.EACH,
            True,
            0.99,
            Question(
                OnePartQuestionData(
                    ObjectGroup(DrawnObject.XYLOPHONE, 2, 2, frozenset()),
                    OnePartForm.EACH,
                    _f(1, 2),
                ),
                MultipleChoice((_f(2, 2), _f(1, 3), _f(2, 1), _f(1, 2)), frozenset({3})),
            ),
        ),
        (
            # "None of these", right: one part fewer, the rest and flipped
            STRIP,
            7,
            OnePartForm.EACH,
            True,
            0.0,
            Question(
                OnePartQuestionData(_strip(7), OnePartForm.EACH, _f(1, 7)),
                MultipleChoice((_f(6, 7), _f(1, 6), _f(7, 1), "None of these"), frozenset({3})),
            ),
        ),
    ],
)
def test_one_part_question(
    rep: Representation,
    parts: int,
    form: OnePartForm,
    choices: bool,
    drawn: float,
    expected: Question[OnePartQuestionData, object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A one part question asks for 1 over the parts, its wrong choices the usual mistakes."""
    random_always_returns(monkeypatch, drawn)

    assert one_part_question(rep, parts, form, STACKED, choices) == expected


@pytest.mark.parametrize(
    ("kind", "parts", "expected"),
    [
        (
            # a square drawn uncut, and every way to cut it into fourths
            SQUARE,
            4,
            Question(
                OnePartQuestionData(
                    AreaModel(uncut(SQUARE)),
                    OnePartForm.DIVIDE,
                    _f(1, 4),
                    ("4 columns", "2 rows of 2", "4 rows", "4 triangles, along both diagonals"),
                ),
                FreeResponse(),
            ),
        ),
        (
            # a circle, cut from its centre
            CIRCLE_FIGURE,
            8,
            Question(
                OnePartQuestionData(
                    AreaModel(RadialPartition(Circle(), (Fraction(1),))),
                    OnePartForm.DIVIDE,
                    _f(1, 8),
                    ("8 parts, from the centre",),
                ),
                FreeResponse(),
            ),
        ),
    ],
)
def test_divide_part_question(
    kind: FigureKind, parts: int, expected: Question[OnePartQuestionData, FreeResponse]
) -> None:
    """A divide question shows its figure uncut, and describes the ways to cut it."""
    assert divide_part_question(kind, parts, STACKED) == expected


@pytest.mark.parametrize(
    ("rep", "kind", "choices", "expected"),
    [
        (
            # right: correct because 1 of 4 equal parts is shaded; offered beside unequal parts
            STRIP,
            ClaimKind.RIGHT,
            True,
            Question(
                ClaimQuestionData(
                    _strip(4, 0),
                    "Ana",
                    _f(1, 4),
                    ClaimKind.RIGHT,
                    ClaimForm.SAYS,
                    (Reason.EQUAL_PARTS, Reason.UNEQUAL_PARTS),
                    Verdict(True, Reason.EQUAL_PARTS),
                ),
                MultipleChoice(
                    (
                        Verdict(False, Reason.UNEQUAL_PARTS),
                        Verdict(False, Reason.EQUAL_PARTS),
                        Verdict(True, Reason.UNEQUAL_PARTS),
                        Verdict(True, Reason.EQUAL_PARTS),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # the unshaded parts counted, 1/3: incorrect, because 1 of 4 equal parts is shaded
            STRIP,
            ClaimKind.UNSHADED,
            True,
            Question(
                ClaimQuestionData(
                    _strip(4, 0),
                    "Ana",
                    _f(1, 3),
                    ClaimKind.UNSHADED,
                    ClaimForm.SAYS,
                    (Reason.EQUAL_PARTS, Reason.UNEQUAL_PARTS),
                    Verdict(False, Reason.EQUAL_PARTS),
                ),
                MultipleChoice(
                    (
                        Verdict(False, Reason.UNEQUAL_PARTS),
                        Verdict(True, Reason.UNEQUAL_PARTS),
                        Verdict(True, Reason.EQUAL_PARTS),
                        Verdict(False, Reason.EQUAL_PARTS),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # unequal parts, the largest shaded, which isn't 1/4: the wrong reason the unshaded
            # parts
            STRIP,
            ClaimKind.UNEQUAL,
            True,
            Question(
                ClaimQuestionData(
                    AreaModel(Strip(FOUR_UNEVEN), frozenset({3})),
                    "Ana",
                    _f(1, 4),
                    ClaimKind.UNEQUAL,
                    ClaimForm.SAYS,
                    (Reason.UNEQUAL_PARTS, Reason.UNSHADED),
                    Verdict(False, Reason.UNEQUAL_PARTS),
                ),
                MultipleChoice(
                    (
                        Verdict(False, Reason.UNSHADED),
                        Verdict(True, Reason.UNSHADED),
                        Verdict(True, Reason.UNEQUAL_PARTS),
                        Verdict(False, Reason.UNEQUAL_PARTS),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # a group's objects are never called unequal: the wrong reason is the unshaded ones
            GROUP,
            ClaimKind.RIGHT,
            False,
            Question(
                ClaimQuestionData(
                    ObjectGroup(DrawnObject.XYLOPHONE, 4, 4, frozenset({0})),
                    "Ana",
                    _f(1, 4),
                    ClaimKind.RIGHT,
                    ClaimForm.SAYS,
                    (Reason.EQUAL_PARTS, Reason.UNSHADED),
                    Verdict(True, Reason.EQUAL_PARTS),
                ),
                FreeResponse(),
            ),
        ),
    ],
)
def test_claim_question(
    rep: Representation,
    kind: ClaimKind,
    choices: bool,
    expected: Question[ClaimQuestionData, object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A claim offers the right reason and a wrong one; its choices are each verdict with each."""
    random_always_returns(monkeypatch, 0.99)

    assert claim_question(rep, 4, kind, "Ana", STACKED, choices) == expected


@pytest.mark.parametrize(
    ("rep", "parts", "drawn", "expected"),
    [
        (
            # two models: the true statement about the equal one, three false ones of four
            STRIP,
            5,
            0.99,
            Question(
                StatementQuestionData(
                    StatementForm.MODELS,
                    (AreaModel(Strip(FIVE_UNEVEN), frozenset({4})), _strip(5, 0)),
                    ("X", "Y"),
                    None,
                    STACKED,
                    Statement(ModelClaim.EQUAL_IS, 1),
                ),
                MultipleChoice(
                    (
                        Statement(ModelClaim.EQUAL_NOT, 1),
                        Statement(ModelClaim.COUNT_ONLY, 0),
                        Statement(ModelClaim.BOTH_SAME, 0),
                        Statement(ModelClaim.EQUAL_IS, 1),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # three models, two of them equal with different parts shaded: "All of these" after
            # the true statement about each
            STRIP,
            3,
            0.0,
            Question(
                StatementQuestionData(
                    StatementForm.MODELS,
                    (
                        AreaModel(Strip(THREE_UNEVEN), frozenset({2})),
                        _strip(3, 1),
                        _strip(3, 0),
                    ),
                    ("X", "Y", "Z"),
                    None,
                    STACKED,
                    Statement(ModelClaim.UNEQUAL_NOT, 0),
                ),
                MultipleChoice(
                    (
                        Statement(ModelClaim.EQUAL_IS, 2),
                        Statement(ModelClaim.EQUAL_IS, 1),
                        Statement(ModelClaim.UNEQUAL_NOT, 0),
                        "All of these",
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # three models, two of them unequal, their rows split differently; each statement
            # about the last model of its kind
            GRID,
            4,
            [0.0, 0.99, 0.99, 0.99],
            Question(
                StatementQuestionData(
                    StatementForm.MODELS,
                    (
                        AreaModel(two_rows(3, 1), frozenset({3})),
                        AreaModel(two_rows(1, 3), frozenset({3})),
                        AreaModel(wide_grid(2, 2), frozenset({0})),
                    ),
                    ("X", "Y", "Z"),
                    None,
                    STACKED,
                    Statement(ModelClaim.EQUAL_IS, 2),
                ),
                MultipleChoice(
                    (
                        Statement(ModelClaim.EQUAL_NOT, 2),
                        Statement(ModelClaim.COUNT_ONLY, 1),
                        Statement(ModelClaim.BOTH_SAME, 1),
                        Statement(ModelClaim.EQUAL_IS, 2),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
    ],
)
def test_models_statement(
    rep: Representation,
    parts: int,
    drawn: float | list[float],
    expected: Question[StatementQuestionData, object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Models of one whole, equal and not, each statement about a model of its kind."""
    if isinstance(drawn, list):
        random_returns(monkeypatch, drawn)
    else:
        random_always_returns(monkeypatch, drawn)

    assert models_statement(rep, parts, STACKED, True) == expected


def test_people_statement(monkeypatch: pytest.MonkeyPatch) -> None:
    """Three pizzas, two cut equally and one into unequal pieces, the largest eaten: the true
    statement about the first, the pieces left over about the second, the largest about the
    third."""
    random_always_returns(monkeypatch, 0.99)
    pizza = DrawnObject.PIZZA
    quarters = RadialPartition(Circle(), (Fraction(1, 4),) * 4)

    assert people_statement(CIRCLE, (2, 3, 4), ("Ana", "Ben", "Cy"), STACKED, True) == Question(
        StatementQuestionData(
            StatementForm.PEOPLE,
            (
                AreaModel(quarters, frozenset({0}), look=pizza),
                AreaModel(quarters, frozenset({0}), look=pizza),
                AreaModel(RadialPartition(Circle(), THREE_UNEVEN), frozenset({2}), look=pizza),
            ),
            ("Ana", "Ben", "Cy"),
            pizza,
            STACKED,
            Statement(PieceClaim.EQUAL, 0),
        ),
        MultipleChoice(
            (
                Statement(PieceClaim.LARGEST, 2),
                Statement(PieceClaim.FLIPPED, 1),
                Statement(PieceClaim.LEFT_OVER, 1),
                Statement(PieceClaim.EQUAL, 0),
            ),
            frozenset({3}),
        ),
    )


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        # every part, the top number as the unit, the fraction repeated; the unshaded parts
        # (1 term) are too few to write as a sum
        (_f(3, 4), (UnitSum(_f(1, 4), 4), UnitSum(_f(1, 3), 3), UnitSum(_f(3, 4), 4))),
        # a whole: every part and the top number as the unit are the right sum, so one term short
        (_f(4, 4), (UnitSum(_f(4, 4), 4), UnitSum(_f(4, 1), 4), UnitSum(_f(1, 4), 3))),
        # halves run short, so thirds fill in
        (_f(2, 2), (UnitSum(_f(2, 2), 2), UnitSum(_f(2, 1), 2), UnitSum(_f(1, 3), 2))),
    ],
)
def test_wrong_sums(given: UnreducedFraction, expected: tuple[UnitSum, ...]) -> None:
    """Three wrong sums, never the right one."""
    assert wrong_sums(given) == expected


def test_unit_sum() -> None:
    """3/4 is three fourths added."""
    assert unit_sum(_f(3, 4)) == UnitSum(_f(1, 4), 3)


@pytest.mark.parametrize(
    ("drawn", "expected"),
    [
        (
            # the fraction a picture shows, its first parts shaded
            0.99,
            Question(
                SumQuestionData(
                    SumForm.PICTURE, _f(3, 4), _strip(4, 0, 1, 2), None, None, UnitSum(_f(1, 4), 3)
                ),
                MultipleChoice(
                    (
                        UnitSum(_f(3, 4), 4),
                        UnitSum(_f(1, 3), 3),
                        UnitSum(_f(1, 4), 4),
                        UnitSum(_f(1, 4), 3),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
    ],
)
def test_picture_sum_question(
    drawn: float, expected: Question[SumQuestionData, object], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A picture's shaded fraction as a sum of unit fractions."""
    random_always_returns(monkeypatch, drawn)

    assert picture_sum_question(STRIP, _f(3, 4), True) == expected


def test_fraction_sum_question_none_of_these(monkeypatch: pytest.MonkeyPatch) -> None:
    """A written fraction's sum, "None of these" right after three wrong sums."""
    random_always_returns(monkeypatch, 0.0)

    assert fraction_sum_question(_f(2, 5), True) == Question(
        SumQuestionData(SumForm.FRACTION, _f(2, 5), None, None, None, UnitSum(_f(1, 5), 2)),
        MultipleChoice(
            (UnitSum(_f(2, 5), 5), UnitSum(_f(1, 2), 2), UnitSum(_f(1, 5), 5), "None of these"),
            frozenset({3}),
        ),
    )


def test_total_question(monkeypatch: pytest.MonkeyPatch) -> None:
    """A sum's total: the bottom numbers added, flipped, the terms and bottom added."""
    random_always_returns(monkeypatch, 0.99)

    assert total_question(_f(3, 4), True) == Question(
        SumQuestionData(SumForm.TOTAL, _f(3, 4), None, None, None, _f(3, 4)),
        MultipleChoice((_f(3, 7), _f(4, 3), _f(3, 12), _f(3, 4)), frozenset({3})),
    )


@pytest.mark.parametrize(
    ("drawn", "choices", "tiles", "expected"),
    [
        (
            # the 2x2 of the right unit or 1 over the times and bottom added (1/7), with the
            # right total or the bottom numbers added
            0.99,
            True,
            False,
            Question(
                SumQuestionData(
                    SumForm.STORY,
                    _f(3, 4),
                    None,
                    0,
                    "Ana",
                    Equation(UnitSum(_f(1, 4), 3), _f(3, 4)),
                ),
                MultipleChoice(
                    (
                        Equation(UnitSum(_f(1, 7), 3), _f(3, 21)),
                        Equation(UnitSum(_f(1, 7), 3), _f(3, 7)),
                        Equation(UnitSum(_f(1, 4), 3), _f(3, 12)),
                        Equation(UnitSum(_f(1, 4), 3), _f(3, 4)),
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # the wrong unit 1 over the times (1/3); "None of these" right
            0.0,
            True,
            False,
            Question(
                SumQuestionData(
                    SumForm.STORY,
                    _f(3, 4),
                    None,
                    0,
                    "Ana",
                    Equation(UnitSum(_f(1, 4), 3), _f(3, 4)),
                ),
                MultipleChoice(
                    (
                        Equation(UnitSum(_f(1, 3), 3), _f(3, 9)),
                        Equation(UnitSum(_f(1, 3), 3), _f(3, 3)),
                        Equation(UnitSum(_f(1, 4), 3), _f(3, 12)),
                        "None of these",
                    ),
                    frozenset({3}),
                ),
            ),
        ),
        (
            # on a tiles sheet, the answer is the fraction
            0.99,
            False,
            True,
            Question(
                SumQuestionData(SumForm.STORY, _f(3, 4), None, 0, "Ana", _f(3, 4)), FreeResponse()
            ),
        ),
    ],
)
def test_story_question(
    drawn: float,
    choices: bool,
    tiles: bool,
    expected: Question[SumQuestionData, object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A story's equation, or on a tiles sheet its fraction."""
    random_always_returns(monkeypatch, drawn)

    assert story_question(_f(3, 4), 0, "Ana", choices, tiles) == expected


def test_two_ways() -> None:
    """Two ways of cutting a figure, the second's parts another shape than the first's."""
    found = two_ways(SQUARE, 4)

    assert [way.description for way in found] == ["4 triangles, along both diagonals", "4 rows"]


def _pair(kind: FigureKind, parts: int, first: str, second: str) -> Figures:
    """Return a right pair: a figure cut the ways ``first`` and ``second`` describe, the first
    part of each shaded."""
    return Figures((_shaded(_cut(kind, parts, first), 0), _shaded(_cut(kind, parts, second), 0)))


def test_pair_question(monkeypatch: pytest.MonkeyPatch) -> None:
    """The right pair beside three flawed ones: shaded differently, cut unequally, and
    different sizes; worded with 1/4."""
    random_always_returns(monkeypatch, 0.99)
    diagonals = _cut(RECTANGLE, 4, "4 triangles, along both diagonals")
    lopsided = unequal(RECTANGLE, 4)  # cut along its diagonal and between its squares
    right = _pair(SQUARE, 4, "4 triangles, along both diagonals", "4 rows")

    assert pair_question([SQUARE], [SQUARE, RECTANGLE], 4, "Ana", STACKED) == Question(
        SharesQuestionData(
            SharesForm.PAIR, "figure", "Ana", 4, (), (), (_f(1, 4),), (), (), STACKED, (right,)
        ),
        MultipleChoice(
            (
                Figures((_shaded(diagonals, 0), _shaded(diagonals, 0, 1)), flaw=PairFlaw.AMOUNT),
                Figures((_shaded(diagonals, 0), _shaded(lopsided, 3)), flaw=PairFlaw.UNEQUAL),
                Figures(
                    (_shaded(diagonals, 0), _shaded(diagonals, 0)),
                    (Fraction(1), Fraction(2, 3)),
                    PairFlaw.SIZES,
                ),
                right,
            ),
            frozenset({3}),
        ),
    )


def test_pair_question_all_of_these(monkeypatch: pytest.MonkeyPatch) -> None:
    """Three right pairs, each a square cut two other ways, before "All of these"; worded with
    equal areas."""
    random_always_returns(monkeypatch, 0.0)
    pairs = (
        _pair(SQUARE, 4, "4 columns", "4 rows"),
        _pair(SQUARE, 4, "4 columns", "2 rows of 2"),
        _pair(SQUARE, 4, "4 triangles, along both diagonals", "4 rows"),
    )

    assert pair_question([SQUARE], [SQUARE], 4, "Ana", STACKED) == Question(
        SharesQuestionData(SharesForm.PAIR, "figure", "Ana", 4, (), (), (), (), (), STACKED, pairs),
        MultipleChoice((*pairs, "All of these"), frozenset({3})),
    )


def test_pair_question_none_of_these(monkeypatch: pytest.MonkeyPatch) -> None:
    """A square cut into fifths has no two other ways, so "None of these" follows three flawed
    pairs, and there is no right pair."""
    random_always_returns(monkeypatch, 0.0)
    rows = _cut(SQUARE, 5, "5 rows")

    question = pair_question([SQUARE], [SQUARE], 5, "Ana", STACKED)

    assert question.data.answer == ()
    assert question.response == MultipleChoice(
        (
            Figures((_shaded(rows, 0, 1), _shaded(rows, 0)), flaw=PairFlaw.AMOUNT),
            Figures((_shaded(unequal(SQUARE, 5), 4), _shaded(rows, 0)), flaw=PairFlaw.UNEQUAL),
            Figures(
                (_shaded(rows, 0), _shaded(rows, 0)), (Fraction(2, 3), Fraction(1)), PairFlaw.SIZES
            ),
            "None of these",
        ),
        frozenset({3}),
    )


def test_piece_of_hexagon() -> None:
    """A hexagon cut into 6 triangles, 2 of them removed: a piece of 4."""
    split, removed = piece_of_hexagon()

    assert (split.parts, len(removed)) == (6, 2)


def test_divide_question() -> None:
    """A square cut into fourths one way, beside it uncut; the key the other ways."""
    shown = _cut(SQUARE, 4, "4 triangles, along both diagonals")

    assert divide_question(SQUARE, 4, "Ana", STACKED) == Question(
        SharesQuestionData(
            SharesForm.DIVIDE,
            "square",
            "Ana",
            4,
            (_shaded(shown, 0), AreaModel(uncut(SQUARE))),
            (),
            (),
            (),
            (),
            STACKED,
            ("4 columns", "2 rows of 2", "4 rows"),
        ),
        FreeResponse(),
    )


@pytest.mark.parametrize(
    ("drawn", "options"),
    [
        # the unshaded parts counted, flipped, and both shaded parts over one figure's
        (0.99, (_f(1, 3), _f(4, 1), _f(2, 4), _f(1, 4))),
        # the answer's top number shared on top: both figures' parts counted (1/8) in place of
        # flipped; "None of these" right
        (0.0, (_f(1, 3), _f(2, 4), _f(1, 8), "None of these")),
    ],
)
def test_parts_question(
    drawn: float, options: tuple[UnreducedFraction | str, ...], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two squares cut different ways: each shaded part is 1/4 of its square."""
    random_always_returns(monkeypatch, drawn)
    pictures = (
        _shaded(_cut(SQUARE, 4, "4 triangles, along both diagonals"), 0),
        _shaded(_cut(SQUARE, 4, "4 rows"), 0),
    )

    assert parts_question(SQUARE, 4, "Ana", STACKED, True) == Question(
        SharesQuestionData(
            SharesForm.PARTS, "square", "Ana", 4, pictures, (), (), (), (), STACKED, _f(1, 4)
        ),
        MultipleChoice(options, frozenset({3})),
    )


def test_shares_statement_question(monkeypatch: pytest.MonkeyPatch) -> None:
    """Triangular and rectangular parts of two squares: each is 1/4 of a square."""
    random_always_returns(monkeypatch, 0.99)
    pictures = (
        AreaModel(_cut(SQUARE, 4, "4 triangles, along both diagonals")),
        AreaModel(_cut(SQUARE, 4, "4 rows")),
    )

    assert shares_statement_question(SQUARE, 4, "Ana", STACKED, True) == Question(
        SharesQuestionData(
            SharesForm.STATEMENT,
            "square",
            "Ana",
            4,
            pictures,
            (),
            (),
            ("triangular", "rectangular"),
            (),
            STACKED,
            PartsClaim.SAME,
        ),
        MultipleChoice(
            (
                PartsClaim.SECOND_LARGER,
                PartsClaim.FIRST_LARGER,
                PartsClaim.DOUBLED,
                PartsClaim.SAME,
            ),
            frozenset({3}),
        ),
    )


def _cannot(candidates: tuple[AreaModel, ...], odd_at: tuple[int, ...]) -> SharesQuestionData:
    """Return a cannot question about fourths of a square, shown cut along both diagonals."""
    shown = _shaded(_cut(SQUARE, 4, "4 triangles, along both diagonals"), 0)
    return SharesQuestionData(
        SharesForm.CANNOT, "square", "Ana", 4, (shown,), (), (), (), candidates, STACKED, odd_at
    )


@pytest.mark.parametrize(
    ("choices", "other_parts", "drawn", "expected_at", "last"),
    [
        # written: four figures, the odd one cut unequally (its parts reversed by the shuffle)
        (False, (2, 8), 0.99, "first", None),
        # multiple choice: the odd one last
        (True, (2, 8), 0.99, "last", None),
        # every figure can be one of them: "All of them can" right after three cut equally
        (True, (), [0.0, 0.0], "none", ALL_CAN),
    ],
)
def test_cannot_question(
    choices: bool,
    other_parts: tuple[int, ...],
    drawn: float | list[float],
    expected_at: str,
    last: str | None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Three figures cut other ways, and an odd one cut unequally, or none."""
    if isinstance(drawn, list):
        random_returns(monkeypatch, drawn)
    else:
        random_always_returns(monkeypatch, drawn)
    alike = [
        _shaded(_cut(SQUARE, 4, "4 rows"), 0),
        _shaded(_cut(SQUARE, 4, "2 rows of 2"), 0),
        _shaded(_cut(SQUARE, 4, "4 columns"), 0),
    ]
    odd = _shaded(unequal(SQUARE, 4), 3)  # cut from a point off its centre

    question = cannot_question(SQUARE, 4, other_parts, "Ana", STACKED, choices)

    if expected_at == "first":
        assert question == Question(_cannot((odd, *alike), (0,)), FreeResponse())
    elif expected_at == "last":
        assert question == Question(
            _cannot((*alike, odd), (3,)), MultipleChoice((*alike, odd), frozenset({3}))
        )
    else:
        assert question == Question(
            _cannot(tuple(alike), ()), MultipleChoice((*alike, last), frozenset({3}))
        )


def test_cannot_question_none_of_them_can(monkeypatch: pytest.MonkeyPatch) -> None:
    """Three odd figures, cut into halves or eighths, before "None of them can"."""
    random_always_returns(monkeypatch, 0.0)
    odd = (
        _shaded(_cut(SQUARE, 2, "2 rows"), 0),
        _shaded(_cut(SQUARE, 2, "2 columns"), 0),
        _shaded(_cut(SQUARE, 8, "4 small squares, each cut along a diagonal"), 0),
    )

    assert cannot_question(SQUARE, 4, (2, 8), "Ana", STACKED, True) == Question(
        _cannot(odd, (0, 1, 2)), MultipleChoice((*odd, NONE_CAN), frozenset({3}))
    )


@pytest.mark.parametrize(
    ("drawn", "second", "sizes", "shaded", "answer"),
    [
        # identical squares cut two ways, 1/4 of each: equal
        (0.0, "4 rows", (Fraction(1), Fraction(1)), (_f(1, 4), _f(1, 4)), Comparison.EQUAL),
        # the second smaller: the first's shaded part greater
        (
            [0.6, 0.0],
            "4 rows",
            (Fraction(1), Fraction(2, 3)),
            (_f(1, 4), _f(1, 4)),
            Comparison.GREATER,
        ),
        # 1/4 and 1/2 of identical squares: less
        (
            [0.99, 0.99],
            "2 triangles, along a diagonal",
            (Fraction(1), Fraction(1)),
            (_f(1, 4), _f(1, 2)),
            Comparison.LESS,
        ),
    ],
)
def test_compare_question(
    drawn: float | list[float],
    second: str,
    sizes: tuple[Fraction, Fraction],
    shaded: tuple[UnreducedFraction, UnreducedFraction],
    answer: Comparison,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Two figures' shaded parts compared; "None of these" last, never right."""
    if isinstance(drawn, list):
        random_returns(monkeypatch, drawn)
    else:
        random_always_returns(monkeypatch, drawn)
    parts = shaded[1].denominator
    pictures = (
        _shaded(_cut(SQUARE, 4, "4 triangles, along both diagonals"), 0),
        _shaded(_cut(SQUARE, parts, second), 0),
    )
    options = (*Comparison, "None of these")

    assert compare_question(SQUARE, 4, (2,), "Ana", STACKED, True) == Question(
        SharesQuestionData(
            SharesForm.COMPARE, "square", "Ana", 4, pictures, sizes, shaded, (), (), STACKED, answer
        ),
        MultipleChoice(options, frozenset({options.index(answer)})),
    )
