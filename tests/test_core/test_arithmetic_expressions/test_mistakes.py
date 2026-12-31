"""
Tests for working out an arithmetic expression with a common mistake: the values each mistake
comes to and the next steps it writes. The expressions are exams'; the comments give the share of
students choosing a wrong answer the mistake reproduces.
"""

from decimal import Decimal
from fractions import Fraction

import pytest

from core.arithmetic_expressions.data import NumberValue
from core.arithmetic_expressions.evaluation import Path
from core.arithmetic_expressions.mistakes import (
    Mistake,
    broken_part,
    distributed,
    mistaken_steps,
    mistaken_values,
    without_group,
)
from core.arithmetic_expressions.representation import expression_text, parse
from tests.data import MINUS, TIMES

(
    GROUPS_IGNORED_LEFT_TO_RIGHT,
    GROUPS_IGNORED,
    LEFT_TO_RIGHT,
    FIRST_NUMBER_MULTIPLIED,
    LAST_OPERATION_LEFT_OUT,
    FACTOR_LEFT_OUT,
    DECIMAL_PARTS_LEFT_OUT,
    WHOLE_NUMBER_IN_NUMERATOR,
) = Mistake
KASSIDY = f"5.75(6 + 5) + 8.50(2 {TIMES} 4)"
NAKITA = f"[2(3.50 {MINUS} 0.80) + 4.85 + 2.40] {MINUS} 3.00"


@pytest.mark.parametrize(
    ("text", "mistake", "values"),
    [
        # the whole expression, then each group with groups inside, from left to right
        ("3(25 + 19) + 4(3)", GROUPS_IGNORED_LEFT_TO_RIGHT, (294,)),  # 8%
        (
            f"2 {TIMES} [30 {MINUS} 20 ÷ (5 {TIMES} 2)]",
            GROUPS_IGNORED_LEFT_TO_RIGHT,
            (16, 8),
        ),  # both chosen most
        (
            f"8 + [(9 {MINUS} 5) {TIMES} (3 + 7)] {MINUS} 2",
            GROUPS_IGNORED_LEFT_TO_RIGHT,
            (41, 25),
        ),  # 25 chosen most
        (f"[45 {MINUS} (6 + 3)] {TIMES} 27", GROUPS_IGNORED_LEFT_TO_RIGHT, (1134,)),  # 4%
        ("1,368 ÷ 18 + 1", GROUPS_IGNORED_LEFT_TO_RIGHT, ()),
        # every group, then each one, ignored
        (f"8 {TIMES} (3.8 + 13.2) {MINUS} 6", GROUPS_IGNORED, (Decimal("37.6"),)),  # 14%
        (
            f"2 {TIMES} [30 {MINUS} 20 ÷ (5 {TIMES} 2)]",
            GROUPS_IGNORED,
            (52, 58, 44),
        ),  # 44 chosen most
        (f"[36 + (3 {TIMES} 2)] ÷ 6", GROUPS_IGNORED, (37,)),
        (f"3 {TIMES} 8 {MINUS} (2 + 7)", GROUPS_IGNORED, (29,)),  # 30%
        # groups kept, left to right otherwise
        ("3(25 + 19) + 4(3)", LEFT_TO_RIGHT, (408,)),  # 15%
        ("10[3 + (7 + 5) ÷ 3]", LEFT_TO_RIGHT, (50,)),  # 29%
        (f"28 + 7 {TIMES} (12 {MINUS} 4)", LEFT_TO_RIGHT, (280,)),
        (f"4[4.5 {MINUS} 2(1.2)]", LEFT_TO_RIGHT, (12,)),  # 15%
        # the misreading of a multiplication without its sign
        ("60 ÷ 6[2 + 8]", LEFT_TO_RIGHT, (100,)),
        # at any step of the working
        (f"4[4.5 {MINUS} 2(1.2)]", FIRST_NUMBER_MULTIPLIED, (Decimal("15.6"),)),  # 16%
        ("10[3 + (7 + 5) ÷ 3]", FIRST_NUMBER_MULTIPLIED, (34,)),  # 13%
        (f"[45 {MINUS} (6 + 3)] {TIMES} 27", FIRST_NUMBER_MULTIPLIED, (1206,)),  # 3%
        (f"6[2 + (1.7 {TIMES} 2.3)] + 39", FIRST_NUMBER_MULTIPLIED, (Decimal("54.91"),)),
        # each side of the last operation that is worked out
        (f"[36 + (3 {TIMES} 2)] ÷ 6", LAST_OPERATION_LEFT_OUT, (42,)),
        (NAKITA, LAST_OPERATION_LEFT_OUT, (Decimal("12.65"),)),  # 11%
        ("1,368 ÷ 18 + 1", LAST_OPERATION_LEFT_OUT, (76,)),  # 19%
        ("3(25 + 19) + 4(3)", LAST_OPERATION_LEFT_OUT, (132, 12)),
        # each number that multiplies
        (
            KASSIDY,
            FACTOR_LEFT_OUT,
            (79, Decimal("71.25"), Decimal("97.25"), Decimal("80.25")),  # 97.25 17%
        ),
        (NAKITA, FACTOR_LEFT_OUT, (Decimal("6.95"),)),  # 12%
        # slips at any step of the working
        (
            f"[27 {MINUS} (1.1 {TIMES} 3)] {TIMES} (5 + 1.2)",
            DECIMAL_PARTS_LEFT_OUT,
            (Decimal("142.2"), Decimal("148.8")),
        ),
        (f"8 {TIMES} (3.8 + 13.2) {MINUS} 6", DECIMAL_PARTS_LEFT_OUT, (122,)),
        ("12 ÷ (0.5 + 0.5)", DECIMAL_PARTS_LEFT_OUT, ()),  # 12 ÷ 0
        (f"1/4 + (2 {TIMES} 5)", WHOLE_NUMBER_IN_NUMERATOR, (Fraction(11, 4),)),  # 12%
    ],
)
def test_mistaken_values(text: str, mistake: Mistake, values: tuple[NumberValue, ...]) -> None:
    assert mistaken_values(parse(text), mistake) == values


