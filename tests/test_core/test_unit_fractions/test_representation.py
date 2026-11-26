"""
Tests for what a unit fractions question shows: its question in each form, written and as
multiple choice, the sentences it has the student circle words in, the labels under its
pictures, whether it has an answer line, its key, its choices as written maths, and its tile.
"""

from fractions import Fraction

import pytest

from core.drawn_objects import DrawnObject
from core.fraction_models.area_models import AreaModel, Circle, RadialPartition, Split, Strip
from core.fraction_models.object_groups import ObjectGroup
from core.self_check_tiles import TileQuestion
from core.unit_fractions.data import (
    ClaimForm,
    ClaimKind,
    ClaimQuestionData,
    Comparison,
    Equation,
    Figures,
    ModelClaim,
    OnePartForm,
    OnePartQuestionData,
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
    UnitFractionsQuestionData,
    UnitSum,
    Verdict,
)
from core.unit_fractions.figures import FigureKind, uncut, ways
from core.unit_fractions.representation import (
    answer_line,
    candidate_labels,
    choice_pieces,
    labels,
    question,
    solution,
    tile_answer,
    unit_fractions_tile_question,
    work,
)
from core.written_numbers import FractionStyle, UnreducedFraction, inline

STACKED = FractionStyle.STACKED
SQUARE = FigureKind.SQUARE
UNEVEN = (Fraction(2, 9), Fraction(1, 3), Fraction(4, 9))


def _f(numerator: int, denominator: int) -> UnreducedFraction:
    """Return a fraction as written."""
    return UnreducedFraction(numerator, denominator)


def _strip(parts: int, *shaded: int) -> AreaModel:
    """Return a strip of ``parts`` equal parts, those numbered in ``shaded`` shaded."""
    return AreaModel(Strip((Fraction(1, parts),) * parts), frozenset(shaded))


def _cut(parts: int, description: str) -> Split:
    """Return the way ``description`` describes of cutting a square into ``parts``."""
    return next(way.split for way in ways(SQUARE, parts) if way.description == description)


def _balls(count: int, *shaded: int) -> ObjectGroup:
    """Return a group of ``count`` balls, those numbered in ``shaded`` shaded."""
    return ObjectGroup(DrawnObject.BALL, count, count, frozenset(shaded))


def _pizza(sizes: tuple[Fraction, ...], shaded: int) -> AreaModel:
    """Return a pizza cut into pieces of ``sizes``, the one numbered ``shaded`` eaten."""
    return AreaModel(RadialPartition(Circle(), sizes), frozenset({shaded}), look=DrawnObject.PIZZA)


DIAGONALS = AreaModel(_cut(4, "4 triangles, along both diagonals"), frozenset({0}))
ROWS = AreaModel(_cut(4, "4 rows"), frozenset({0}))
HALVES = AreaModel(_cut(2, "2 rows"), frozenset({0}))
LOPSIDED = AreaModel(Strip(UNEVEN), frozenset({2}))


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
    pictures: tuple[AreaModel, ...] = (),
    sizes: tuple[Fraction, ...] = (),
    shaded: tuple[UnreducedFraction, ...] = (),
    part_names: tuple[str, ...] = (),
    candidates: tuple[AreaModel, ...] = (),
) -> SharesQuestionData:
    """Return an equal shares question about Ana's squares cut into fourths."""
    return SharesQuestionData(
        form,
        "square",
        "Ana",
        4,
        pictures,
        sizes,
        shaded,
        part_names,
        candidates,
        STACKED,
        answer,
    )


def _models(pictures: tuple[AreaModel, ...], letters: tuple[str, ...]) -> StatementQuestionData:
    """Return a models statement question about ``pictures``."""
    return StatementQuestionData(
        StatementForm.MODELS, pictures, letters, None, STACKED, Statement(ModelClaim.EQUAL_IS, 0)
    )


