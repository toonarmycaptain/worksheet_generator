"""
Tests for regrouping: a carry or a borrow in any column, as trading blocks does; a carry or
borrow into a column holding a digit, in addition, subtraction and multiplication, as written
working does; and which questions a sheet keeps by it.
"""

import pytest

from core.basic_operations.data import Operation
from core.basic_operations.regrouping import (
    Regrouping,
    count_fitting,
    fits_regrouping,
    needs_regrouping,
    needs_written_regrouping,
    nth_fitting,
)


@pytest.mark.parametrize(
    ("operation", "first", "second", "expected"),
    [
        # addition: some column adds to 10 or more
        (Operation.ADD, 3, 4, False),
        (Operation.ADD, 4, 5, False),  # 9 is the most a column can hold
        (Operation.ADD, 5, 5, True),
        (Operation.ADD, 9, 1, True),
        (Operation.ADD, 0, 0, False),
        (Operation.ADD, 99, 0, False),
        (Operation.ADD, 18, 1, False),
        (Operation.ADD, 45, 32, False),
        (Operation.ADD, 45, 37, True),  # the ones carry
        (Operation.ADD, 52, 71, True),  # only the tens carry
        (Operation.ADD, 90, 10, True),  # tens 9 + 1, ones 0 + 0
        (Operation.ADD, 345, 278, True),
        (Operation.ADD, 404, 303, False),
        (Operation.ADD, 500, 500, True),  # only the hundreds carry, into the thousands
        # numbers of different lengths: the shorter one has zeros in the columns it lacks
        (Operation.ADD, 5, 123, False),
        (Operation.ADD, 95, 123, True),  # the tens 9 + 2
        # larger numbers
        (Operation.ADD, 12345, 54321, False),  # every column adds to 6
        (Operation.ADD, 35043, 21589, True),
        # subtraction: some column's top digit is smaller than the one under it
        (Operation.SUBTRACT, 7, 3, False),
        (Operation.SUBTRACT, 5, 5, False),
        (Operation.SUBTRACT, 9, 0, False),
        (Operation.SUBTRACT, 10, 1, True),  # 0 - 1 in the ones borrows
        (Operation.SUBTRACT, 52, 31, False),
        (Operation.SUBTRACT, 52, 38, True),  # the ones borrow
        (Operation.SUBTRACT, 60, 20, False),
        (Operation.SUBTRACT, 60, 25, True),
        (Operation.SUBTRACT, 450, 160, True),  # only the tens borrow
        (Operation.SUBTRACT, 452, 130, False),
        (Operation.SUBTRACT, 372, 150, False),
        (Operation.SUBTRACT, 340, 125, True),
        (Operation.SUBTRACT, 305, 198, True),
        (Operation.SUBTRACT, 500, 499, True),
        # only the hundreds borrow, from the thousands
        (Operation.SUBTRACT, 1500, 800, True),
        (Operation.SUBTRACT, 100, 0, False),
        (Operation.SUBTRACT, 1000, 1, True),
        (Operation.SUBTRACT, 1234, 1234, False),
        # larger numbers
        (Operation.SUBTRACT, 98765, 12345, False),  # every column's top digit is the larger
        (Operation.SUBTRACT, 54321, 12345, True),
        (Operation.SUBTRACT, 35043, 21589, True),
        # negatives: the signs decide whether the sizes are added, or the smaller taken from
        # the larger
        (Operation.ADD, -5, 8, False),  # 8 - 5
        (Operation.ADD, 8, -5, False),  # 8 - 5
        (Operation.ADD, -15, 23, True),  # 23 - 15 borrows in the ones
        (Operation.ADD, -23, 15, True),  # 23 - 15
        (Operation.ADD, -35, 12, False),  # 35 - 12
        (Operation.ADD, 12, -35, False),  # 35 - 12, the larger size second
        (Operation.ADD, 15, -15, False),  # 15 - 15
        (Operation.ADD, -5, -8, True),  # -(5 + 8)
        (Operation.ADD, -4, -5, False),  # -(4 + 5)
        (Operation.ADD, 0, -7, False),  # 0 + 7
        (Operation.SUBTRACT, 5, -8, True),  # 5 + 8
        (Operation.SUBTRACT, -4, 5, False),  # -(4 + 5)
        (Operation.SUBTRACT, -23, -15, True),  # -(23 - 15)
        (Operation.SUBTRACT, -5, -8, False),  # 8 - 5
        (Operation.SUBTRACT, 3, 8, False),  # -(8 - 3)
        (Operation.SUBTRACT, 15, 23, True),  # -(23 - 15)
        (Operation.SUBTRACT, 0, 7, False),  # -(0 + 7)
    ],
)
def test_regrouping_is_a_carry_or_a_borrow_in_any_column(
    operation: Operation, first: int, second: int, expected: bool
) -> None:
    """
    Addition regroups when a column sums to 10 or more; subtraction when a top digit is smaller.

    The rows include near misses (a column of 9, equal digits), a single regrouping column in
    the ones, tens or hundreds, and numbers of different lengths. With a negative, the
    question is judged as worked with the numbers' sizes: added when the first and the number
    added to it share a sign or either is 0, otherwise the smaller taken from the larger.
    """
    assert needs_regrouping(operation, first, second) == expected