@pytest.mark.parametrize(
    ("text", "mistake", "money", "expected"),
    [
        # exams' wrong options: 35 x 12 - 4, 6[3.7 x 2.3] + 39 and [25.9 x 3] x 6.2's step
        (
            f"28 + 7 {TIMES} (12 {MINUS} 4)",
            GROUPS_IGNORED_LEFT_TO_RIGHT,
            False,
            (f"35 {TIMES} 12 {MINUS} 4",),
        ),
        (
            f"6[2 + (1.7 {TIMES} 2.3)] + 39",
            GROUPS_IGNORED_LEFT_TO_RIGHT,
            False,
            (f"12 + 1.7 {TIMES} 2.3 + 39", f"6[3.7 {TIMES} 2.3] + 39"),
        ),
        (
            f"[27 {MINUS} (1.1 {TIMES} 3)] {TIMES} (5 + 1.2)",
            GROUPS_IGNORED_LEFT_TO_RIGHT,
            False,
            (f"25.9 {TIMES} 3 {TIMES} 5 + 1.2", f"[25.9 {TIMES} 3] {TIMES} (5 + 1.2)"),
        ),
        # a group's symbols dropped, then the next operation
        (f"28 + 7 {TIMES} (12 {MINUS} 4)", GROUPS_IGNORED, False, (f"28 + 84 {MINUS} 4",)),
        (
            f"8 + [(9 {MINUS} 5) {TIMES} (3 + 7)] {MINUS} 2",
            GROUPS_IGNORED,
            False,
            (f"8 + [9 {MINUS} 5 {TIMES} 10] {MINUS} 2", f"8 + [4 {TIMES} 3 + 7] {MINUS} 2"),
        ),
        # an exam's 35 x 8, a step before
        (f"28 + 7 {TIMES} (12 {MINUS} 4)", LEFT_TO_RIGHT, False, (f"35 {TIMES} (12 {MINUS} 4)",)),
        (f"4[4.5 {MINUS} 2(1.2)]", LEFT_TO_RIGHT, False, ("4[2.5(1.2)]",)),
        # an exam's 28 + 84 - 4 and 12 + (1.7 x 2.3) + 39
        (f"28 + 7 {TIMES} (12 {MINUS} 4)", FIRST_NUMBER_MULTIPLIED, False, (f"28 + 84 {MINUS} 4",)),
        (
            f"6[2 + (1.7 {TIMES} 2.3)] + 39",
            FIRST_NUMBER_MULTIPLIED,
            False,
            (f"12 + (1.7 {TIMES} 2.3) + 39",),
        ),
        (
            f"[45 {MINUS} (6 + 3)] {TIMES} 27",
            FIRST_NUMBER_MULTIPLIED,
            False,
            (f"1,215 {MINUS} (6 + 3)",),
        ),
        # an exam item's step 2, where the error first appears
        ("60 ÷ 6[2 + 8]", FIRST_NUMBER_MULTIPLIED, False, ("60 ÷ 12 + 8",)),
        (f"[36 + (3 {TIMES} 2)] ÷ 6", LAST_OPERATION_LEFT_OUT, False, ()),
        (
            KASSIDY,
            FACTOR_LEFT_OUT,
            True,
            (
                f"(6 + 5) + 8.50(2 {TIMES} 4)",
                f"5.75(6 + 5) + (2 {TIMES} 4)",
                "5.75(6 + 5) + 8.50(4)",
                "5.75(6 + 5) + 8.50(2)",
            ),
        ),
        (NAKITA, FACTOR_LEFT_OUT, True, (f"[(3.50 {MINUS} 0.80) + 4.85 + 2.40] {MINUS} 3.00",)),
        # an exam's [27 - 3.3] x 6, a step before; only operations allowed next slip
        (
            f"[27 {MINUS} (1.1 {TIMES} 3)] {TIMES} (5 + 1.2)",
            DECIMAL_PARTS_LEFT_OUT,
            False,
            (f"[27 {MINUS} (1.1 {TIMES} 3)] {TIMES} 6",),
        ),
        ("12 ÷ (0.5 + 0.5)", DECIMAL_PARTS_LEFT_OUT, False, ()),  # 12 ÷ 0
        (f"1/4 + (2 {TIMES} 5)", WHOLE_NUMBER_IN_NUMERATOR, False, ()),
        ("1/4 + 10", WHOLE_NUMBER_IN_NUMERATOR, False, ("2 3/4",)),
    ],
)
def test_mistaken_steps(
    text: str, mistake: Mistake, money: bool, expected: tuple[str, ...]
) -> None:
    result = mistaken_steps(parse(text), mistake)
    written = tuple(expression_text(wrong, money) for wrong in result)
    assert written == expected