TWO_MODELS = _models((LOPSIDED, _strip(3, 0)), ("R", "T"))
THREE_MODELS = _models((_strip(3, 1), LOPSIDED, _strip(3, 0)), ("R", "S", "T"))
PEOPLE = StatementQuestionData(
    StatementForm.PEOPLE,
    (_pizza((Fraction(1, 4),) * 4, 0), _pizza((Fraction(1, 3),) * 3, 0), _pizza(UNEVEN, 2)),
    ("Ana", "Ben", "Cy"),
    DrawnObject.PIZZA,
    STACKED,
    Statement(PieceClaim.EQUAL, 0),
)
UNSHADED_CLAIM = ClaimQuestionData(
    _strip(4, 0),
    "Ana",
    _f(1, 3),
    ClaimKind.UNSHADED,
    ClaimForm.PART,
    (Reason.UNSHADED, Reason.EQUAL_PARTS),
    Verdict(False, Reason.EQUAL_PARTS),
)
STATEMENT = _shares(
    SharesForm.STATEMENT,
    PartsClaim.SAME,
    pictures=(DIAGONALS, ROWS),
    part_names=("triangular", "rectangular"),
)
COMPARE = _shares(
    SharesForm.COMPARE,
    Comparison.LESS,
    pictures=(DIAGONALS, HALVES),
    sizes=(Fraction(1), Fraction(1)),
    shaded=(_f(1, 4), _f(1, 2)),
)