@pytest.mark.parametrize(
    ("operation", "message"),
    [
        (Operation.MULTIPLY, "Only addition and subtraction can need regrouping."),
        (Operation.DIVIDE, "Only addition and subtraction can need regrouping."),
    ],
)
def test_regrouping_errors(operation: Operation, message: str) -> None:
    """Multiplication and division raise ``ValueError`` rather than returning False."""
    with pytest.raises(ValueError) as error:
        needs_regrouping(operation, 6, 7)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("operation", "first", "second", "expected"),
    [
        # addition: a column below the larger number's leading one sums to 10 or more
        (Operation.ADD, 5, 7, False),  # 12 written whole
        (Operation.ADD, 9, 1, False),  # 10 written whole
        (Operation.ADD, 0, 0, False),
        (Operation.ADD, 61, 55, False),  # the tens' 11 written whole
        (Operation.ADD, 52, 71, False),
        (Operation.ADD, 90, 10, False),
        (Operation.ADD, 500, 500, False),
        (Operation.ADD, 15, 17, True),  # the ones carry into the tens
        (Operation.ADD, 45, 37, True),
        (Operation.ADD, 45, 32, False),
        (Operation.ADD, 345, 278, True),
        (Operation.ADD, 950, 50, True),  # the tens carry into the hundreds
        # numbers of different lengths: the longer one's leading column is the free one
        (Operation.ADD, 5, 123, False),
        (Operation.ADD, 95, 123, True),  # the tens 9 + 2 carry into the hundreds
        (Operation.ADD, 5, 95, True),  # the ones carry into 95's tens
        (Operation.ADD, 95, 5, True),
        (Operation.ADD, 12345, 54321, False),
        (Operation.ADD, 35043, 21589, True),
        # negatives: sizes added, or the smaller taken from the larger, as by trading blocks
        (Operation.ADD, -5, -8, False),  # -(5 + 8)
        (Operation.ADD, -15, -17, True),  # -(15 + 17)
        (Operation.ADD, -5, 8, False),  # 8 - 5
        (Operation.ADD, -15, 23, True),  # 23 - 15 borrows
        (Operation.ADD, 0, -7, False),
        (Operation.SUBTRACT, 5, -8, False),  # 5 + 8, 13 written whole
        (Operation.SUBTRACT, 15, -17, True),  # 15 + 17
        (Operation.SUBTRACT, -4, 5, False),  # -(4 + 5)
        (Operation.SUBTRACT, -40, 70, False),  # -(40 + 70), the tens' 11 written whole
        # subtraction: a borrow always comes from a column holding a digit
        (Operation.SUBTRACT, 10, 1, True),
        (Operation.SUBTRACT, 23, 15, True),
        (Operation.SUBTRACT, 52, 31, False),
        (Operation.SUBTRACT, 1500, 800, True),
        (Operation.SUBTRACT, -23, -15, True),  # -(23 - 15)
        (Operation.SUBTRACT, 3, 8, False),  # -(8 - 3)
        # multiplication, the larger number on top: a digit of it other than its leading one,
        # times a digit of the bottom number, is 10 or more
        (Operation.MULTIPLY, 3, 4, False),  # 12 written whole
        (Operation.MULTIPLY, 9, 9, False),
        (Operation.MULTIPLY, 0, 0, False),
        (Operation.MULTIPLY, 31, 4, False),  # 3 x 4 written whole
        (Operation.MULTIPLY, 4, 31, False),
        (Operation.MULTIPLY, 23, 4, True),  # 3 x 4 carries into the 2's column
        (Operation.MULTIPLY, 4, 23, True),
        (Operation.MULTIPLY, 12, 5, True),  # 2 x 5 is exactly 10
        (Operation.MULTIPLY, 12, 4, False),  # 2 x 4 is 8
        (Operation.MULTIPLY, 10, 9, False),
        (Operation.MULTIPLY, 99, 1, False),
        (Operation.MULTIPLY, 99, 2, True),
        (Operation.MULTIPLY, 0, 57, False),
        (Operation.MULTIPLY, 57, 0, False),
        # two-digit bottom numbers: every digit of the bottom against the top's
        (Operation.MULTIPLY, 21, 15, False),  # 21 on top: 1 x 5, 1 x 1
        (Operation.MULTIPLY, 15, 21, False),
        (Operation.MULTIPLY, 43, 34, True),  # 43 on top: 3 x 4
        (Operation.MULTIPLY, 34, 43, True),
        (Operation.MULTIPLY, 12, 12, False),
        (Operation.MULTIPLY, 42, 12, False),  # adding 84 and 420 carries, but isn't judged
        # three-digit tops: every digit but the leading one
        (Operation.MULTIPLY, 111, 9, False),
        (Operation.MULTIPLY, 119, 1, False),
        (Operation.MULTIPLY, 125, 3, True),  # 5 x 3
        (Operation.MULTIPLY, 105, 3, True),  # 5 x 3
        (Operation.MULTIPLY, 105, 1, False),
        # negatives: the sizes
        (Operation.MULTIPLY, -23, 4, True),
        (Operation.MULTIPLY, -23, -4, True),
        (Operation.MULTIPLY, 23, -4, True),
        (Operation.MULTIPLY, -31, 4, False),
    ],
)
def test_written_regrouping_is_a_carry_or_borrow_into_a_column_holding_a_digit(
    operation: Operation, first: int, second: int, expected: bool
) -> None:
    """
    Addition regroups when a column below the larger size's leading one sums to 10 or more;
    subtraction as ``needs_regrouping`` judges it; multiplication, with the larger size on top,
    when a digit of the top other than its leading one times a digit of the bottom is 10 or
    more, the adding of partial products not judged.

    The rows include sums and products written whole in the leading column, exactly 10, either
    order of the numbers, numbers of different lengths, and negatives worked by their sizes.
    """
    assert needs_written_regrouping(operation, first, second) == expected