@pytest.mark.parametrize(
    ("text", "group", "expected"),
    [
        # the brackets, the group inside kept, then only that group
        (f"[45 {MINUS} (6 + 3)] {TIMES} 27", (0,), f"45 {MINUS} (6 + 3) {TIMES} 27"),
        (f"[45 {MINUS} (6 + 3)] {TIMES} 27", (0, 1), f"[45 {MINUS} 6 + 3] {TIMES} 27"),
        # read by the order of operations, so 5 x 20 comes first
        (f"5 {TIMES} [(20 {MINUS} 6) + 2]", (1,), f"5 {TIMES} (20 {MINUS} 6) + 2"),
        (f"5 {TIMES} (20 {MINUS} 6)", (1,), f"5 {TIMES} 20 {MINUS} 6"),
        # the other group kept
        (f"(8 + 2) {TIMES} (9 {MINUS} 4)", (0,), f"8 + 2 {TIMES} (9 {MINUS} 4)"),
    ],
)
def test_without_group(text: str, group: Path, expected: str) -> None:
    """An expression without the symbols of the group at ``group``, equal to ``expected`` read."""
    assert without_group(parse(text), group) == parse(expected)


@pytest.mark.parametrize(
    ("text", "mistake", "wrong", "expected"),
    [
        # a group's symbols dropped: a step, then a value
        ("8 * (3.8 + 13.2) - 6", GROUPS_IGNORED, "30.4 + 13.2 - 6", (0, 1)),
        ("8 * (3.8 + 13.2) - 6", GROUPS_IGNORED, "37.6", (0, 1)),
        ("36 ÷ (4 + 5)", GROUPS_IGNORED, "9 + 5", (1,)),
        ("14 - (7 - 2)", GROUPS_IGNORED, "5", (1,)),
        # the brackets, then the group inside them
        ("5[36 ÷ (2 * 2) + 7]", GROUPS_IGNORED, "5 * 36 ÷ 4 + 7", (1,)),
        ("5[36 ÷ (2 * 2) + 7]", GROUPS_IGNORED, "5[18 * 2 + 7]", (1, 0, 1)),
        # every group's symbols dropped, 41 + 29 - 6 ÷ 8, and only the brackets matter
        ("[(8.2 * 5) + (29 - 6)] ÷ 8", GROUPS_IGNORED, "69.25", (0,)),
        # only the group's first number multiplied: a step, a value, and a value it comes to only
        # at the next step, 5 x [6 + 4]
        ("28 + 7 * (12 - 4)", FIRST_NUMBER_MULTIPLIED, "28 + 84 - 4", (1, 1)),
        ("28 + 7 * (12 - 4)", FIRST_NUMBER_MULTIPLIED, "108", (1, 1)),
        ("(2 + 5 * 2)39 + 19", FIRST_NUMBER_MULTIPLIED, "78 + 5 * 2 + 19", (0, 0)),
        ("5 * [(2 * 3) + 4]", FIRST_NUMBER_MULTIPLIED, "34", (1,)),
        # left to right: the x or ÷ that comes first, all of it where there are several in a row
        ("3 + 4 * 6", LEFT_TO_RIGHT, "7 * 6", (1,)),
        ("3 + 4 * 6", LEFT_TO_RIGHT, "42", (1,)),
        ("3 + 4 * 6 ÷ 2", LEFT_TO_RIGHT, "7 * 6 ÷ 2", (1,)),
        ("28 + 7 * (12 - 4)", LEFT_TO_RIGHT, "35 * (12 - 4)", (1,)),
        ("2 + 3 * 4 - 5", LEFT_TO_RIGHT, "15", (0, 1)),
        # inside a group
        ("(2 + 5 * 2)39 + 19", LEFT_TO_RIGHT, "(7 * 2)39 + 19", (0, 0, 1)),
        ("10[3 + (7 + 5) ÷ 3]", LEFT_TO_RIGHT, "50", (1, 1)),
        # left to right through the groups: the group the second number is in
        ("5 + (3 * 4)", GROUPS_IGNORED_LEFT_TO_RIGHT, "8 * 4", (1,)),
        ("5 + (3 * 4)", GROUPS_IGNORED_LEFT_TO_RIGHT, "32", (1,)),
        ("36 ÷ (4 + 5)", GROUPS_IGNORED_LEFT_TO_RIGHT, "9 + 5", (1,)),
        # the groups inside it dropped too, which don't matter: 16 ÷ 2 x 9 is (16 ÷ 2)9
        ("5 + (16 ÷ 2)9", GROUPS_IGNORED_LEFT_TO_RIGHT, "21 ÷ 2 * 9", (1,)),
        ("50[(43 - 38) + (4 + 1)]", GROUPS_IGNORED_LEFT_TO_RIGHT, "2150 - 38 + 4 + 1", (1,)),
        # 8 + 2 is right, so the brackets dropped after it
        ("[(8 + 2) * 3 - 4] ÷ 5", GROUPS_IGNORED_LEFT_TO_RIGHT, "10 * 3 - 4 ÷ 5", (0,)),
        # a value: the smallest calculation that goes wrong, 20 ÷ (5 x 2) as 20 ÷ 5 x 2
        ("30 - [20 ÷ (5 * 2)]", GROUPS_IGNORED_LEFT_TO_RIGHT, "22", (1, 1)),
        # two broken up: both groups, 2 x 3 + 4 x 5 + 6
        ("2 * (3 + 4) * (5 + 6)", GROUPS_IGNORED, "32", None),
        # 3 x 4 and 5 x 2
        ("2 + 3 * 4 - 5 * 2", LEFT_TO_RIGHT, "30", None),
        # 7 x (12 - 4) and the group in it
        ("28 + 7 * (12 - 4)", GROUPS_IGNORED_LEFT_TO_RIGHT, "35 * 12 - 4", None),
        ("28 + 7 * (12 - 4)", GROUPS_IGNORED_LEFT_TO_RIGHT, "416", None),
        # the group, and its product, subtracted from 900 as a whole: 900 - (42 + 6)
        ("900 - 2(21 + 3)", FIRST_NUMBER_MULTIPLIED, "900 - 42 + 3", None),
        ("900 - 2(21 + 3)", GROUPS_IGNORED, "861", None),
        # the group multiplied by 14, and then all of it by 8
        ("(5.9 + 0.6) * 14 * 8", GROUPS_IGNORED, "5.9 + 8.4 * 8", None),
        # the first broken up isn't the error: 18.2 + (9.9 - 2.1) ÷ 6 may start 18.2 + 9.9, but
        # the 9.9 isn't divided by 6
        ("18.2 + (9.9 - 2.1) ÷ 6", GROUPS_IGNORED_LEFT_TO_RIGHT, "28.1 - 2.1 ÷ 6", None),
        # nothing broken up: 5 + 3 may come first
        ("5 + (3 + 4)", GROUPS_IGNORED_LEFT_TO_RIGHT, "8 + 4", None),
        # a slip, or something left out
        ("5 + 1.2 - 2", DECIMAL_PARTS_LEFT_OUT, "6 - 2", None),
        ("1/4 + 10", WHOLE_NUMBER_IN_NUMERATOR, "11/4", None),
        ("3 + 4 * 6", FACTOR_LEFT_OUT, "3 + 6", None),
        ("[36 + (3 * 2)] ÷ 6", LAST_OPERATION_LEFT_OUT, "42", None),
        # not what the mistake writes: a step, then a value
        ("28 + 7 * (12 - 4)", GROUPS_IGNORED, "35 * 8", None),
        ("28 + 7 * (12 - 4)", GROUPS_IGNORED, "99", None),
        ("28 + 7 * (12 - 4)", FIRST_NUMBER_MULTIPLIED, "99", None),
        ("28 + 7 * (12 - 4)", LEFT_TO_RIGHT, "99", None),
        ("28 + 7 * (12 - 4)", GROUPS_IGNORED_LEFT_TO_RIGHT, "28 + 56", None),
        ("28 + 7 * (12 - 4)", GROUPS_IGNORED_LEFT_TO_RIGHT, "99", None),
    ],
)
def test_broken_part(text: str, mistake: Mistake, wrong: str, expected: Path | None) -> None:
    """The part of an expression that ``mistake`` broke up to write a step or come to a value."""
    assert broken_part(parse(text), parse(wrong), mistake) == expected


