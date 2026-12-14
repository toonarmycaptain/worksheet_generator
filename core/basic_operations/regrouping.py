"""
Detection of regrouping (carrying or borrowing) in addition, subtraction and multiplication,
the choice of which questions a sheet keeps by it, and counting and picking the numbers that
choice keeps.

Two rules: ``needs_regrouping`` counts every column that reaches 10, as trading ten blocks for
one does; ``needs_written_regrouping`` counts only a carry or borrow into a column that holds a
digit, as written working does.
"""

from collections.abc import Iterator
from enum import StrEnum
from itertools import zip_longest
from typing import assert_never

from core.basic_operations.data import Operation


class Regrouping(StrEnum):
    """
    Which addition and subtraction questions a sheet keeps, by whether they regroup. Values are
    stable identifiers for the API and storage.
    """

    NEVER = "never"  # only questions that don't regroup
    MIXED = "mixed"  # every question, whether it regroups or not
    ALWAYS = "always"  # only questions that regroup


# What each choice is called on the web page
REGROUPING_NAMES = {
    Regrouping.NEVER: "Never",
    Regrouping.MIXED: "Mixed",
    Regrouping.ALWAYS: "Always",
}


def fits_regrouping(regrouping: Regrouping, operation: Operation, first: int, second: int) -> bool:
    """
    Return whether a sheet with ``regrouping`` keeps ``first`` plus or minus ``second``, as
    judged by ``needs_regrouping``. Mixed keeps every question without judging it.
    """
    match regrouping:
        case Regrouping.MIXED:
            return True
        case Regrouping.ALWAYS:
            return needs_regrouping(operation, first, second)
        case Regrouping.NEVER:
            return not needs_regrouping(operation, first, second)
        case _:
            assert_never(regrouping)


def needs_regrouping(operation: Operation, first: int, second: int) -> bool:
    """
    Return whether working ``first`` plus or minus ``second`` in columns carries or borrows.

    The signs decide what is worked with the numbers' sizes. When ``first`` and the number
    added to it (``second``, or for subtraction ``-second``) have the same sign, or either is
    0, the sizes are added: -5 + (-8) is worked as -(5 + 8), and 5 - (-8) as 5 + 8. Otherwise
    the smaller size is taken from the larger: -5 + 8 is worked as 8 - 5, and 3 - 8 as
    -(8 - 3).

    Adding regroups when the two digits in a column sum to 10 or more; taking away regroups
    when a column's top digit is smaller than the digit below it. Columns are aligned from the
    ones, with the shorter number padded with zeros.

    Each column can be judged on its own digits: the first column to carry or borrow receives
    nothing from the column before it, and a column whose own digits carry or borrow does so
    regardless of what it receives.

    Only addition and subtraction involve regrouping in this sense; multiplication and division
    raise ``ValueError``.
    """
    added = _added(operation, second)
    if first * added >= 0:
        return any(top + bottom >= 10 for top, bottom in _column_pairs(abs(first), abs(added)))
    larger, smaller = sorted((abs(first), abs(added)), reverse=True)
    return any(top < bottom for top, bottom in _column_pairs(larger, smaller))


def needs_written_regrouping(operation: Operation, first: int, second: int) -> bool:
    """
    Return whether working ``first`` and ``second`` in columns, as written by hand, carries or
    borrows into a column that holds a digit.

    Addition and subtraction work the sizes as ``needs_regrouping`` describes. Adding regroups
    only when a column below the larger size's leading one sums to 10 or more: the leading
    column's sum is written whole, so 5 + 7 and 61 + 55 don't regroup and 15 + 17 does. Taking
    away regroups as ``needs_regrouping`` judges it, as a borrow always comes from a column
    holding a digit.

    Multiplication works the sizes with the larger on top and judges only the multiplying, not
    the adding of partial products: it regroups when a digit of the top number other than its
    leading one, times a digit of the bottom number, is 10 or more. So 23 times 4 regroups; 31
    times 4 and 3 times 4 don't, as their leading products are written whole.

    Division raises ``ValueError``.
    """
    match operation:
        case Operation.MULTIPLY:
            top, bottom = sorted((abs(first), abs(second)), reverse=True)
            return any(
                digit * other >= 10
                for digit in _digits(top, 1)[:-1]
                for other in _digits(bottom, 1)
            )
        case Operation.DIVIDE:
            raise ValueError(_DIVISION_MESSAGE)
        case Operation.ADD | Operation.SUBTRACT:
            added = _added(operation, second)
            if first * added < 0:
                return needs_regrouping(operation, first, second)
            columns = list(_column_pairs(abs(first), abs(added)))
            return any(top + bottom >= 10 for top, bottom in columns[:-1])
        case _:
            assert_never(operation)