@pytest.mark.parametrize(
    ("data", "choices", "expected_question", "expected_key"),
    [
        (
            OnePartQuestionData(_strip(4, 0), OnePartForm.SHADED, _f(1, 4)),
            False,
            "The strip is cut into equal parts. What fraction of the strip is shaded?",
            "1/4 (1 of 4 equal parts)",
        ),
        (
            OnePartQuestionData(_balls(3), OnePartForm.EACH, _f(1, 3)),
            True,
            "What fraction of the group of balls is each ball?",
            "1/3 (1 of 3 balls)",
        ),
        (
            OnePartQuestionData(
                AreaModel(RadialPartition(Circle(), (Fraction(1, 6),) * 6)),
                OnePartForm.TOLD,
                _f(1, 6),
            ),
            False,
            "This circle is cut into 6 equal parts. What fraction of the circle is one part?",
            "1/6 (1 of 6 equal parts)",
        ),
        (
            OnePartQuestionData(_balls(5), OnePartForm.TOLD, _f(1, 5)),
            False,
            "There are 5 balls in the group. What fraction of the group is one ball?",
            "1/5 (1 of 5 balls)",
        ),
        (
            # up to three ways in the key
            OnePartQuestionData(
                AreaModel(uncut(SQUARE)),
                OnePartForm.DIVIDE,
                _f(1, 4),
                ("4 columns", "2 rows of 2", "4 rows", "4 triangles, along both diagonals"),
            ),
            False,
            "Divide the square so that each part is 1/4 of it.",
            "4 equal parts, for example: 4 columns; 2 rows of 2; 4 rows.",
        ),
        (
            ClaimQuestionData(
                _strip(4, 0),
                "Ana",
                _f(1, 4),
                ClaimKind.RIGHT,
                ClaimForm.MODEL,
                (Reason.EQUAL_PARTS, Reason.UNEQUAL_PARTS),
                Verdict(True, Reason.EQUAL_PARTS),
            ),
            True,
            "Ana draws the model shown. Ana claims that the model represents 1/4. Which statement "
            "about Ana's claim is true?",
            "Correct, because 1 of the 4 equal parts is shaded.",
        ),
        (
            UNSHADED_CLAIM,
            False,
            "Ana claims that the shaded part represents 1/3 of the whole strip. Is Ana's claim "
            "correct? Circle the words that make the sentence true.",
            "Incorrect, because 1 of the 4 equal parts is shaded: it shows 1/4.",
        ),
        (
            ClaimQuestionData(
                LOPSIDED,
                "Ana",
                _f(1, 3),
                ClaimKind.UNEQUAL,
                ClaimForm.SAYS,
                (Reason.UNEQUAL_PARTS, Reason.PART_COUNT),
                Verdict(False, Reason.UNEQUAL_PARTS),
            ),
            False,
            "Ana says that 1/3 of the strip is shaded. Is Ana's claim correct? Circle the words "
            "that make the sentence true.",
            "Incorrect, because the 3 parts are not all the same size.",
        ),
        (
            # a group's objects: the shaded ball, not part
            ClaimQuestionData(
                _balls(4, 0),
                "Ana",
                _f(1, 3),
                ClaimKind.UNSHADED,
                ClaimForm.PART,
                (Reason.UNSHADED, Reason.EQUAL_PARTS),
                Verdict(False, Reason.EQUAL_PARTS),
            ),
            True,
            "Ana claims that the shaded ball represents 1/3 of the group. Which statement about "
            "Ana's claim is true?",
            "Incorrect, because 1 of the 4 balls is shaded: it shows 1/4.",
        ),
        (
            ClaimQuestionData(
                _balls(2, 0),
                "Ana",
                _f(1, 2),
                ClaimKind.RIGHT,
                ClaimForm.SAYS,
                (Reason.EQUAL_PARTS, Reason.UNSHADED),
                Verdict(True, Reason.EQUAL_PARTS),
            ),
            True,
            "Ana says that the shaded ball is 1/2 of the group. Which statement about Ana's claim "
            "is true?",
            "Correct, because 1 of the 2 balls is shaded.",
        ),
        (
            OnePartQuestionData(_balls(3, 0), OnePartForm.SHADED, _f(1, 3)),
            False,
            "What fraction of the group of balls is shaded?",
            "1/3 (1 of 3 balls)",
        ),
        (
            SumQuestionData(
                SumForm.PICTURE, _f(2, 3), _balls(3, 0, 1), None, None, UnitSum(_f(1, 3), 2)
            ),
            False,
            "Write the fraction of the balls that are shaded as a sum of unit fractions.",
            "2/3 = 1/3 + 1/3",
        ),
        (
            _shares(
                SharesForm.COMPARE,
                Comparison.GREATER,
                pictures=(DIAGONALS, ROWS),
                sizes=(Fraction(1), Fraction(2, 3)),
                shaded=(_f(1, 4), _f(1, 4)),
            ),
            False,
            "The two figures shown are not the same size, and 1/4 of each figure is shaded. Circle "
            "the words that make the sentence true.",
            "The area of the shaded part of Figure M is greater than the area of the shaded part "
            "of Figure N.",
        ),
        (
            OnePartQuestionData(_strip(5), OnePartForm.EACH, _f(1, 5)),
            False,
            "The strip is cut into equal parts. What fraction of the strip is each part?",
            "1/5 (1 of 5 equal parts)",
        ),
        (
            PEOPLE,
            False,
            "Three friends cut three pizzas into pieces. The shaded parts show the pieces the "
            "friends ate. Circle the words that make each sentence true.",
            "Ana: 1/4 (1 of 4 equal parts). Ben: 1/3 (1 of 3 equal parts). Cy: not 1/3 (the "
            "parts are not all the same size).",
        ),
        (
            SumQuestionData(SumForm.FRACTION, _f(3, 4), None, None, None, UnitSum(_f(1, 4), 3)),
            False,
            "Write 3/4 as a sum of unit fractions.",
            "3/4 = 1/4 + 1/4 + 1/4",
        ),
        (
            _shares(
                SharesForm.COMPARE,
                Comparison.EQUAL,
                pictures=(DIAGONALS, ROWS),
                sizes=(Fraction(1), Fraction(1)),
                shaded=(_f(1, 4), _f(1, 4)),
            ),
            True,
            "The two figures shown are congruent, and 1/4 of each figure is shaded. Which "
            "statement about the shaded parts of these figures is true?",
            "The area of the shaded part of Figure M is equal to the area of the shaded part of "
            "Figure N.",
        ),
        (
            TWO_MODELS,
            True,
            "Models R and T are shown. Which statement is true?",
            "Model R: not 1/3 (the parts are not all the same size). Model T: 1/3 (1 of 3 equal "
            "parts).",
        ),
        (
            THREE_MODELS,
            False,
            "Models R, S, and T are shown. Circle the words that make each sentence true.",
            "Model R: 1/3 (1 of 3 equal parts). Model S: not 1/3 (the parts are not all the same "
            "size). Model T: 1/3 (1 of 3 equal parts).",
        ),
        (
            PEOPLE,
            True,
            "Three friends cut three pizzas into pieces. The shaded parts show the pieces the "
            "friends ate. Which statement describes the fraction of a pizza one of the friends "
            "ate?",
            "Ana: 1/4 (1 of 4 equal parts). Ben: 1/3 (1 of 3 equal parts). Cy: not 1/3 (the "
            "parts are not all the same size).",
        ),
        (
            SumQuestionData(
                SumForm.PICTURE, _f(3, 4), _strip(4, 0, 1, 2), None, None, UnitSum(_f(1, 4), 3)
            ),
            True,
            "Which expression represents the fraction of the strip that is shaded?",
            "3/4 = 1/4 + 1/4 + 1/4",
        ),
        (
            SumQuestionData(
                SumForm.PICTURE,
                _f(3, 8),
                ObjectGroup(DrawnObject.SEAT, 8, 8, frozenset({0, 1, 2})),
                None,
                None,
                UnitSum(_f(1, 8), 3),
            ),
            False,
            "The picture shows 8 seats in a movie theater. Children are sitting in some of the "
            "seats. Write the fraction of the seats that have children sitting in them as a sum "
            "of unit fractions.",
            "3/8 = 1/8 + 1/8 + 1/8",
        ),
        (
            SumQuestionData(SumForm.FRACTION, _f(3, 4), None, None, None, UnitSum(_f(1, 4), 3)),
            True,
            "Which sum of unit fractions is equal to 3/4?",
            "3/4 = 1/4 + 1/4 + 1/4",
        ),
        (
            SumQuestionData(SumForm.TOTAL, _f(3, 4), None, None, None, _f(3, 4)),
            False,
            "What fraction is equal to 1/4 + 1/4 + 1/4?",
            "1/4 + 1/4 + 1/4 = 3/4",
        ),
        (
            # the right pair
            _shares(SharesForm.PAIR, (Figures((DIAGONALS, ROWS)),), shaded=(_f(1, 4),)),
            True,
            "Ana draws two congruent figures and shades 1/4 of each figure. Which figures could "
            "be Ana's?",
            "The two squares, each cut into 4 equal parts, 1 shaded",
        ),
        (
            # three right pairs, before "All of these"
            _shares(
                SharesForm.PAIR,
                (Figures((DIAGONALS, ROWS)), Figures((ROWS, DIAGONALS)), Figures((ROWS, ROWS))),
            ),
            True,
            "Ana draws two congruent figures. Ana shades an equal area of each figure. Which "
            "figures could be Ana's?",
            "Each pair: two congruent figures, each cut into 4 equal parts, 1 shaded",
        ),
        (
            # no right pair, before "None of these", worded each way
            _shares(SharesForm.PAIR, ()),
            True,
            "Ana draws two congruent figures. Ana shades an equal area of each figure. Which "
            "figures could be Ana's?",
            "No pair is two congruent figures with an equal area of each shaded",
        ),
        (
            _shares(SharesForm.PAIR, (), shaded=(_f(1, 4),)),
            True,
            "Ana draws two congruent figures and shades 1/4 of each figure. Which figures could "
            "be Ana's?",
            "No pair is two congruent figures with 1/4 of each shaded",
        ),
        (
            _shares(
                SharesForm.DIVIDE,
                ("4 columns", "2 rows of 2", "4 rows"),
                pictures=(DIAGONALS, AreaModel(uncut(SQUARE))),
            ),
            False,
            "This square is divided into 4 equal parts, and 1/4 of it is shaded. Divide the other "
            "square into 4 equal parts a different way, and shade 1/4 of it.",
            "For example: 4 columns; 2 rows of 2; 4 rows.",
        ),
        (
            _shares(SharesForm.PARTS, _f(1, 4), pictures=(DIAGONALS, ROWS)),
            True,
            "Ana drew two congruent squares. Ana divided each square into 4 equal parts a "
            "different way and shaded 1 part of each. What fraction of its square is each shaded "
            "part?",
            "1/4 (1 of 4 equal parts of each square)",
        ),
        (
            STATEMENT,
            True,
            "Ana drew the two congruent squares shown. Ana divided one square into 4 equal "
            "triangular parts and the other into 4 equal rectangular parts. Which statement is "
            "true?",
            "The same size: Each triangular part and each rectangular part is 1/4 of the area of "
            "one square.",
        ),
        (
            # written: the key names the odd figure's letter
            _shares(
                SharesForm.CANNOT,
                (1,),
                pictures=(DIAGONALS,),
                candidates=(ROWS, LOPSIDED, ROWS, ROWS),
            ),
            False,
            "Ana drew four congruent squares and shaded the same fraction of each. This is one of "
            "Ana's squares. Circle the letter of the square that CANNOT be another one of Ana's "
            "squares.",
            "X: its parts are not all the same size",
        ),
        (
            # one choice: the key's correct letter names it
            _shares(
                SharesForm.CANNOT,
                (3,),
                pictures=(DIAGONALS,),
                candidates=(ROWS, ROWS, ROWS, HALVES),
            ),
            True,
            "Ana drew four congruent squares and shaded the same fraction of each. This is one of "
            "Ana's squares. Which square CANNOT be another one of Ana's squares?",
            "it has 1/2 shaded",
        ),
        (
            # every choice, before "None of them can": each with its letter
            _shares(
                SharesForm.CANNOT,
                (0, 1, 2),
                pictures=(DIAGONALS,),
                candidates=(HALVES, LOPSIDED, HALVES),
            ),
            True,
            "Ana drew four congruent squares and shaded the same fraction of each. This is one of "
            "Ana's squares. Which square CANNOT be another one of Ana's squares?",
            "A: it has 1/2 shaded; B: its parts are not all the same size; C: it has 1/2 shaded",
        ),
        (
            # none, before "All of them can"
            _shares(SharesForm.CANNOT, (), pictures=(DIAGONALS,), candidates=(ROWS, ROWS, ROWS)),
            True,
            "Ana drew four congruent squares and shaded the same fraction of each. This is one of "
            "Ana's squares. Which square CANNOT be another one of Ana's squares?",
            "Every square has 1/4 shaded",
        ),
        (
            COMPARE,
            True,
            "The two figures shown are congruent. Figure M has 1/4 shaded, and Figure N has 1/2 "
            "shaded. Which statement about the shaded parts of these figures is true?",
            "The area of the shaded part of Figure M is less than the area of the shaded part of "
            "Figure N.",
        ),
    ],
)
def test_question_and_solution(
    data: UnitFractionsQuestionData, choices: bool, expected_question: str, expected_key: str
) -> None:
    """Each form's question and key, its fractions written as the question writes them."""
    assert (inline(question(data, choices)), inline(solution(data, choices))) == (
        expected_question,
        expected_key,
    )


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            UNSHADED_CLAIM,
            [
                "Ana's claim is ( correct / incorrect ), because ( 3 parts are not shaded / 1 of "
                "the 4 equal parts is shaded )."
            ],
        ),
        (
            ClaimQuestionData(
                _balls(4, 0),
                "Ana",
                _f(1, 4),
                ClaimKind.RIGHT,
                ClaimForm.SAYS,
                (Reason.EQUAL_PARTS, Reason.UNSHADED),
                Verdict(True, Reason.EQUAL_PARTS),
            ),
            [
                "Ana's claim is ( correct / incorrect ), because ( 1 of the 4 balls is shaded / 3 "
                "balls are not shaded )."
            ],
        ),
        (
            # a sentence for each of three models
            THREE_MODELS,
            [
                f"The shaded part of Model {letter} ( can / cannot ) be written as 1/3, because "
                "its parts ( are / are not ) all the same size."
                for letter in "RST"
            ],
        ),
        (
            # which fraction an equal piece is, the right one first for an even number of
            # pieces; whether an unequal one is a unit fraction
            PEOPLE,
            [
                "Ana ate ( 1/4 / 1/3 ) of a pizza.",
                "Ben ate ( 1/2 / 1/3 ) of a pizza.",
                "Cy's piece ( is / is not ) 1/3 of a pizza, because the pieces ( are / are not ) "
                "all the same size.",
            ],
        ),
        (
            STATEMENT,
            [
                "Each triangular part is ( smaller than / the same size as / larger than ) each "
                "rectangular part, and each part is ( 1/4 / 1/8 ) of a square."
            ],
        ),
        (
            COMPARE,
            [
                "The area of the shaded part of Figure M is ( greater than / less than / equal "
                "to ) the area of the shaded part of Figure N."
            ],
        ),
        (OnePartQuestionData(_strip(4, 0), OnePartForm.SHADED, _f(1, 4)), []),
    ],
)
def test_work(data: UnitFractionsQuestionData, expected: list[str]) -> None:
    """The sentences a written question has the student circle words in."""
    assert [inline(each) for each in work(data, choices=False)] == expected