def test_written_regrouping_errors() -> None:
    """Division raises ``ValueError`` rather than returning False."""
    with pytest.raises(ValueError) as error:
        needs_written_regrouping(Operation.DIVIDE, 6, 3)
    assert str(error.value) == "Only addition, subtraction and multiplication can need regrouping."


@pytest.mark.parametrize(
    ("regrouping", "operation", "first", "second", "expected"),
    [
        # mixed keeps everything, whether it regroups or not, without judging it
        (Regrouping.MIXED, Operation.ADD, 45, 37, True),
        (Regrouping.MIXED, Operation.ADD, 45, 32, True),
        (Regrouping.MIXED, Operation.SUBTRACT, 52, 38, True),
        (Regrouping.MIXED, Operation.SUBTRACT, 52, 31, True),
        (Regrouping.MIXED, Operation.MULTIPLY, 6, 7, True),
        # always keeps only what regroups
        (Regrouping.ALWAYS, Operation.ADD, 45, 37, True),
        (Regrouping.ALWAYS, Operation.ADD, 45, 32, False),
        (Regrouping.ALWAYS, Operation.SUBTRACT, 52, 38, True),
        (Regrouping.ALWAYS, Operation.SUBTRACT, 52, 31, False),
        # never keeps only what doesn't
        (Regrouping.NEVER, Operation.ADD, 45, 37, False),
        (Regrouping.NEVER, Operation.ADD, 45, 32, True),
        (Regrouping.NEVER, Operation.SUBTRACT, 52, 38, False),
        (Regrouping.NEVER, Operation.SUBTRACT, 52, 31, True),
    ],
)
def test_fits_regrouping(
    regrouping: Regrouping, operation: Operation, first: int, second: int, expected: bool
) -> None:
    """A sheet keeps what regroups, what doesn't, or everything, as ``regrouping`` says."""
    assert fits_regrouping(regrouping, operation, first, second) == expected


