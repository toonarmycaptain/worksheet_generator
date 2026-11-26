"""
Tests for the unit fractions worksheet PDFs, rendered from hand-built questions.

The question generator is not used: each question is built with its response, so every form
and picture appears.

Each case's output is stored as text decoded from the PDF, in one file with a section per case:
``goldens/unit_fractions_worksheet_pdf_expecteds.txt``. The text includes every question with
its fractions in their styles, the pictures in a row or one above the other (strips, grids,
circles, figures, groups, seats, pizzas, a figure to divide), the labels under models, people
and figures, the sentences to circle words in, two column problems side by side and wide ones
alone, the lettered choices in rows and wrapped, the lettered figures and pairs, a written last
choice after them, the answer lines, the answer bank, the pattern, the answer key and the page
breaks. To regenerate sections after an intended change, uncomment the ``write_section`` lines
in ``test_pdf_draws_the_expected_text`` and run it (``-k`` selects cases).
"""

from collections.abc import Sequence
from fractions import Fraction

import pytest

from core.drawn_objects import DrawnObject
from core.fraction_models.area_models import AreaModel, Circle, RadialPartition, Split, Strip
from core.fraction_models.object_groups import ObjectGroup
from core.question import FreeResponse, MultipleChoice, Question
from core.unit_fractions.data import (
    ALL_OF_THESE,
    NONE_CAN,
    NONE_OF_THESE,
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
    SharesForm,
    SharesQuestionData,
    Statement,
    StatementForm,
    StatementQuestionData,
    SumForm,
    SumQuestionData,
    UnitFractionsQuestion,
    UnitSum,
    Verdict,
)
from core.unit_fractions.figures import FigureKind, uncut, ways
from core.written_numbers import FractionStyle, UnreducedFraction
from tests.helpers import GOLDENS, pdf_text, read_sections, render_unit_fractions

EXPECTED = GOLDENS / "unit_fractions_worksheet_pdf_expecteds.txt"
STACKED, SLASH, SLANTED = FractionStyle
SQUARE, RECTANGLE = FigureKind.SQUARE, FigureKind.RECTANGLE
UNEVEN = (Fraction(2, 9), Fraction(1, 3), Fraction(4, 9))


def _f(numerator: int, denominator: int, style: FractionStyle = STACKED) -> UnreducedFraction:
    """Return a fraction as written."""
    return UnreducedFraction(numerator, denominator, style)


def _strip(parts: int, *shaded: int) -> AreaModel:
    """Return a strip of ``parts`` equal parts, those numbered in ``shaded`` shaded."""
    return AreaModel(Strip((Fraction(1, parts),) * parts), frozenset(shaded))


def _circle(
    sizes: tuple[Fraction, ...], *shaded: int, look: DrawnObject | None = None
) -> AreaModel:
    """Return a circle cut from its centre into ``sizes``, those numbered in ``shaded``
    shaded."""
    return AreaModel(RadialPartition(Circle(), sizes), frozenset(shaded), look=look)


def _cut(kind: FigureKind, parts: int, description: str, *shaded: int) -> AreaModel:
    """Return a figure cut the way ``description`` describes, those numbered in ``shaded``
    shaded."""
    split: Split = next(way.split for way in ways(kind, parts) if way.description == description)
    return AreaModel(split, frozenset(shaded))


def _shares(
    form: SharesForm,
    answer: (
        UnreducedFraction
        | tuple[Figures, ...]
        | PartsClaim
        | Comparison
        | tuple[int, ...]
        | tuple[str, ...]
    ),
    style: FractionStyle = STACKED,
    pictures: tuple[AreaModel, ...] = (),
    sizes: tuple[Fraction, ...] = (),
    shaded: tuple[UnreducedFraction, ...] = (),
    part_names: tuple[str, ...] = (),
    candidates: tuple[AreaModel, ...] = (),
) -> SharesQuestionData:
    """Return an equal shares question about Ana's squares cut into fourths."""
    return SharesQuestionData(
        form, "square", "Ana", 4, pictures, sizes, shaded, part_names, candidates, style, answer
    )