def test_work_with_choices() -> None:
    """Multiple choice and tiles have no sentences to circle words in."""
    assert (work(STATEMENT, choices=True), work(STATEMENT, False, tiles=True)) == ((), ())


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        (TWO_MODELS, False, ("Model R", "Model T")),
        (PEOPLE, True, ("Ana", "Ben", "Cy")),
        (COMPARE, True, ("Figure M", "Figure N")),
        (STATEMENT, True, ()),
    ],
)
def test_labels(data: UnitFractionsQuestionData, choices: bool, expected: tuple[str, ...]) -> None:
    """Models' letters, people's names, or figures' letters under the pictures."""
    assert labels(data) == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        (_shares(SharesForm.CANNOT, (1,), candidates=(ROWS,) * 4), False, ("W", "X", "Y", "Z")),
        (_shares(SharesForm.CANNOT, (1,), candidates=(ROWS,) * 4), True, ()),
        (COMPARE, False, ()),
    ],
)
def test_candidate_labels(
    data: UnitFractionsQuestionData, choices: bool, expected: tuple[str, ...]
) -> None:
    """A written cannot question letters its four figures; with choices, the choices do."""
    assert candidate_labels(data, choices) == expected


@pytest.mark.parametrize(
    ("data", "choices", "expected"),
    [
        (OnePartQuestionData(_strip(4, 0), OnePartForm.SHADED, _f(1, 4)), False, True),
        (OnePartQuestionData(AreaModel(uncut(SQUARE)), OnePartForm.DIVIDE, _f(1, 4)), False, False),
        (SumQuestionData(SumForm.TOTAL, _f(3, 4), None, None, None, _f(3, 4)), False, True),
        (_shares(SharesForm.PARTS, _f(1, 4)), False, True),
        (STATEMENT, False, False),
        (UNSHADED_CLAIM, False, False),
        (OnePartQuestionData(_strip(4, 0), OnePartForm.SHADED, _f(1, 4)), True, False),
    ],
)
def test_answer_line(data: UnitFractionsQuestionData, choices: bool, expected: bool) -> None:
    """A written fraction or sum goes on a line; a figure to divide is drawn on."""
    assert answer_line(data, choices) == expected