@pytest.mark.parametrize(
    ("regrouping", "operation", "message"),
    [
        (
            Regrouping.ALWAYS,
            Operation.MULTIPLY,
            "Only addition and subtraction can need regrouping.",
        ),
        (Regrouping.NEVER, Operation.DIVIDE, "Only addition and subtraction can need regrouping."),
    ],
)
def test_fits_regrouping_errors(regrouping: Regrouping, operation: Operation, message: str) -> None:
    """Always and never judge the question, so multiplication and division raise ``ValueError``."""
    with pytest.raises(ValueError) as error:
        fits_regrouping(regrouping, operation, 6, 7)
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("regrouping", "operation", "first", "seconds", "expected"),
    [
        # 45 + y: the ones digit at most 4
        (Regrouping.NEVER, Operation.ADD, 45, range(0, 10), [0, 1, 2, 3, 4]),
        (Regrouping.ALWAYS, Operation.ADD, 45, range(0, 10), [5, 6, 7, 8, 9]),
        # the tens 5 + 4 is 9
        (Regrouping.NEVER, Operation.ADD, 45, range(50, 60), [50, 51, 52, 53, 54]),
        # the tens 6 + 4 is 10, written whole as the leading column
        (Regrouping.NEVER, Operation.ADD, 45, range(60, 70), [60, 61, 62, 63, 64]),
        # 345 + y: the hundreds lead, the tens 4 or 5 + 4, the ones at most 4
        (
            Regrouping.NEVER,
            Operation.ADD,
            345,
            range(640, 660),
            [640, 641, 642, 643, 644, 650, 651, 652, 653, 654],
        ),
        # the tens 6 + 4 is 10, carried into the hundreds
        (Regrouping.NEVER, Operation.ADD, 345, range(660, 670), []),
        # 52 - y: each digit at most 52's
        (Regrouping.NEVER, Operation.SUBTRACT, 52, range(0, 20), [0, 1, 2, 10, 11, 12]),
        # 52 - 53 to 52 - 59 are worked as 53 - 52 to 59 - 52: each digit at least 52's
        (
            Regrouping.NEVER,
            Operation.SUBTRACT,
            52,
            range(50, 60),
            [50, 51, 52, 53, 54, 55, 56, 57, 58, 59],
        ),
        (Regrouping.ALWAYS, Operation.SUBTRACT, 52, range(50, 60), []),
        # -5 + y: -(5 + 6) to -(5 + 9) are written whole; only 10 - 5 borrows
        (
            Regrouping.NEVER,
            Operation.ADD,
            -5,
            range(-10, 11),
            [-10, -9, -8, -7, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        ),
        (Regrouping.ALWAYS, Operation.ADD, -5, range(-10, 11), [10]),
        # 5 - y with y negative is 5 + |y|, written whole
        (Regrouping.NEVER, Operation.SUBTRACT, 5, range(-6, 1), [-6, -5, -4, -3, -2, -1, 0]),
        (Regrouping.ALWAYS, Operation.SUBTRACT, 5, range(-6, 1), []),
        # 0 never regroups
        (Regrouping.NEVER, Operation.SUBTRACT, 0, range(-3, 4), [-3, -2, -1, 0, 1, 2, 3]),
        (Regrouping.NEVER, Operation.ADD, 3, range(5, 5), []),
        # mixed keeps every number without judging it, even for multiplication
        (
            Regrouping.MIXED,
            Operation.MULTIPLY,
            6,
            range(0, 13),
            [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
        ),
        # 23 x y, 23 on top: 3 x y under 10
        (Regrouping.NEVER, Operation.MULTIPLY, 23, range(0, 10), [0, 1, 2, 3]),
        (Regrouping.ALWAYS, Operation.MULTIPLY, 23, range(0, 10), [4, 5, 6, 7, 8, 9]),
        # 4 x y, y on top: its ones times 4 under 10, its tens free
        (Regrouping.NEVER, Operation.MULTIPLY, 4, range(20, 35), [20, 21, 22, 30, 31, 32]),
        (
            Regrouping.ALWAYS,
            Operation.MULTIPLY,
            4,
            range(20, 35),
            [23, 24, 25, 26, 27, 28, 29, 33, 34],
        ),
        # 31 x y, 31 on top: 1 x y never reaches 10
        (Regrouping.NEVER, Operation.MULTIPLY, 31, range(0, 5), [0, 1, 2, 3, 4]),
        # 15 x y: 5 x 1 and 5 x 0 for y up to 15; 16 on top carries 6 x 5
        (Regrouping.NEVER, Operation.MULTIPLY, 15, range(10, 17), [10, 11]),
        (Regrouping.ALWAYS, Operation.MULTIPLY, 15, range(10, 17), [12, 13, 14, 15, 16]),
        # 10 x y: 10's ones digit is 0; 11 on top, 1 x 1 and 1 x 0
        (Regrouping.NEVER, Operation.MULTIPLY, 10, range(5, 12), [5, 6, 7, 8, 9, 10, 11]),
        # negatives by their sizes
        (Regrouping.NEVER, Operation.MULTIPLY, -23, range(-5, 1), [-3, -2, -1, 0]),
        (Regrouping.NEVER, Operation.MULTIPLY, 7, range(-3, 3), [-3, -2, -1, 0, 1, 2]),
        # 0 x y is never worked in columns
        (Regrouping.NEVER, Operation.MULTIPLY, 0, range(-3, 4), [-3, -2, -1, 0, 1, 2, 3]),
        (Regrouping.NEVER, Operation.MULTIPLY, 3, range(5, 5), []),
    ],
)
def test_count_and_nth_fitting_give_the_kept_numbers_in_order(
    regrouping: Regrouping, operation: Operation, first: int, seconds: range, expected: list[int]
) -> None:
    """
    ``count_fitting`` counts the ``seconds`` that ``first`` plus, minus or times keeps under
    ``regrouping``, as ``needs_written_regrouping`` judges it, and ``nth_fitting`` at 0 up to
    that count returns them in increasing order.
    """
    count = count_fitting(regrouping, operation, first, seconds)
    kept = [nth_fitting(regrouping, operation, first, seconds, index) for index in range(count)]
    assert (count, kept) == (len(expected), expected)


@pytest.mark.parametrize("operation", [Operation.ADD, Operation.SUBTRACT, Operation.MULTIPLY])
@pytest.mark.parametrize(
    "seconds",
    [
        range(-120, 121),
        range(0, 10),
        range(5, 47),
        range(-99, 0),
        range(90, 211),
        range(995, 1006),  # a carry or borrow into the thousands
    ],
)
def test_count_fitting_agrees_with_judging_each_number(
    operation: Operation, seconds: range
) -> None:
    """
    For every first from -130 to 130, ``count_fitting`` under Never and Always equals the
    number of ``seconds`` that ``needs_written_regrouping`` judges as regrouping, or not, one
    by one; for a spread of firsts, ``nth_fitting`` lists exactly those numbers. The assert
    lists every disagreement.
    """
    disagreements = []
    for regrouping in (Regrouping.NEVER, Regrouping.ALWAYS):
        for first in range(-130, 131):
            kept = [
                y
                for y in seconds
                if needs_written_regrouping(operation, first, y)
                is (regrouping is Regrouping.ALWAYS)
            ]
            count = count_fitting(regrouping, operation, first, seconds)
            if count != len(kept):
                disagreements.append((regrouping, first, count, len(kept)))
            elif first in (-105, -38, -7, 0, 9, 46, 105):
                listed = [
                    nth_fitting(regrouping, operation, first, seconds, index)
                    for index in range(count)
                ]
                if listed != kept:
                    disagreements.append((regrouping, first, listed, kept))
    assert disagreements == []


@pytest.mark.parametrize(
    ("regrouping", "operation", "message"),
    [
        (
            Regrouping.ALWAYS,
            Operation.DIVIDE,
            "Only addition, subtraction and multiplication can need regrouping.",
        ),
        (
            Regrouping.NEVER,
            Operation.DIVIDE,
            "Only addition, subtraction and multiplication can need regrouping.",
        ),
    ],
)
def test_count_fitting_errors(regrouping: Regrouping, operation: Operation, message: str) -> None:
    """Always and never judge each number, so division raises ``ValueError``."""
    with pytest.raises(ValueError) as error:
        count_fitting(regrouping, operation, 6, range(0, 10))
    assert str(error.value) == message


@pytest.mark.parametrize(
    ("regrouping", "operation", "index", "exception", "message"),
    [
        # 45 + 0 to 45 + 4 are the 5 kept
        (Regrouping.NEVER, Operation.ADD, 5, IndexError, "No number at 5 fits."),
        (Regrouping.NEVER, Operation.ADD, -1, IndexError, "No number at -1 fits."),
        (Regrouping.MIXED, Operation.ADD, 10, IndexError, "No number at 10 fits."),
        (
            Regrouping.NEVER,
            Operation.DIVIDE,
            0,
            ValueError,
            "Only addition, subtraction and multiplication can need regrouping.",
        ),
    ],
)
def test_nth_fitting_errors(
    regrouping: Regrouping,
    operation: Operation,
    index: int,
    exception: type[Exception],
    message: str,
) -> None:
    """
    An index outside the kept numbers raises ``IndexError``, and judging division
    ``ValueError``, for 45 plus or divided by 0 to 9.
    """
    with pytest.raises(exception) as error:
        nth_fitting(regrouping, operation, 45, range(0, 10), index)
    assert str(error.value) == message