QUARTERS = (Fraction(1, 4),) * 4
DIAGONALS = _cut(SQUARE, 4, "4 triangles, along both diagonals", 0)
ROWS = _cut(SQUARE, 4, "4 rows", 0)
COLUMNS = _cut(SQUARE, 4, "4 columns", 0)
HALVES = _cut(SQUARE, 2, "2 rows", 0)
LOPSIDED = AreaModel(Strip(UNEVEN), frozenset({2}))
THREE_MODELS = StatementQuestionData(
    StatementForm.MODELS,
    (_strip(3, 1), LOPSIDED, _strip(3, 0)),
    ("R", "S", "T"),
    None,
    SLASH,
    Statement(ModelClaim.EQUAL_IS, 0),
)
PEOPLE = StatementQuestionData(
    StatementForm.PEOPLE,
    (
        _circle(QUARTERS, 0, look=DrawnObject.PIZZA),
        _circle((Fraction(1, 3),) * 3, 0, look=DrawnObject.PIZZA),
        _circle(UNEVEN, 2, look=DrawnObject.PIZZA),
    ),
    ("Ana", "Ben", "Cy"),
    DrawnObject.PIZZA,
    STACKED,
    Statement(PieceClaim.EQUAL, 0),
)
CLAIM = ClaimQuestionData(
    _strip(4, 0),
    "Ana",
    _f(1, 3),
    ClaimKind.UNSHADED,
    ClaimForm.PART,
    (Reason.UNSHADED, Reason.EQUAL_PARTS),
    Verdict(False, Reason.EQUAL_PARTS),
)
SEATS = SumQuestionData(
    SumForm.PICTURE,
    _f(3, 8),
    ObjectGroup(DrawnObject.SEAT, 8, 8, frozenset({1, 4, 6})),
    None,
    None,
    UnitSum(_f(1, 8), 3),
)
STATEMENT = _shares(
    SharesForm.STATEMENT,
    PartsClaim.SAME,
    pictures=(AreaModel(DIAGONALS.split), AreaModel(ROWS.split)),
    part_names=("triangular", "rectangular"),
)
COMPARE = _shares(
    SharesForm.COMPARE,
    Comparison.LESS,
    pictures=(DIAGONALS, HALVES),
    sizes=(Fraction(1), Fraction(1)),
    shaded=(_f(1, 4), _f(1, 2)),
)

WRITTEN: list[UnitFractionsQuestion] = [
    Question(OnePartQuestionData(_strip(7, 0), OnePartForm.SHADED, _f(1, 7)), FreeResponse()),
    Question(
        OnePartQuestionData(
            AreaModel(uncut(RECTANGLE)), OnePartForm.DIVIDE, _f(1, 5, SLANTED), ("5 columns",)
        ),
        FreeResponse(),
    ),
    Question(
        OnePartQuestionData(
            ObjectGroup(DrawnObject.BALL, 6, 6, frozenset()), OnePartForm.TOLD, _f(1, 6)
        ),
        FreeResponse(),
    ),
    Question(
        OnePartQuestionData(_circle((Fraction(1, 8),) * 8), OnePartForm.EACH, _f(1, 8, SLASH)),
        FreeResponse(),
    ),
    Question(CLAIM, FreeResponse()),
    Question(THREE_MODELS, FreeResponse()),
    Question(PEOPLE, FreeResponse()),
    Question(SEATS, FreeResponse()),
    Question(
        SumQuestionData(SumForm.FRACTION, _f(3, 4), None, None, None, UnitSum(_f(1, 4), 3)),
        FreeResponse(),
    ),
    Question(SumQuestionData(SumForm.TOTAL, _f(2, 5), None, None, None, _f(2, 5)), FreeResponse()),
    Question(
        SumQuestionData(
            SumForm.STORY, _f(3, 4), None, 0, "Ben", Equation(UnitSum(_f(1, 4), 3), _f(3, 4))
        ),
        FreeResponse(),
    ),
    Question(
        _shares(
            SharesForm.DIVIDE,
            ("4 columns", "2 rows of 2", "4 rows"),
            pictures=(DIAGONALS, AreaModel(uncut(SQUARE))),
        ),
        FreeResponse(),
    ),
    Question(_shares(SharesForm.PARTS, _f(1, 4), pictures=(DIAGONALS, ROWS)), FreeResponse()),
    Question(STATEMENT, FreeResponse()),
    Question(
        _shares(
            SharesForm.CANNOT,
            (1,),
            pictures=(DIAGONALS,),
            candidates=(ROWS, LOPSIDED, COLUMNS, ROWS),
        ),
        FreeResponse(),
    ),
    Question(COMPARE, FreeResponse()),
]