@pytest.mark.parametrize(
    ("data", "option", "expected"),
    [
        (
            # the true statement's longer wording, by its parts and place
            TWO_MODELS,
            Statement(ModelClaim.UNEQUAL_NOT, 0),
            "The shaded part of Model R cannot be written as the fraction 1/3, because the parts "
            "of Model R are not all the same size.",
        ),
        (
            THREE_MODELS,
            Statement(ModelClaim.UNEQUAL_NOT, 1),
            "The shaded part of Model S cannot be written as the fraction 1/3, because the parts "
            "are not all the same size.",
        ),
        (
            THREE_MODELS,
            Statement(ModelClaim.EQUAL_IS, 2),
            "The shaded part of Model T is 1/3, because the parts are all the same size.",
        ),
        (
            # of two models, both named in order
            TWO_MODELS,
            Statement(ModelClaim.BOTH_SAME, 0),
            "The shaded parts of Model R and Model T are different sizes, but each model shows "
            "the same fraction of the whole.",
        ),
        (
            # of three, the unequal one and the first equal one
            THREE_MODELS,
            Statement(ModelClaim.BOTH_SAME, 1),
            "The shaded parts of Model R and Model S are different sizes, but each model shows "
            "the same fraction of the whole.",
        ),
        (
            THREE_MODELS,
            Statement(ModelClaim.EQUAL_MISCOUNT, 0),
            "The shaded part of Model R is 1/2, because the parts are all the same size.",
        ),
        (
            THREE_MODELS,
            Statement(ModelClaim.COUNT_ONLY, 1),
            "The total number of parts in Model S is 3, so 1/3 of Model S is shaded.",
        ),
        (
            THREE_MODELS,
            Statement(ModelClaim.EQUAL_NOT, 2),
            "The shaded part of Model T cannot be written as the fraction 1/3, because the parts "
            "are not all the same size.",
        ),
        (
            PEOPLE,
            Statement(PieceClaim.EQUAL, 0),
            "Ana ate 1/4 of a pizza, because Ana ate 1 of 4 equal-size pieces.",
        ),
        (
            PEOPLE,
            Statement(PieceClaim.LEFT_OVER, 1),
            "Ben ate 1/2 of a pizza, because Ben ate 1 piece and had 2 equal-size pieces left "
            "over.",
        ),
        (
            PEOPLE,
            Statement(PieceClaim.FLIPPED, 1),
            "Ben ate 2/1 of a pizza, because Ben ate 1 piece and had 2 pieces left over.",
        ),
        (
            PEOPLE,
            Statement(PieceClaim.LARGEST, 2),
            "Cy ate 1/3 of a pizza, because Cy ate the largest of the 3 pieces.",
        ),
        (
            UNSHADED_CLAIM,
            Verdict(True, Reason.UNSHADED),
            "Ana's claim is correct, because 3 parts are not shaded.",
        ),
        (
            UNSHADED_CLAIM,
            Verdict(False, Reason.PART_COUNT),
            "Ana's claim is incorrect, because the model has 4 parts and 1 is shaded.",
        ),
        (
            # one object left
            ClaimQuestionData(
                _balls(2, 0),
                "Ana",
                _f(1, 2),
                ClaimKind.RIGHT,
                ClaimForm.SAYS,
                (Reason.EQUAL_PARTS, Reason.UNSHADED),
                Verdict(True, Reason.EQUAL_PARTS),
            ),
            Verdict(True, Reason.UNSHADED),
            "Ana's claim is correct, because 1 ball is not shaded.",
        ),
        (
            # the true statement's longer wording, by its pieces and place
            StatementQuestionData(
                StatementForm.PEOPLE,
                (_pizza((Fraction(1, 3),) * 3, 0), *PEOPLE.pictures[1:]),
                ("Ana", "Ben", "Cy"),
                DrawnObject.PIZZA,
                STACKED,
                Statement(PieceClaim.EQUAL, 0),
            ),
            Statement(PieceClaim.EQUAL, 0),
            "Ana ate 1/3 of a pizza, because Ana's pizza was cut into 3 equal-size pieces and Ana "
            "ate 1 of them.",
        ),
        (
            STATEMENT,
            PartsClaim.DOUBLED,
            "Each triangular part and each rectangular part is 1/8 of the area of one square.",
        ),
        (
            STATEMENT,
            PartsClaim.FIRST_LARGER,
            "Each triangular part has a greater area than each rectangular part.",
        ),
        (
            STATEMENT,
            PartsClaim.SECOND_LARGER,
            "Each rectangular part has a greater area than each triangular part.",
        ),
        (
            COMPARE,
            Comparison.EQUAL,
            "The area of the shaded part of Figure M is equal to the area of the shaded part of "
            "Figure N.",
        ),
        (COMPARE, "None of these", "None of these"),
        (STATEMENT, UnitSum(_f(1, 4), 3), "1/4 + 1/4 + 1/4"),
        (STATEMENT, Equation(UnitSum(_f(1, 4), 3), _f(3, 12)), "1/4 + 1/4 + 1/4 = 3/12"),
        (STATEMENT, _f(7, 1), "7/1"),
    ],
)
def test_choice_pieces(data: UnitFractionsQuestionData, option: object, expected: str) -> None:
    """Each kind of written choice."""
    assert inline(choice_pieces(data, option) or ()) == expected