_DIVISION_MESSAGE = "Only addition, subtraction and multiplication can need regrouping."


def count_fitting(regrouping: Regrouping, operation: Operation, first: int, seconds: range) -> int:
    """
    Count the numbers in ``seconds``, a range with step 1, that a sheet with ``regrouping``
    keeps as ``first`` plus, minus or times them, as ``needs_written_regrouping`` judges them.
    Mixed keeps every number without judging it.

    The count is worked out a digit place at a time rather than number by number, splitting
    ``seconds`` into runs in which whether a number regroups depends only on its size's digits,
    each against a bound set by ``first``'s digits:

    - adding the sizes: below the larger size's leading place, each digit at most 9 less
      ``first``'s; split by the number of digits, which decides that place;
    - taking the smaller size from the larger: each of the size's digits at most ``first``'s,
      or each at least, which also makes it the smaller or the larger;
    - multiplying, sizes up to ``first``'s (``first`` on top): each digit at most 9 divided by
      ``first``'s largest digit below its leading one; larger sizes (on top): each digit below
      their leading one at most 9 divided by ``first``'s largest digit; split by the number of
      digits, which decides that place.

    Raises ``ValueError`` for division unless ``regrouping`` is Mixed.
    """
    match regrouping:
        case Regrouping.MIXED:
            return len(seconds)
        case Regrouping.NEVER:
            return _count_unregrouped(operation, first, seconds)
        case Regrouping.ALWAYS:
            return len(seconds) - _count_unregrouped(operation, first, seconds)
        case _:
            assert_never(regrouping)


def nth_fitting(
    regrouping: Regrouping, operation: Operation, first: int, seconds: range, index: int
) -> int:
    """
    Return the number at ``index``, counting from 0 in increasing order, among those in
    ``seconds`` that ``count_fitting`` counts.

    Raises ``IndexError`` if ``index`` is not below that count, and ``ValueError`` as
    ``count_fitting`` does.
    """
    if not 0 <= index < count_fitting(regrouping, operation, first, seconds):
        raise IndexError(f"No number at {index} fits.")
    if regrouping is Regrouping.MIXED:
        return seconds[index]
    # the smallest stop that leaves index + 1 fitting numbers before it, by halving
    lowest, highest = seconds.start + 1, seconds.stop
    while lowest < highest:
        middle = (lowest + highest) // 2
        if count_fitting(regrouping, operation, first, range(seconds.start, middle)) > index:
            highest = middle
        else:
            lowest = middle + 1
    return lowest - 1


def _added(operation: Operation, second: int) -> int:
    """Return the number added to the first: ``second``, or for subtraction ``-second``."""
    match operation:
        case Operation.ADD:
            return second
        case Operation.SUBTRACT:
            return -second
        case Operation.MULTIPLY | Operation.DIVIDE:
            raise ValueError("Only addition and subtraction can need regrouping.")
        case _:
            assert_never(operation)


def _count_unregrouped(operation: Operation, first: int, seconds: range) -> int:
    """
    Count the numbers in ``seconds`` (step 1) that ``first`` plus, minus or times doesn't
    regroup, as ``needs_written_regrouping`` judges it.
    """
    match operation:
        case Operation.MULTIPLY:
            return _count_unregrouped_products(first, seconds)
        case Operation.DIVIDE:
            raise ValueError(_DIVISION_MESSAGE)
        case Operation.ADD | Operation.SUBTRACT:
            pass
        case _:
            assert_never(operation)
    # the numbers added, a run like seconds: for subtraction, the negatives
    sign = _added(operation, 1)
    added = seconds if sign == 1 else range(1 - seconds.stop, 1 - seconds.start)
    if not added or first == 0:
        return len(added)
    # The added numbers of first's sign, with 0, have their sizes added; the rest, of the
    # other sign, have the smaller size taken from the larger. Each part's sizes are a run.
    if first > 0:
        same, other = _clipped(added, 0, added.stop), _clipped(added, added.start, -1)
    else:
        same, other = _clipped(added, added.start, 0), _clipped(added, 1, added.stop)
    size = abs(first)
    places = len(str(max(size, abs(added.start), abs(added.stop - 1))))
    digits = _digits(size, places)
    count = 0
    for length, sizes in _by_length(_sizes(same)):
        # the larger size's leading column is written whole, so any sum fits there
        leading = max(length, len(str(size))) - 1
        bounds = [
            (0, 9) if place == leading else (0, 9 - digit) for place, digit in enumerate(digits)
        ]
        count += _count_by_digits(sizes, bounds)
    if other:
        sizes = _sizes(other)
        count += _count_by_digits(sizes, [(0, digit) for digit in digits])
        count += _count_by_digits(sizes, [(digit, 9) for digit in digits])
        count -= size in sizes  # the same size meets both
    return count