CHOICES: list[UnitFractionsQuestion] = [
    Question(
        OnePartQuestionData(_strip(7), OnePartForm.EACH, _f(1, 7)),
        MultipleChoice((_f(6, 7), _f(1, 6), _f(7, 1), NONE_OF_THESE), frozenset({3})),
    ),
    Question(
        CLAIM,
        MultipleChoice(
            (
                Verdict(True, Reason.UNSHADED),
                Verdict(False, Reason.UNSHADED),
                Verdict(True, Reason.EQUAL_PARTS),
                Verdict(False, Reason.EQUAL_PARTS),
            ),
            frozenset({3}),
        ),
    ),
    Question(
        THREE_MODELS,
        MultipleChoice(
            (
                Statement(ModelClaim.EQUAL_IS, 2),
                Statement(ModelClaim.UNEQUAL_NOT, 1),
                Statement(ModelClaim.EQUAL_IS, 0),
                ALL_OF_THESE,
            ),
            frozenset({3}),
        ),
    ),
    Question(
        SEATS,
        MultipleChoice(
            (
                UnitSum(_f(1, 8), 8),
                UnitSum(_f(1, 3), 3),
                UnitSum(_f(3, 8), 8),
                UnitSum(_f(1, 8), 3),
            ),
            frozenset({3}),
        ),
    ),
    Question(
        _shares(SharesForm.PAIR, (), shaded=(_f(1, 4),)),
        MultipleChoice(
            (
                Figures((DIAGONALS, _cut(SQUARE, 4, "4 rows", 0, 1)), flaw=PairFlaw.AMOUNT),
                Figures((DIAGONALS, LOPSIDED), flaw=PairFlaw.UNEQUAL),
                Figures((ROWS, ROWS), (Fraction(1), Fraction(2, 3)), PairFlaw.SIZES),
                NONE_OF_THESE,
            ),
            frozenset({3}),
        ),
    ),
    Question(
        _shares(
            SharesForm.CANNOT,
            (0, 1, 2),
            pictures=(DIAGONALS,),
            candidates=(HALVES, LOPSIDED, HALVES),
        ),
        MultipleChoice((HALVES, LOPSIDED, HALVES, NONE_CAN), frozenset({3})),
    ),
    Question(
        STATEMENT,
        MultipleChoice(
            (
                PartsClaim.SECOND_LARGER,
                PartsClaim.FIRST_LARGER,
                PartsClaim.DOUBLED,
                PartsClaim.SAME,
            ),
            frozenset({3}),
        ),
    ),
    Question(
        COMPARE,
        MultipleChoice((*Comparison, NONE_OF_THESE), frozenset({1})),
    ),
]

TILES: list[UnitFractionsQuestion] = [
    Question(OnePartQuestionData(_strip(2), OnePartForm.TOLD, _f(1, 2)), FreeResponse()),
    Question(_shares(SharesForm.PARTS, _f(1, 4), pictures=(DIAGONALS, ROWS)), FreeResponse()),
    Question(SumQuestionData(SumForm.STORY, _f(3, 3), None, 9, "Ben", _f(3, 3)), FreeResponse()),
    Question(SumQuestionData(SumForm.TOTAL, _f(2, 3), None, None, None, _f(2, 3)), FreeResponse()),
]


@pytest.mark.parametrize(
    ("case_name", "questions", "slot_of", "answer_key", "black_and_white", "title", "label"),
    [
        ("written", WRITTEN, None, True, False, "Unit Fractions", "Sheet A"),
        ("choices_black_and_white", CHOICES, None, True, True, "Unit Fractions", "Sheet A"),
        ("tiles", TILES, (0, 1, 6, 7), True, False, "Unit Fractions", "Sheet A"),
        ("other_title_and_label", WRITTEN[:2], None, False, False, "Unit", "Day 2"),
    ],
)
def test_pdf_draws_the_expected_text(
    case_name: str,
    questions: Sequence[UnitFractionsQuestion],
    slot_of: tuple[int, ...] | None,
    answer_key: bool,
    black_and_white: bool,
    title: str,
    label: str,
) -> None:
    """
    The decoded PDF matches this case's section of
    ``unit_fractions_worksheet_pdf_expecteds.txt``.

    One comparison covers each problem's question, its pictures and labels, the sentences under
    them, its lettered choices, figures or pairs and a written last choice after them, its
    answer line, the rows of problems and their page breaks, the answer bank and pattern, the
    answer key with each problem's fractions in their style, the shading's colour, and the
    title and label.
    """
    actual = pdf_text(
        render_unit_fractions(
            questions, slot_of, answer_key, title, label, black_and_white=black_and_white
        )
    )

    # to regenerate, uncomment:
    from tests.helpers import write_section

    write_section(EXPECTED, case_name, actual)
    assert actual == read_sections(EXPECTED).get(case_name)