@pytest.mark.parametrize("option", [DIAGONALS, Figures((DIAGONALS, ROWS))])
def test_choice_pieces_drawn(option: object) -> None:
    """A figure or a pair of figures is drawn, not written."""
    assert choice_pieces(STATEMENT, option) is None


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            OnePartQuestionData(_strip(4, 0), OnePartForm.SHADED, _f(1, 4)),
            TileQuestion(
                "The strip is cut into equal parts. What fraction of the strip is shaded?",
                (_f(1, 4),),
                "1/4 (1 of 4 equal parts)",
            ),
        ),
        (
            SumQuestionData(SumForm.TOTAL, _f(3, 4), None, None, None, _f(3, 4)),
            TileQuestion(
                "What fraction is equal to 1/4 + 1/4 + 1/4?", (_f(3, 4),), "1/4 + 1/4 + 1/4 = 3/4"
            ),
        ),
        (
            _shares(SharesForm.PARTS, _f(1, 4), pictures=(DIAGONALS, ROWS)),
            TileQuestion(
                "Ana drew two congruent squares. Ana divided each square into 4 equal parts a "
                "different way and shaded 1 part of each. What fraction of its square is each "
                "shaded part?",
                (_f(1, 4),),
                "1/4 (1 of 4 equal parts of each square)",
            ),
        ),
    ],
)
def test_unit_fractions_tile_question(
    data: UnitFractionsQuestionData, expected: TileQuestion[object]
) -> None:
    """A tile's prompt is the question, its answer the fraction, its solution the key."""
    assert unit_fractions_tile_question(data) == expected


def test_tile_answer_refuses_other_questions() -> None:
    """A claim has no single fraction for a tile."""
    with pytest.raises(
        ValueError, match=r"A ClaimQuestionData has no single fraction for a tile\."
    ):
        tile_answer(UNSHADED_CLAIM)