@pytest.mark.parametrize(
    ("text", "group", "expected"),
    [
        # a number after the group, and before it, with a term of two numbers
        ("(2 + 5 * 2)39 + 19", (0, 0), "2 * 39 + 5 * 2 * 39 + 19"),
        ("5[36 ÷ 4 + 7]", (1,), "5 * 36 ÷ 4 + 5 * 7"),
        # a term that's a group, and one with a group multiplied without its sign
        ("[45 - (6 + 3)] * 27", (0,), "45 * 27 - (6 + 3) * 27"),
        # three terms, divided
        ("(12 - 8 + 2) ÷ 4", (0,), "12 ÷ 4 - 8 ÷ 4 + 2 ÷ 4"),
        # inside another group, which keeps its symbols
        ("[3(4 + 5) - 2] * 6", (0, 0, 1), "[3 * 4 + 3 * 5 - 2] * 6"),
        # a product is one term
        ("5 * (3 * 4)", (1,), None),
        # a number divided by the group, one it's taken from, and one it's added to
        ("36 ÷ (4 + 5)", (1,), None),
        ("14 - (7 - 2)", (1,), None),
        ("5 + (3 + 4)", (1,), None),
        # beside another group
        ("(2 + 3) * (4 + 5)", (0,), None),
        # where the terms would need symbols of their own: 10 - (12 + 15)
        ("10 - 3(4 + 5)", (1, 1), None),
        ("60 ÷ 6[2 + 8]", (1, 1), None),
    ],
)
def test_distributed(text: str, group: Path, expected: str | None) -> None:
    """
    An expression with the number beside a group multiplying or dividing each of its terms, or
    ``None`` where that can't be written.
    """
    line = distributed(parse(text), group)
    assert line == (None if expected is None else parse(expected))