def _count_unregrouped_products(first: int, seconds: range) -> int:
    """
    Count the numbers in ``seconds`` (step 1) that ``first`` times doesn't regroup, as
    ``needs_written_regrouping`` judges it.
    """
    size = abs(first)
    if size == 0:
        return len(seconds)
    digits = _digits(size, 1)
    # the largest digit each factor's digits may be times the other's without reaching 10
    under_size = _largest_times(digits[:-1])  # with first's size on top
    over_size = _largest_times(digits)  # with first's size below
    count = 0
    # the negatives' sizes and the rest's, counted apart, as a size may be in both
    for sizes in (
        _sizes(_clipped(seconds, seconds.start, -1)),
        _sizes(_clipped(seconds, 0, seconds.stop)),
    ):
        if not sizes:
            continue
        places = len(str(max(size, sizes.stop - 1)))
        count += _count_by_digits(_clipped(sizes, 0, size), [(0, under_size)] * places)
        for length, larger in _by_length(_clipped(sizes, size + 1, sizes.stop)):
            # the top number's leading digit is free; places above it are 0 anyway
            bounds = [(0, 9 if place >= length - 1 else over_size) for place in range(places)]
            count += _count_by_digits(larger, bounds)
    return count


def _largest_times(digits: list[int]) -> int:
    """Return the largest digit whose product with each of ``digits`` is under 10."""
    largest = max(digits, default=0)
    return 9 // largest if largest else 9


def _by_length(numbers: range) -> Iterator[tuple[int, range]]:
    """Split ``numbers`` (non-negative, step 1) into runs with one count of digits each."""
    if not numbers:
        return
    for length in range(len(str(numbers.start)), len(str(numbers.stop - 1)) + 1):
        lowest = 10 ** (length - 1) if length > 1 else 0
        yield length, _clipped(numbers, lowest, 10**length - 1)


def _clipped(numbers: range, lowest: int, highest: int) -> range:
    """Return the numbers in ``numbers`` (step 1) from ``lowest`` to ``highest``."""
    return range(max(numbers.start, lowest), min(numbers.stop, highest + 1))


def _sizes(numbers: range) -> range:
    """Return the sizes of ``numbers``, a step-1 run of one sign (0 counting as either)."""
    if not numbers:
        return range(0)
    ends = sorted((abs(numbers.start), abs(numbers.stop - 1)))
    return range(ends[0], ends[1] + 1)


def _count_by_digits(numbers: range, bounds: list[tuple[int, int]]) -> int:
    """
    Count the numbers in ``numbers``, a step-1 range of non-negative numbers with at most
    ``len(bounds)`` digits, whose digit in each place, ones first, is within that place's
    ``bounds`` (lowest and highest, inclusive).
    """
    if not numbers:
        return 0
    return _count_to(numbers.stop - 1, bounds) - _count_to(numbers.start - 1, bounds)


def _count_to(highest: int, bounds: list[tuple[int, int]]) -> int:
    """Count the numbers from 0 to ``highest`` that ``_count_by_digits``' ``bounds`` allow."""
    if highest < 0:
        return 0
    count = 0
    digits = _digits(highest, len(bounds))
    # from the largest place down: every number agreeing with highest above this place and
    # smaller in it, then whatever the places below allow; then on, agreeing in this place too
    for place in reversed(range(len(bounds))):
        digit = digits[place]
        lowest_digit, highest_digit = bounds[place]
        below = 1
        for low, high in bounds[:place]:
            below *= max(high - low + 1, 0)
        count += max(min(highest_digit, digit - 1) - lowest_digit + 1, 0) * below
        if not lowest_digit <= digit <= highest_digit:
            return count
    return count + 1  # highest itself


def _digits(number: int, places: int) -> list[int]:
    """Return the digits of ``number`` (non-negative), ones first, zero-padded to ``places``."""
    return [int(digit) for digit in reversed(str(number).zfill(places))]


def _column_pairs(first: int, second: int) -> Iterator[tuple[int, int]]:
    """Return the two numbers' digits paired by column from the ones, padded with zeros."""
    first_digits = [int(digit) for digit in reversed(str(first))]
    second_digits = [int(digit) for digit in reversed(str(second))]
    return zip_longest(first_digits, second_digits, fillvalue=0)
